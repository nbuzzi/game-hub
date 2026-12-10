# PS1 Remastered

**Español** · [English](README.en.md) · [Português](README.pt.md)

Un lanzador para jugar **Resident Evil 3: Nemesis**, **Crash Team Racing** y **Spider-Man** (PS1) en PC, en alta definición: texturas rehechas con inteligencia artificial, resolución alta, trucos con un clic y la posibilidad de jugar Spider-Man **siendo Venom**.

![La aplicación](docs/app-es.jpg)

> **Este repositorio no incluye juegos, BIOS, texturas ni el emulador.** Solo el código. Necesitás los volcados de **tus propios discos** y la BIOS de **tu propia consola**.

## Qué hace

| | |
|---|---|
| Resolución | Hasta 8x-9x la original, con corrección de polígonos temblorosos (PGXP) y antialiasing |
| Pantalla ancha | 16:9 en Crash y Spider-Man (RE3 queda en 4:3 porque sus fondos son imágenes fijas) |
| Texturas HD | Se sacan **directo del disco** y se agrandan 4x con Real-ESRGAN en tu placa de video |
| Trucos | Vida infinita, desbloquear todo, etc., sin escribir códigos |
| Venom | Un mod para Spider-Man: cuerpo, texturas y miniatura de Venom, con todos los movimientos del juego |
| Idiomas | Español, inglés y portugués |

## Capturas

**Jugar como Venom**

![Venom en el menú del juego](docs/venom-menu.jpg)

![Venom quieto, corriendo, saltando, peleando](docs/venom-moves.jpg)

**Spider-Man clásico con texturas HD**

![Spider-Man con texturas HD](docs/spiderman-hd.jpg)

## Qué necesitás

