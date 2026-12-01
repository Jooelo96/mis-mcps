"""
MCP server para controlar AutoCAD 2027 (Windows) desde Claude.

Usa la API COM de AutoCAD (AutoCAD.Application). Cada herramienta se
conecta a la instancia de AutoCAD que esté abierta; si no hay ninguna,
la inicia.

Variable de entorno opcional:
  ACAD_PROGID  ProgID COM a probar primero. Si no se define, se prueban
               "AutoCAD.Application.26" (AutoCAD 2027) y "AutoCAD.Application".
"""
import os

import pythoncom
import win32com.client
from mcp.server.fastmcp import FastMCP

mcp = FastMCP("autocad")

# ProgIDs a probar, en orden. AutoCAD 2027 registra "AutoCAD.Application.26".
_env_progid = os.environ.get("ACAD_PROGID")
PROGIDS = ([_env_progid] if _env_progid else []) + [
    "AutoCAD.Application.26",
    "AutoCAD.Application",
]


# ---------------------------------------------------------------------------
# Helpers COM
# ---------------------------------------------------------------------------
def _app():
    """Devuelve la instancia de AutoCAD en ejecución (o la inicia)."""
    pythoncom.CoInitialize()
    # Wrappers tipados de la type library de AutoCAD 2027 (evita errores de late-binding)
    try:
        win32com.client.gencache.EnsureModule(
            "{663FB55B-4586-4E88-8269-6A58EC06CB39}", 0, 1, 0)
    except Exception:
        pass
    # 1) Instancia ya abierta
    for progid in PROGIDS:
        try:
            return win32com.client.GetActiveObject(progid)
        except pythoncom.com_error:
            continue
    # 2) Iniciar AutoCAD
    last_err = None
    for progid in PROGIDS:
        try:
            app = win32com.client.Dispatch(progid)
            app.Visible = True
            return app
        except pythoncom.com_error as e:
            last_err = e
    raise RuntimeError(f"No se pudo conectar con AutoCAD (ProgIDs probados: {PROGIDS}): {last_err}")


def _doc():
    """Devuelve el dibujo activo. Crea uno nuevo si no hay ninguno abierto.
    Reintenta si AutoCAD está ocupado (RPC_E_CALL_REJECTED) o arrancando."""
    import time
    app = _app()
    last = None
    for _ in range(20):
        try:
            if app.Documents.Count == 0:
                app.Documents.Add()
            return app.ActiveDocument
        except pythoncom.com_error as e:
            last = e
            time.sleep(1.5)
    raise RuntimeError(
        "AutoCAD no responde (¿hay un cuadro de diálogo abierto?): %s" % last)


def _space(doc):
    return doc.ModelSpace


def _vt_points(values):
    """Convierte una lista de números en un array de doubles para COM."""
    return win32com.client.VARIANT(
        pythoncom.VT_ARRAY | pythoncom.VT_R8, [float(v) for v in values]
    )


def _tag(entity, layer):
    """Asigna capa a la entidad si se indicó una."""
    if layer:
        entity.Layer = layer
    return entity


def _info(entity):
    return {
        "type": entity.ObjectName,
        "handle": entity.Handle,
        "layer": entity.Layer,
    }


# ---------------------------------------------------------------------------
# Estado y comandos generales
# ---------------------------------------------------------------------------
@mcp.tool()
def acad_status() -> dict:
    """Devuelve la versión de AutoCAD, el dibujo activo y los dibujos abiertos."""
    _doc()  # espera a que AutoCAD esté listo
    app = _app()
    docs = [app.Documents.Item(i).Name for i in range(app.Documents.Count)]
    return {
        "version": app.Version,
        "active_drawing": app.ActiveDocument.Name if docs else None,
        "open_drawings": docs,
    }


@mcp.tool()
def acad_run_command(command: str) -> str:
    """
    Ejecuta un comando de AutoCAD tal como se escribe en la línea de comandos.
    Ejemplos: "_CIRCLE 0,0 50 ", "_ZOOM _EXTENTS ", "_PURGE _ALL _Yes ".
    Termina el comando con un espacio o salto de línea; se añade "\\n" automáticamente.
    """
    doc = _doc()
    doc.SendCommand(command.rstrip("\n") + "\n")
    return f"Comando enviado: {command}"


@mcp.tool()
def new_drawing() -> dict:
    """Crea un dibujo nuevo y lo deja activo."""
    app = _app()
    doc = app.Documents.Add()
    return {"active_drawing": doc.Name}


@mcp.tool()
def save_drawing(path: str | None = None) -> str:
    """
    Guarda el dibujo activo. Si se indica 'path' (p. ej. C:\\Trabajo\\plano.dwg)
    lo guarda con ese nombre; si no, guarda en el archivo actual.
    """
    doc = _doc()
    if path:
        doc.SaveAs(path)
        return f"Guardado en {path}"
    doc.Save()
    return f"Guardado {doc.FullName}"


@mcp.tool()
def zoom_extents() -> str:
    """Ajusta la vista para mostrar todo el dibujo."""
    _doc().SendCommand("_ZOOM _EXTENTS \n")
    return "Zoom a extensiones"


# ---------------------------------------------------------------------------
# Capas
# ---------------------------------------------------------------------------
@mcp.tool()
def create_layer(name: str, color_index: int = 7) -> str:
    """
    Crea una capa nueva (si no existe) con un color ACI
    (1=rojo, 2=amarillo, 3=verde, 4=cian, 5=azul, 6=magenta, 7=blanco/negro).
    """
    doc = _doc()
    try:
        layer = doc.Layers.Item(name)
    except Exception:
        layer = doc.Layers.Add(name)
    layer.color = color_index
    return f"Capa '{name}' lista (color {color_index})"


