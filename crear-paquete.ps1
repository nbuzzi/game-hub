# Arma (o actualiza) la version portable en D:\PS1Remastered.
param([string]$Destino = "D:\PS1Remastered")
$ErrorActionPreference = 'Stop'
$pc    = $PSScriptRoot
$duck  = "$env:LOCALAPPDATA\Microsoft\WinGet\Packages\Stenzek.DuckStation_Microsoft.Winget.Source_8wekyb3d8bbwe"
$datos = "$env:LOCALAPPDATA\DuckStation"
$godot = "C:\Godot\Godot_v4.7.2-stable_win64.exe"

function Copy-Carpeta($desde, $hasta) {
    robocopy $desde $hasta /E /NFL /NDL /NJH /NJS /NP | Out-Null
    if ($LASTEXITCODE -ge 8) { throw "No se pudo copiar $desde" }
}

New-Item -ItemType Directory -Force $Destino, "$Destino\emulator", "$Destino\tools", "$Destino\games" | Out-Null

Write-Host "1/4 Aplicacion..."
Copy-Item $godot "$Destino\PS1 Remastered.exe" -Force
& "C:\Godot\Godot_v4.7.2-stable_win64_console.exe" --headless --script "$pc\empaquetar.gd" -- "$pc\Launcher" "$Destino\PS1 Remastered.pck"
if ($LASTEXITCODE -ne 0) { throw "No se pudo crear el paquete de la app" }

Write-Host "2/4 Emulador y ajustes..."
Copy-Carpeta $duck "$Destino\emulator"
Set-Content "$Destino\emulator\portable.txt" "" -Encoding ascii
$ini = (Get-Content "$datos\settings.ini" -Raw) -replace '(?m)^RecursivePaths\s*=.*?(\r?)$', 'RecursivePaths = ..\games$1'
[IO.File]::WriteAllText("$Destino\emulator\settings.ini", $ini, (New-Object Text.UTF8Encoding $false))
foreach ($c in "bios", "gamesettings", "memcards") {
    if (Test-Path "$datos\$c") { Copy-Carpeta "$datos\$c" "$Destino\emulator\$c" }
}
# Texturas HD: solo las listas para usar (en espejo, para que no queden las viejas).
# Los fondos de RE3 van en JPG: en PNG el .exe final pasaria los 4 GB.
python "$pc\texturas\comprimir_fondos.py" "$datos\textures\SLUS-00923\replacements" "$Destino\emulator\textures\SLUS-00923\replacements"
if ($LASTEXITCODE -ne 0) { throw "No se pudieron comprimir los fondos de RE3" }
foreach ($s in "SCUS-94426", "SLUS-00875") {
    robocopy "$datos\textures\$s\replacements" "$Destino\emulator\textures\$s\replacements" /MIR /NFL /NDL /NJH /NJS /NP | Out-Null
    if ($LASTEXITCODE -ge 8) { throw "No se pudieron copiar las texturas de $s" }
}

Write-Host "3/4 Conversor de texturas..."
Copy-Carpeta "$pc\RealESRGAN" "$Destino\tools\RealESRGAN"
Copy-Item "$pc\mejorar-texturas.ps1" "$Destino\tools\" -Force

Write-Host "4/4 Juegos..."
foreach ($j in "RE3", "CTR", "Spider-Man") { Copy-Carpeta "D:\Games\PS1\$j" "$Destino\games\$j" }

# Disco de Spider-Man con Venom (si ya se creo con mods\venom_mod.py).
if (Test-Path "D:\PS1-mods\Venom") { Copy-Carpeta "D:\PS1-mods\Venom" "$Destino\mods\Venom" }

Write-Host "Listo: $Destino\PS1 Remastered.exe"
