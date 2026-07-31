$ErrorActionPreference = "Stop"

Set-Location -LiteralPath $PSScriptRoot
& .\.venv\Scripts\rsclient.exe