@mcp.tool()
def set_active_layer(name: str) -> str:
    """Pone una capa como capa actual, para que los nuevos objetos vayan ahí."""
    doc = _doc()
    doc.ActiveLayer = doc.Layers.Item(name)
    return f"Capa actual: {name}"


@mcp.tool()
def list_layers() -> list[str]:
    """Lista los nombres de todas las capas del dibujo."""
    doc = _doc()
    return [doc.Layers.Item(i).Name for i in range(doc.Layers.Count)]


# ---------------------------------------------------------------------------
# Dibujo de geometría
# ---------------------------------------------------------------------------
@mcp.tool()
def draw_line(x1: float, y1: float, x2: float, y2: float, layer: str | None = None) -> dict:
    """Dibuja una línea entre dos puntos (coordenadas en unidades del dibujo)."""
    ent = _tag(_space(_doc()).AddLine(_vt_points([x1, y1, 0]), _vt_points([x2, y2, 0])), layer)
    return _info(ent)


@mcp.tool()
def draw_circle(cx: float, cy: float, radius: float, layer: str | None = None) -> dict:
    """Dibuja un círculo con centro (cx, cy) y radio dado."""
    ent = _tag(_space(_doc()).AddCircle(_vt_points([cx, cy, 0]), float(radius)), layer)
    return _info(ent)


@mcp.tool()
def draw_arc(cx: float, cy: float, radius: float, start_deg: float, end_deg: float,
             layer: str | None = None) -> dict:
    """Dibuja un arco en sentido antihorario desde start_deg hasta end_deg (grados)."""
    import math
    ent = _tag(_space(_doc()).AddArc(
        _vt_points([cx, cy, 0]), float(radius),
        math.radians(start_deg), math.radians(end_deg)), layer)
    return _info(ent)


@mcp.tool()
def draw_rectangle(x1: float, y1: float, x2: float, y2: float, layer: str | None = None) -> dict:
    """Dibuja un rectángulo (polilínea cerrada) con esquinas opuestas (x1,y1) y (x2,y2)."""
    pts = [x1, y1, x2, y1, x2, y2, x1, y2]
    pl = _space(_doc()).AddLightWeightPolyline(_vt_points(pts))
    pl.Closed = True
    return _info(_tag(pl, layer))


@mcp.tool()
def draw_polyline(points: list[list[float]], closed: bool = False,
                  layer: str | None = None) -> dict:
    """
    Dibuja una polilínea a partir de una lista de puntos [[x,y], [x,y], ...].
    closed=True la cierra uniendo el último punto con el primero.
    """
    if len(points) < 2:
        raise ValueError("Se necesitan al menos 2 puntos")
    flat = [c for p in points for c in (p[0], p[1])]
    pl = _space(_doc()).AddLightWeightPolyline(_vt_points(flat))
    pl.Closed = closed
    return _info(_tag(pl, layer))


@mcp.tool()
def draw_text(x: float, y: float, text: str, height: float = 2.5,
              layer: str | None = None) -> dict:
    """Escribe texto de una línea en (x, y) con la altura indicada."""
    ent = _tag(_space(_doc()).AddText(text, _vt_points([x, y, 0]), float(height)), layer)
    return _info(ent)


@mcp.tool()
def draw_dimension(x1: float, y1: float, x2: float, y2: float, offset: float = 10.0,
                   layer: str | None = None) -> dict:
    """
    Acota la distancia alineada entre (x1,y1) y (x2,y2).
    'offset' separa la cota del objeto, perpendicular a la línea.
    """
    import math
    dx, dy = x2 - x1, y2 - y1
    length = math.hypot(dx, dy) or 1.0
    # Normal unitaria hacia el lado positivo, para colocar el texto fuera
    nx, ny = -dy / length, dx / length
    tx, ty = (x1 + x2) / 2 + nx * offset, (y1 + y2) / 2 + ny * offset
    ent = _tag(_space(_doc()).AddDimAligned(
        _vt_points([x1, y1, 0]), _vt_points([x2, y2, 0]), _vt_points([tx, ty, 0])), layer)
    return _info(ent)


# ---------------------------------------------------------------------------
# Consulta y edición
# ---------------------------------------------------------------------------
@mcp.tool()
def list_entities(limit: int = 100) -> dict:
    """Lista las entidades del espacio modelo (tipo, capa, handle). Máximo 'limit'."""
    space = _space(_doc())
    total = space.Count
    items = []
    for i in range(min(total, limit)):
        items.append(_info(space.Item(i)))
    return {"total": total, "shown": len(items), "entities": items}


@mcp.tool()
def erase_entity(handle: str) -> str:
    """Borra una entidad por su handle (obtenido de list_entities o de un dibujo)."""
    doc = _doc()
    ent = doc.HandleToObject(handle)
    ent.Delete()
    return f"Entidad {handle} borrada"


@mcp.tool()
def move_entity(handle: str, dx: float, dy: float) -> str:
    """Desplaza una entidad por (dx, dy)."""
    doc = _doc()
    ent = doc.HandleToObject(handle)
    ent.Move(_vt_points([0, 0, 0]), _vt_points([dx, dy, 0]))
    return f"Entidad {handle} desplazada ({dx}, {dy})"


if __name__ == "__main__":
    mcp.run()
