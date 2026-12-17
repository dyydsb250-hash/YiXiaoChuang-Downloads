$ErrorActionPreference = 'Stop'
Set-Location (Split-Path $PSScriptRoot)
$py = '.venv\Scripts\python.exe'
& $py scripts\bundle.py
if ($LASTEXITCODE) {throw 'Model preparation failed'}
& $py -m PyInstaller --noconfirm --windowed --onedir --distpath dist\v0.3.0 --name YiXiaoChuang --collect-binaries ctranslate2 --collect-data certifi --add-data "models.json;." --add-data "build\bundled\en_zh;bundled/en_zh" --add-data "build\bundled\zh_en;bundled/zh_en" --add-data "licenses;licenses" --add-data "THIRD_PARTY_NOTICES.md;." --exclude-module torch --exclude-module spacy --exclude-module stanza --exclude-module PySide6.QtQml main.py
if ($LASTEXITCODE) {throw 'PyInstaller failed'}
& .\.inno\ISCC.exe /Qp scripts\setup.iss
if ($LASTEXITCODE) {throw 'Inno Setup failed'}
