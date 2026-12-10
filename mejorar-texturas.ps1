# Convierte a HD lo que DuckStation exporto mientras jugabas (RE3, CTR y Spider-Man).
# Solo procesa lo nuevo. Cerra el juego antes de correrlo.
param([string]$Raiz = "$env:LOCALAPPDATA\DuckStation\textures")
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Drawing

$raiz = $Raiz
$esr  = "$PSScriptRoot\RealESRGAN"

function Invoke-IA($entrada, $salida, $modelo) {
    $ErrorActionPreference = 'Continue'
    & "$esr\realesrgan-ncnn-vulkan.exe" -i $entrada -o $salida -n $modelo -s 4 -f png -m "$esr\models" 2>$null
}

# Fondos de RE3: mezcla 60% IA y 40% original para que no quede con aspecto de pintura.
function Merge-Fondo($original, $conIA, $destino) {
    $orig = [Drawing.Image]::FromFile($original)
    $ia = [Drawing.Image]::FromFile($conIA)
    $bmp = New-Object Drawing.Bitmap 1280, 960
    $g = [Drawing.Graphics]::FromImage($bmp)
    $g.InterpolationMode = 'HighQualityBicubic'
    $g.PixelOffsetMode = 'HighQuality'
    $rect = New-Object Drawing.Rectangle 0, 0, 1280, 960
    $borde = New-Object Drawing.Imaging.ImageAttributes
    $borde.SetWrapMode([Drawing.Drawing2D.WrapMode]::TileFlipXY)
    $g.DrawImage($orig, $rect, 0, 0, 320, 240, [Drawing.GraphicsUnit]::Pixel, $borde)
    $matriz = New-Object Drawing.Imaging.ColorMatrix
    $matriz.Matrix33 = 0.6
    $alfa = New-Object Drawing.Imaging.ImageAttributes
    $alfa.SetColorMatrix($matriz)
    $g.DrawImage($ia, $rect, 0, 0, 1280, 960, [Drawing.GraphicsUnit]::Pixel, $alfa)
    $g.Dispose(); $ia.Dispose(); $orig.Dispose()
    $bmp.Save($destino, [Drawing.Imaging.ImageFormat]::Png)
    $bmp.Dispose()
}

$juegos = @(
    @{ Nombre = 'Resident Evil 3'; Serial = 'SLUS-00923'; Filtro = 'vram-write-*.png'; Modelo = 'realesrgan-x4plus';       Fondos = $true  }
    @{ Nombre = 'Crash Team Racing'; Serial = 'SCUS-94426'; Filtro = 'texupload-P*.png'; Modelo = 'realesrgan-x4plus-anime'; Fondos = $false }
    @{ Nombre = 'Spider-Man';      Serial = 'SLUS-00875'; Filtro = 'texupload-P*.png'; Modelo = 'realesrgan-x4plus';       Fondos = $false }
)

foreach ($j in $juegos) {
    $dumps  = "$raiz\$($j.Serial)\dumps"
    $listos = "$raiz\$($j.Serial)\replacements"
    if (-not (Test-Path $dumps)) { Write-Host "$($j.Nombre): todavia no hay nada exportado."; continue }
    New-Item -ItemType Directory -Force $listos | Out-Null

    $nuevos = @(Get-ChildItem $dumps -Filter $j.Filtro | Where-Object {
        if (Test-Path "$listos\$($_.Name)") { return $false }
        if (-not $j.Fondos) { return $true }
        # En RE3 solo fondos completos; las otras capas generan una cuadricula.
        $i = [Drawing.Image]::FromFile($_.FullName)
        $ok = $i.Width -eq 320 -and $i.Height -eq 240
        $i.Dispose()
        $ok
    })
    if ($nuevos.Count -eq 0) { Write-Host "$($j.Nombre): nada nuevo."; continue }

    Write-Host "$($j.Nombre): mejorando $($nuevos.Count) imagenes con la placa de video..."
    $tmp = Join-Path $env:TEMP "hd-$($j.Serial)-$PID"
    New-Item -ItemType Directory -Force "$tmp\in", "$tmp\out" | Out-Null
    $nuevos | Copy-Item -Destination "$tmp\in"
    Invoke-IA "$tmp\in" "$tmp\out" $j.Modelo

    $hechas = 0
    foreach ($f in Get-ChildItem "$tmp\out" -Filter '*.png') {
        if ($j.Fondos) { Merge-Fondo "$tmp\in\$($f.Name)" $f.FullName "$listos\$($f.Name)" }
        else { Copy-Item $f.FullName "$listos\$($f.Name)" }
        $hechas++
    }
    Remove-Item $tmp -Recurse -Force
    Write-Host "$($j.Nombre): listo, $hechas de $($nuevos.Count)."
}
Write-Host "Terminado. Los cambios se ven la proxima vez que abras cada juego."
