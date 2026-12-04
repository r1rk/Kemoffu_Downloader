param([Parameter(Mandatory=$true)][string]$Version)
$ErrorActionPreference = "Stop"
Set-Location (Split-Path $PSScriptRoot -Parent)

$sevenZip = "C:\Program Files\7-Zip\7z.exe"
if (-not (Test-Path $sevenZip)) { $sevenZip = "C:\Program Files (x86)\7-Zip\7z.exe" }

pyinstaller --clean --noconfirm kemoffu_downloader.spec
if ($LASTEXITCODE -ne 0) { throw "build failed" }

Remove-Item .\kemoffu-base.zip -Force -ErrorAction SilentlyContinue

Push-Location .\dist
& $sevenZip a -tzip "..\kemoffu-base.zip" "Kemoffu_Downloader" `
  -xr!"webengine" -xr!"src" -xr!"kemono-dl.py" -xr!"debug" -xr!"*.log" -mx=1 -y
if ($LASTEXITCODE -ne 0) { Pop-Location; throw "7z base zip failed" }
Pop-Location

if (Test-Path .\dist\Kemoffu_Downloader\webengine) {
  Remove-Item .\webengine-addon.zip -Force -ErrorAction SilentlyContinue
  Push-Location .\dist\Kemoffu_Downloader
  & $sevenZip a -tzip "..\..\webengine-addon.zip" "webengine" -mx=1 -y
  if ($LASTEXITCODE -ne 0) { Pop-Location; throw "7z webengine zip failed" }
  Pop-Location
} elseif (Test-Path .\dist\webengine-addon.zip) {
  Copy-Item .\dist\webengine-addon.zip .\webengine-addon.zip -Force
}

$leak = & $sevenZip l .\kemoffu-base.zip | Select-String "kemono-dl\.py|\\src\\"
if ($leak) { throw "base zip に上流コードが入っています: $leak" }

$zips = @(".\kemoffu-base.zip")
if (Test-Path .\webengine-addon.zip) { $zips += ".\webengine-addon.zip" }

Get-FileHash $zips -Algorithm SHA256 |
  ForEach-Object { "$($_.Hash.ToLower())  $($_.Path | Split-Path -Leaf)" } |
  Set-Content SHA256SUMS.txt -Encoding ascii
if (Test-Path ..\SHA256SUMS.txt) {
  Copy-Item .\SHA256SUMS.txt ..\SHA256SUMS.txt -Force
}

Get-ChildItem $zips |
  Select-Object Name, @{n="MB";e={[math]::Round($_.Length/1MB,2)}}
Get-Content SHA256SUMS.txt

$notesFile = "docs\RELEASE_NOTES_v$Version.md"
if (-not (Test-Path $notesFile) -and (Test-Path "..\docs\RELEASE_NOTES_v$Version.md")) {
  $notesFile = "..\docs\RELEASE_NOTES_v$Version.md"
}

if (Get-Command gh -ErrorAction SilentlyContinue) {
  gh release create "v$Version" @zips .\SHA256SUMS.txt `
    --title "v$Version" --notes-file $notesFile
  if ($LASTEXITCODE -ne 0) { throw "gh release create failed" }
} else {
  Write-Host "gh 未導入。リリースは手動で作成してください"
}
