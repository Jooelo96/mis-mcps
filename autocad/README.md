# MCP AutoCAD para Claude Code

Servidor MCP que permite a Claude dibujar y editar en AutoCAD a través de la API COM de Windows.

## Requisitos

- Windows 10/11
- AutoCAD (cualquier versión reciente)
- Python 3.11 o superior → [python.org](https://www.python.org/downloads/) — marcar **"Add python.exe to PATH"**

## Instalación

1. Clona este repositorio o descarga la carpeta `autocad/`:
   ```powershell
   git clone https://github.com/Jooelo96/mis-mcps.git
   cd mis-mcps\autocad
   ```

2. Instala las dependencias:
   ```powershell
   py -m pip install -r requirements.txt
   ```

3. Registra el servidor en Claude Code (ajusta la ruta a donde clonaste el repo):
   ```powershell
   claude mcp add --transport stdio autocad -- py "C:\ruta\donde\clonaste\mis-mcps\autocad\server.py"
   ```

4. Abre AutoCAD y luego Claude Code. Verifica con `/mcp` que `autocad` aparece conectado.

## Configuración alternativa (claude_desktop_config.json)

```json
{
  "mcpServers": {
    "autocad": {
      "command": "py",
      "args": ["C:\\ruta\\donde\\clonaste\\mis-mcps\\autocad\\server.py"]
    }
  }
}
```

## Variable de entorno opcional

Si tu AutoCAD no responde al ProgID por defecto, define:
```powershell
$env:ACAD_PROGID = "AutoCAD.Application.27"
```
Cambia `27` por el número de tu versión.

## Herramientas disponibles

| Herramienta | Qué hace |
|---|---|
| `acad_status` | Versión de AutoCAD y dibujos abiertos |
| `acad_run_command` | Ejecuta cualquier comando nativo de AutoCAD |
| `new_drawing` / `save_drawing` | Crea o guarda dibujos (.dwg) |
| `zoom_extents` | Ajusta la vista al contenido del dibujo |
| `create_layer` / `set_active_layer` / `list_layers` | Gestión de capas |
| `draw_line` / `draw_circle` / `draw_arc` | Geometría básica |
| `draw_rectangle` / `draw_polyline` | Polilíneas y rectángulos |
| `draw_text` / `draw_dimension` | Textos y cotas |
| `list_entities` / `erase_entity` / `move_entity` | Consulta y edición por handle |

Todas las coordenadas van en las unidades del dibujo activo.

## Limitaciones

- Solo funciona en **Windows** (usa la API COM de AutoCAD).
- AutoCAD debe estar abierto y sin cuadros de diálogo modales activos.
- `acad_run_command` envía el comando sin esperar respuesta; para verificar cambios usa `list_entities` después.
