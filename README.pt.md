# PS1 Remastered

[Español](README.md) · [English](README.en.md) · **Português**

Um lançador para jogar **Resident Evil 3: Nemesis**, **Crash Team Racing** e **Spider-Man** (PS1) no PC em alta definição: texturas refeitas com inteligência artificial, alta resolução, trapaças com um clique e a opção de jogar Spider-Man **como Venom**.

![O aplicativo](docs/app-pt.jpg)

> **Este repositório não inclui jogos, BIOS, texturas nem o emulador.** Apenas o código. Você precisa das cópias dos **seus próprios discos** e da BIOS do **seu próprio console**.

## O que faz

| | |
|---|---|
| Resolução | Até 8x-9x a original, com correção dos polígonos que tremem (PGXP) e antialiasing |
| Tela larga | 16:9 no Crash e no Spider-Man (RE3 fica em 4:3 porque os cenários são imagens fixas) |
| Texturas HD | Extraídas **direto do disco** e ampliadas 4x com Real-ESRGAN na sua placa de vídeo |
| Trapaças | Vida infinita, desbloquear tudo etc., sem digitar códigos |
| Venom | Um mod para Spider-Man: corpo, texturas e retrato do Venom, com todos os movimentos do jogo |
| Idiomas | Espanhol, inglês e português |

## Capturas

**Jogando como Venom**

![Venom no menu do jogo](docs/venom-menu.jpg)

![Venom parado, correndo, pulando, lutando](docs/venom-moves.jpg)

**Spider-Man clássico com texturas HD**

![Spider-Man com texturas HD](docs/spiderman-hd.jpg)

## Requisitos

