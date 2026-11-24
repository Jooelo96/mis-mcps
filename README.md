# mis-mcps

Colección de servidores MCP locales para Claude Code.

## MCPs disponibles

| Carpeta | Descripción | Requisitos |
|---|---|---|
| [`autocad/`](autocad/) | Controla AutoCAD desde Claude (dibujar, editar, capas) | Windows + AutoCAD + Python |

## Cómo usar un MCP de esta colección

Cada carpeta tiene su propio `README.md` con instrucciones de instalación detalladas.

En general:
1. Clona este repositorio
2. Entra a la carpeta del MCP que quieras
3. Instala sus dependencias (`pip install -r requirements.txt`)
4. Regístralo en Claude Code con `claude mcp add`
