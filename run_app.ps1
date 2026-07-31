$ErrorActionPreference = "Stop"

Set-Location -LiteralPath $PSScriptRoot
& .\.venv\Scripts\oil-movement.exe