- Windows 10 u 11 de 64 bits.
- Una placa de video con Vulkan (probado en una GTX 1660 SUPER).
- [DuckStation](https://github.com/stenzek/duckstation/releases), el emulador (descarga oficial).
- La BIOS de tu PlayStation.
- Tus discos volcados en formato `.bin` + `.cue` (versiones USA: `SLUS-00923`, `SCUS-94426`, `SLUS-00875`).
- Para las texturas HD y Venom: [Python 3.10+](https://www.python.org/downloads/) y [Real-ESRGAN ncnn Vulkan](https://github.com/xinntao/Real-ESRGAN/releases).

## Instalación paso a paso

1. Bajá `PS1Remastered-app.zip` desde [Releases](../../releases) y descomprimilo donde quieras, por ejemplo `D:\PS1Remastered`.
2. Bajá DuckStation (el `.zip` para Windows x64) y descomprimilo **dentro de la carpeta `emulator`**. Dejá el `portable.txt`, el `settings.ini` y la carpeta `gamesettings` que ya están ahí.
3. Copiá tu BIOS en `emulator\bios`.
4. Copiá cada juego (`.bin` y `.cue`) en su carpeta:

   ```
   games\RE3\
   games\CTR\
   games\Spider-Man\
   ```

5. Abrí **`PS1 Remastered.exe`**, elegí un juego y tocá **JUGAR HD**.

## Texturas HD

Abrí PowerShell en la carpeta del programa. Primero, una sola vez:

```powershell
pip install -r requirements.txt
```

Descomprimí Real-ESRGAN en `tools\RealESRGAN` (tiene que quedar `tools\RealESRGAN\realesrgan-ncnn-vulkan.exe`).

### Spider-Man (unos minutos)

```powershell
python texturas\psxdisc.py extraer "games\Spider-Man\Spider-Man (USA).bin" extraido\Spider-Man
```

```powershell
python texturas\hd_desde_disco.py spiderman extraido\Spider-Man emulator\textures\SLUS-00875\replacements tools\RealESRGAN
```

### Crash Team Racing (bastante más: son 76.000)

```powershell
python texturas\psxdisc.py extraer "games\CTR\CTR - Crash Team Racing (USA).bin" extraido\CTR
```

```powershell
python texturas\hd_desde_disco.py ctr extraido\CTR emulator\textures\SCUS-94426\replacements tools\RealESRGAN
```

### Resident Evil 3 (los fondos)

```powershell
python texturas\psxdisc.py extraer "games\RE3\Resident Evil 3 - Nemesis (USA).bin" extraido\RE3
```

```powershell
python texturas\re3_fondos.py extraido\RE3 emulator\textures\SLUS-00923\dumps
```

```powershell
powershell -ExecutionPolicy Bypass -File tools\mejorar-texturas.ps1 -Raiz emulator\textures
```

### Resident Evil 3: fuego, explosiones y zombis (opcional)

Estas texturas no se pueden sacar directo del disco: activá **Dump Textures** en las opciones de texturas del emulador, jugá un rato y después corré:

```powershell
python texturas\re3_efectos.py emulator\textures\SLUS-00923\dumps emulator\textures\SLUS-00923\replacements tools\RealESRGAN
```

Las capas de adelante (columnas, lonas, barandillas) de **todos los escenarios** salen directo del disco y se arman con los fondos HD ya generados, sin necesidad de jugar. Tarda varios minutos:

```powershell
python texturas\re3_capas_disco.py extraido\RE3 emulator\textures\SLUS-00923\replacements
```

Usá el nombre exacto de tu archivo `.bin`. Además, la pestaña **Texturas HD** de la app convierte lo nuevo que aparezca mientras jugás (dentro del juego, **F9** lo carga).

## Jugar como Venom

El mod crea una **copia** de tu disco; el original no se modifica.

```powershell
python mods\venom_mod.py "games\Spider-Man\Spider-Man (USA).bin" mods\Venom
```

Después, en la app aparece **Jugás como: Spider-Man / Venom**. Por defecto es el Spider-Man clásico.

Cómo funciona: toma las piezas del cuerpo y las texturas del Venom que ya está en el disco (el jefe) y las monta sobre el esqueleto de Spidey, así camina, salta, pelea y tira telaraña sin romperse. También cambia la miniatura del marcador. Los movimientos son los de Spider-Man, y como poder propio tiene telaraña orgánica infinita.

## Trucos

La app muestra los trucos más usados con un interruptor, y con **Ver todos** o el buscador, el resto. Este repositorio no incluye las listas de códigos: copiá los archivos `SLUS-00923.cht`, `SCUS-94426.cht` y `SLUS-00875.cht` (por ejemplo desde la [base de trucos de DuckStation](https://github.com/duckstation/chtdb)) en `emulator\cheats`.

## Controles con teclado

| PlayStation | Teclado |
|---|---|
| Cruz / Círculo / Cuadrado / Triángulo | K / L / J / I |
| Direcciones | Flechas |
| Stick izquierdo / derecho | WASD / TFGH |
| L1 / R1 / L2 / R2 | Q / E / 1 / 3 |
| Start / Select | Enter / Retroceso |
| Menú del emulador | Esc |
| Guardar / cargar partida rápida | F2 / F1 |
| Pantalla completa | F11 |

También funciona con joystick: se configura desde el menú de DuckStation.

## Problemas comunes

- **"No encuentro el disco"**: el `.cue` tiene que estar dentro de `games\RE3`, `games\CTR` o `games\Spider-Man`.
- **"No pude abrir el juego"**: DuckStation tiene que estar descomprimido directamente en `emulator\`.
- **Pantalla negra al arrancar**: falta la BIOS en `emulator\bios`.
- **No se ven las texturas HD**: revisá que los archivos estén en `emulator\textures\<número del juego>\replacements`.
- **Va lento**: bajá la resolución interna en DuckStation (Settings → Graphics).

## Desde el código

La app está hecha con [Godot 4.7](https://godotengine.org/). El proyecto está en `Launcher\`; `empaquetar.gd` genera el `.pck`. `crear-paquete.ps1` arma una versión portable completa **para uso personal** a partir de tu instalación (las rutas están al principio del script).

## Aviso legal

Proyecto personal, no oficial y sin fines de lucro. *Resident Evil* es marca de Capcom; *Crash Team Racing* de Activision / Sony; *Spider-Man* y *Venom* de Marvel. Las capturas se muestran solo para ilustrar el funcionamiento. No compartas juegos, BIOS ni texturas extraídas de ellos.
