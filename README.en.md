# PS1 Remastered

[Español](README.md) · **English** · [Português](README.pt.md)

A launcher to play **Resident Evil 3: Nemesis**, **Crash Team Racing** and **Spider-Man** (PS1) on PC in high definition: AI-upscaled textures, high resolution, one-click cheats, and the option to play Spider-Man **as Venom**.

![The app](docs/app-en.jpg)

> **This repository does not include games, BIOS, textures or the emulator.** Only code. You need dumps of **your own discs** and the BIOS from **your own console**.

## What it does

| | |
|---|---|
| Resolution | Up to 8x-9x the original, with wobbly-polygon correction (PGXP) and antialiasing |
| Widescreen | 16:9 in Crash and Spider-Man (RE3 stays 4:3 because its backgrounds are still images) |
| HD textures | Extracted **straight from the disc** and upscaled 4x with Real-ESRGAN on your graphics card |
| Cheats | Infinite health, unlock everything and more, without typing codes |
| Venom | A Spider-Man mod: Venom's body, textures and HUD portrait, with every move in the game |
| Languages | Spanish, English and Portuguese |

## Screenshots

**Playing as Venom**

![Venom in the game menu](docs/venom-menu.jpg)

![Venom standing, running, jumping, fighting](docs/venom-moves.jpg)

**Classic Spider-Man with HD textures**

![Spider-Man with HD textures](docs/spiderman-hd.jpg)

## Requirements

- Windows 10 or 11, 64-bit.
- A Vulkan-capable graphics card (tested on a GTX 1660 SUPER).
- [DuckStation](https://github.com/stenzek/duckstation/releases), the emulator (official download).
- Your PlayStation's BIOS.
- Your discs dumped as `.bin` + `.cue` (USA versions: `SLUS-00923`, `SCUS-94426`, `SLUS-00875`).
- For HD textures and Venom: [Python 3.10+](https://www.python.org/downloads/) and [Real-ESRGAN ncnn Vulkan](https://github.com/xinntao/Real-ESRGAN/releases).

## Step-by-step install

1. Download `PS1Remastered-app.zip` from [Releases](../../releases) and unzip it anywhere, e.g. `D:\PS1Remastered`.
2. Download DuckStation (Windows x64 `.zip`) and unzip it **into the `emulator` folder**. Keep the `portable.txt`, `settings.ini` and `gamesettings` already there.
3. Copy your BIOS into `emulator\bios`.
4. Copy each game (`.bin` and `.cue`) into its folder:

   ```
   games\RE3\
   games\CTR\
   games\Spider-Man\
   ```

5. Open **`PS1 Remastered.exe`**, pick a game and press **PLAY HD**.

## HD textures

Open PowerShell in the program folder. Once:

```powershell
pip install -r requirements.txt
```

Unzip Real-ESRGAN into `tools\RealESRGAN` (you should have `tools\RealESRGAN\realesrgan-ncnn-vulkan.exe`).

### Spider-Man (a few minutes)

```powershell
python texturas\psxdisc.py extraer "games\Spider-Man\Spider-Man (USA).bin" extraido\Spider-Man
```

```powershell
python texturas\hd_desde_disco.py spiderman extraido\Spider-Man emulator\textures\SLUS-00875\replacements tools\RealESRGAN
```

### Crash Team Racing (much longer: there are 76,000)

```powershell
python texturas\psxdisc.py extraer "games\CTR\CTR - Crash Team Racing (USA).bin" extraido\CTR
```

```powershell
python texturas\hd_desde_disco.py ctr extraido\CTR emulator\textures\SCUS-94426\replacements tools\RealESRGAN
```

### Resident Evil 3 (backgrounds)

```powershell
python texturas\psxdisc.py extraer "games\RE3\Resident Evil 3 - Nemesis (USA).bin" extraido\RE3
```

```powershell
python texturas\re3_fondos.py extraido\RE3 emulator\textures\SLUS-00923\dumps
```

```powershell
powershell -ExecutionPolicy Bypass -File tools\mejorar-texturas.ps1 -Raiz emulator\textures
```

### Resident Evil 3: fire, explosions and zombies (optional)

These textures can't be taken straight from the disc: turn on **Dump Textures** in the emulator's texture options, play for a while, then run:

```powershell
python texturas\re3_efectos.py emulator\textures\SLUS-00923\dumps emulator\textures\SLUS-00923\replacements tools\RealESRGAN
```

The foreground layers (columns, tarps, railings) of **every room** are read straight from the disc and rebuilt from the HD backgrounds you already generated, no playing needed. It takes several minutes:

```powershell
python texturas\re3_capas_disco.py extraido\RE3 emulator\textures\SLUS-00923\replacements
```

Use the exact name of your `.bin` file. The app's **HD textures** tab also converts anything new that shows up while you play (press **F9** in game to load it).

## Play as Venom

The mod creates a **copy** of your disc; the original is never modified.

```powershell
python mods\venom_mod.py "games\Spider-Man\Spider-Man (USA).bin" mods\Venom
```

The app then shows **Play as: Spider-Man / Venom**. Classic Spider-Man is the default.

How it works: it takes the body parts and textures of the Venom boss already on the disc and mounts them on Spidey's skeleton, so he walks, jumps, fights and shoots webs without breaking apart. It also swaps the HUD portrait. The moves are Spider-Man's, and as his own power he has unlimited organic webbing.

## Cheats

The app shows the most popular cheats as switches; **Show all** or the search box reveal the rest. Code lists are not included: copy `SLUS-00923.cht`, `SCUS-94426.cht` and `SLUS-00875.cht` (for example from [DuckStation's cheat database](https://github.com/duckstation/chtdb)) into `emulator\cheats`.

## Keyboard controls

| PlayStation | Keyboard |
|---|---|
| Cross / Circle / Square / Triangle | K / L / J / I |
| D-pad | Arrow keys |
| Left / right stick | WASD / TFGH |
| L1 / R1 / L2 / R2 | Q / E / 1 / 3 |
| Start / Select | Enter / Backspace |
| Emulator menu | Esc |
| Quick save / load | F2 / F1 |
| Fullscreen | F11 |

Gamepads work too: set them up in DuckStation's menu.

## Troubleshooting

- **"Disc not found"**: the `.cue` must be inside `games\RE3`, `games\CTR` or `games\Spider-Man`.
- **"Could not start the game"**: DuckStation must be unzipped directly into `emulator\`.
- **Black screen on boot**: the BIOS is missing from `emulator\bios`.
- **No HD textures**: check the files are in `emulator\textures\<game serial>\replacements`.
- **Slow**: lower the internal resolution in DuckStation (Settings → Graphics).

## From source

The app is built with [Godot 4.7](https://godotengine.org/). The project is in `Launcher\`; `empaquetar.gd` builds the `.pck`. `crear-paquete.ps1` assembles a full portable copy **for personal use** from your own setup (paths are at the top of the script).

## Legal

Unofficial, non-commercial hobby project. *Resident Evil* is a trademark of Capcom; *Crash Team Racing* of Activision / Sony; *Spider-Man* and *Venom* of Marvel. Screenshots are only shown to illustrate how it works. Do not share games, BIOS files or textures extracted from them.
