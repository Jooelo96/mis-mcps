<#
Instala el MCP de AutoCAD en este equipo y lo registra en Claude Code y Claude Desktop.
Uso (PowerShell):  .\install.ps1 [-InstallDir "C:\ruta\autocad-mcp"] [-Python "C:\ruta\python.exe"]
No requiere admin. Es idempotente: se puede ejecutar varias veces.
#>
param(
    [string]$InstallDir = "$env:USERPROFILE\Documents\autocad-mcp",
    [string]$Python = ""
)
$ErrorActionPreference = "Stop"
$src = $PSScriptRoot

# 1) Localizar Python 3.10+
if (-not $Python) {
    $cands = @(
        (Get-Command py -ErrorAction SilentlyContinue | % { & $_.Source -3 -c "import sys;print(sys.executable)" 2>$null }),
        "C:\ProgramData\anaconda3\python.exe", "$env:USERPROFILE\anaconda3\python.exe",
        "$env:USERPROFILE\miniconda3\python.exe",
        (Get-Command python -ErrorAction SilentlyContinue | ? { $_.Source -notlike "*WindowsApps*" } | % Source)
    ) | ? { $_ -and (Test-Path $_) }
    $Python = $cands | Select-Object -First 1
}
if (-not $Python) { throw "No se encontró Python. Instálalo desde python.org o indica -Python." }
Write-Host "Python: $Python"

# 2) Carpeta de instalación + venv + dependencias
New-Item -ItemType Directory -Force $InstallDir | Out-Null
if ($src -ne $InstallDir) {
    Copy-Item "$src\server.py","$src\requirements.txt" $InstallDir -Force
}
$venvPy = "$InstallDir\.venv\Scripts\python.exe"
if (-not (Test-Path $venvPy)) { & $Python -m venv "$InstallDir\.venv" }
& $venvPy -m pip install -q -r "$InstallDir\requirements.txt"

# 3) Detectar el ProgID de AutoCAD instalado (el de mayor versión)
$progid = Get-ChildItem "Registry::HKEY_CLASSES_ROOT" -ErrorAction SilentlyContinue |
    ? { $_.PSChildName -match '^AutoCAD\.Application\.\d+$' } |
    Sort-Object { [int]($_.PSChildName -replace '\D+','') } -Descending |
    Select-Object -First 1 -ExpandProperty PSChildName
if (-not $progid) { $progid = "AutoCAD.Application"; Write-Warning "No se detectó AutoCAD; se usará $progid" }
Write-Host "ProgID: $progid"

# 4) Registrar en Claude Code (~/.claude.json) y Claude Desktop (MSIX y clásico)
$reg = @'
import json, os, sys
install, progid = sys.argv[1], sys.argv[2]
entry = {"command": install + r"\.venv\Scripts\python.exe", "args": [install + r"\server.py"],
         "env": {"ACAD_PROGID": progid}}
def upsert(path, extra=None):
    cfg = json.load(open(path, encoding="utf-8")) if os.path.exists(path) else {}
    cfg.setdefault("mcpServers", {})["autocad"] = {**(extra or {}), **entry}
    os.makedirs(os.path.dirname(path), exist_ok=True)
    json.dump(cfg, open(path, "w", encoding="utf-8"), indent=2, ensure_ascii=False)
    print("registrado en", path)
cc = os.path.expanduser(r"~\.claude.json")
if os.path.exists(cc):
    import shutil; shutil.copy(cc, cc + ".bak-autocad")
upsert(cc, {"type": "stdio"})
msix = os.path.expandvars(r"%LOCALAPPDATA%\Packages")
for d in (os.listdir(msix) if os.path.isdir(msix) else []):
    if d.startswith("Claude_"):
        upsert(os.path.join(msix, d, r"LocalCache\Roaming\Claude\claude_desktop_config.json"))
classic = os.path.expandvars(r"%APPDATA%\Claude")
if os.path.isdir(classic):
    upsert(os.path.join(classic, "claude_desktop_config.json"))
'@
$tmp = Join-Path $env:TEMP "autocad_mcp_register.py"
Set-Content $tmp $reg -Encoding utf8
& $venvPy $tmp $InstallDir $progid

Write-Host "`nListo. Cierra Claude Desktop por completo y abre una sesión nueva. Prueba: claude mcp list"