- Windows 10 ou 11 de 64 bits.
- Uma placa de vídeo com Vulkan (testado numa GTX 1660 SUPER).
- [DuckStation](https://github.com/stenzek/duckstation/releases), o emulador (download oficial).
- A BIOS do seu PlayStation.
- Seus discos em formato `.bin` + `.cue` (versões USA: `SLUS-00923`, `SCUS-94426`, `SLUS-00875`).
- Para as texturas HD e o Venom: [Python 3.10+](https://www.python.org/downloads/) e [Real-ESRGAN ncnn Vulkan](https://github.com/xinntao/Real-ESRGAN/releases).

## Instalação passo a passo

1. Baixe `PS1Remastered-app.zip` em [Releases](../../releases) e descompacte onde quiser, por exemplo `D:\PS1Remastered`.
2. Baixe o DuckStation (o `.zip` para Windows x64) e descompacte **dentro da pasta `emulator`**. Mantenha o `portable.txt`, o `settings.ini` e a pasta `gamesettings` que já estão lá.
3. Copie sua BIOS para `emulator\bios`.
4. Copie cada jogo (`.bin` e `.cue`) para a sua pasta:

   ```
   games\RE3\
   games\CTR\
   games\Spider-Man\
   ```

5. Abra o **`PS1 Remastered.exe`**, escolha um jogo e clique em **JOGAR HD**.

## Texturas HD

Abra o PowerShell na pasta do programa. Uma única vez:

```powershell
pip install -r requirements.txt
```

Descompacte o Real-ESRGAN em `tools\RealESRGAN` (deve ficar `tools\RealESRGAN\realesrgan-ncnn-vulkan.exe`).

### Spider-Man (poucos minutos)

```powershell
python texturas\psxdisc.py extraer "games\Spider-Man\Spider-Man (USA).bin" extraido\Spider-Man
```

```powershell
python texturas\hd_desde_disco.py spiderman extraido\Spider-Man emulator\textures\SLUS-00875\replacements tools\RealESRGAN
```

### Crash Team Racing (bem mais demorado: são 76.000)

```powershell
python texturas\psxdisc.py extraer "games\CTR\CTR - Crash Team Racing (USA).bin" extraido\CTR
```

```powershell
python texturas\hd_desde_disco.py ctr extraido\CTR emulator\textures\SCUS-94426\replacements tools\RealESRGAN
```

### Resident Evil 3 (os cenários)

```powershell
python texturas\psxdisc.py extraer "games\RE3\Resident Evil 3 - Nemesis (USA).bin" extraido\RE3
```

```powershell
python texturas\re3_fondos.py extraido\RE3 emulator\textures\SLUS-00923\dumps
```

```powershell
powershell -ExecutionPolicy Bypass -File tools\mejorar-texturas.ps1 -Raiz emulator\textures
```

### Resident Evil 3: fogo, explosões e zumbis (opcional)

Estas texturas não podem ser tiradas direto do disco: ative **Dump Textures** nas opções de textura do emulador, jogue um pouco e depois rode:

```powershell
python texturas\re3_efectos.py emulator\textures\SLUS-00923\dumps emulator\textures\SLUS-00923\replacements tools\RealESRGAN
```

As camadas da frente (colunas, lonas, grades) de **todos os cenários** saem direto do disco e são montadas com os fundos HD já gerados, sem precisar jogar. Leva vários minutos:

```powershell
python texturas\re3_capas_disco.py extraido\RE3 emulator\textures\SLUS-00923\replacements
```

Use o nome exato do seu arquivo `.bin`. A aba **Texturas HD** do aplicativo também converte o que aparecer de novo enquanto você joga (no jogo, **F9** carrega).

## Jogar como Venom

O mod cria uma **cópia** do seu disco; o original não é modificado.

```powershell
python mods\venom_mod.py "games\Spider-Man\Spider-Man (USA).bin" mods\Venom
```

Depois o aplicativo mostra **Jogar como: Spider-Man / Venom**. O padrão é o Spider-Man clássico.

Como funciona: pega as partes do corpo e as texturas do Venom que já está no disco (o chefe) e monta sobre o esqueleto do Spidey, assim ele anda, pula, luta e lança teia sem se desmontar. Também troca o retrato do marcador. Os movimentos são os do Spider-Man, e como poder próprio ele tem teia orgânica infinita.

## Trapaças

O aplicativo mostra as mais usadas como interruptores; com **Ver todas** ou a busca, as demais. As listas de códigos não estão incluídas: copie `SLUS-00923.cht`, `SCUS-94426.cht` e `SLUS-00875.cht` (por exemplo do [banco de trapaças do DuckStation](https://github.com/duckstation/chtdb)) para `emulator\cheats`.

## Controles no teclado

| PlayStation | Teclado |
|---|---|
| X / Círculo / Quadrado / Triângulo | K / L / J / I |
| Direcionais | Setas |
| Analógico esquerdo / direito | WASD / TFGH |
| L1 / R1 / L2 / R2 | Q / E / 1 / 3 |
| Start / Select | Enter / Backspace |
| Menu do emulador | Esc |
| Salvar / carregar rápido | F2 / F1 |
| Tela cheia | F11 |

Controles (joystick) também funcionam: configure no menu do DuckStation.

## Problemas comuns

- **"Não encontrei o disco"**: o `.cue` precisa estar em `games\RE3`, `games\CTR` ou `games\Spider-Man`.
- **"Não consegui abrir o jogo"**: o DuckStation precisa estar descompactado direto em `emulator\`.
- **Tela preta ao iniciar**: falta a BIOS em `emulator\bios`.
- **Sem texturas HD**: confira se os arquivos estão em `emulator\textures\<número do jogo>\replacements`.
- **Lento**: reduza a resolução interna no DuckStation (Settings → Graphics).

## Pelo código

O aplicativo é feito em [Godot 4.7](https://godotengine.org/). O projeto está em `Launcher\`; `empaquetar.gd` gera o `.pck`. `crear-paquete.ps1` monta uma versão portátil completa **para uso pessoal** a partir da sua instalação (os caminhos estão no início do script).

## Aviso legal

Projeto pessoal, não oficial e sem fins lucrativos. *Resident Evil* é marca da Capcom; *Crash Team Racing* da Activision / Sony; *Spider-Man* e *Venom* da Marvel. As capturas servem apenas para ilustrar o funcionamento. Não compartilhe jogos, BIOS nem texturas extraídas deles.
