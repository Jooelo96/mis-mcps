# MCP AutoCAD 2027 para Claude Code

Servidor MCP que deja a Claude dibujar y editar en AutoCAD 2027 a través de la API COM de AutoCAD (Windows).

## Instalación rápida (recomendada)

Requiere Python 3.10+ (python.org o Anaconda) y AutoCAD instalado. En PowerShell, dentro de esta carpeta:

```powershell
.\install.ps1
```

El script crea un entorno virtual, instala las dependencias, detecta el ProgID de tu AutoCAD y registra el servidor en Claude Code (alcance usuario) y Claude Desktop. Después cierra Claude Desktop por completo, abre una sesión nueva y comprueba con `claude mcp list` (o `/mcp`) que `autocad` aparece conectado.

Opciones: `-InstallDir "C:\ruta"` y `-Python "C:\ruta\python.exe"`.
`claude_desktop_config.example.json` muestra la configuración manual equivalente.

### Notas

- AutoCAD 2027 registra el ProgID `AutoCAD.Application.26`; el servidor lo prueba solo (o el que definas en `ACAD_PROGID`).
- El servidor genera los wrappers tipados de la type library de AutoCAD y reintenta si AutoCAD está ocupado.
- Si AutoCAD muestra un diálogo (p. ej. la encuesta de perfil de Autodesk), ciérralo: bloquea las llamadas COM.

## Herramientas disponibles

| Herramienta | Qué hace |
|---|---|
| `acad_status` | Versión de AutoCAD y dibujos abiertos |
| `acad_run_command` | Ejecuta cualquier comando de AutoCAD (`_CIRCLE`, `_HATCH`, `_PURGE`...) |
| `new_drawing` / `save_drawing` | Crea o guarda dibujos (.dwg) |
| `zoom_extents` | Ajusta la vista al dibujo |
| `create_layer` / `set_active_layer` / `list_layers` | Gestiona capas |
| `draw_line`, `draw_circle`, `draw_arc`, `draw_rectangle`, `draw_polyline` | Geometría básica |
| `draw_text`, `draw_dimension` | Textos y cotas |
| `list_entities`, `erase_entity`, `move_entity` | Consulta y edición por handle |

Todas las coordenadas van en las unidades del dibujo activo.

## Limitaciones conocidas

- AutoCAD debe estar libre: si tiene un cuadro de diálogo modal abierto, las llamadas COM se bloquean.
- `acad_run_command` envía el comando y no espera a que termine; para comandos largos, consulta después con `list_entities`.
- Solo Windows: la API COM de AutoCAD no existe en Linux ni macOS.
