# OSTNV-1

Open-source thermal night vision viewer. A Topdon TC001 thermal camera, a Raspberry Pi Zero 2 W and a 4" screen, for about $260–290 in parts.

![Demo render](docs/demo-preview.png)

*Synthetic demo scene: white hot, ironbow, red night, and black hot at 2× zoom.*

## Features

- Reads the TC001's raw 16-bit thermal data directly (real temperatures, not the camera's 8-bit preview)
- Its own auto-gain with smoothing, plus a local-contrast boost so people and animals stand out from the background
- Palettes: white hot, black hot, ironbow, rainbow, and **red night** (keeps your eyes dark-adapted)
- 1× / 2× / 4× digital zoom, center spot temperature, hottest-point marker
- Dim mode for night use
- Draws straight to the framebuffer, so no desktop is needed and it boots straight into the viewer
- Three physical buttons, including a safe shutdown

## Quick start

On the Pi: see [docs/BUILD.md](docs/BUILD.md) for parts, wiring and setup.

On a laptop, without any hardware:

```bash
pip install -r requirements.txt
python3 -m ostnv --demo --window      # synthetic scene, keys: p z d o c q
python3 -m ostnv --window             # with a TC001 plugged in
python3 -m pytest
```

## How it works

```
TC001 (UVC, 256x384 YUYV @ 25 Hz)
  └─ bottom half = raw thermal, uint16 in 1/64 K
       └─ auto gain → CLAHE → zoom → palette → resize → overlays → /dev/fb0
```

The TC001 frame format is as documented by Les Wright's [PyThermalCamera](https://github.com/leswright1977/PyThermalCamera).

## Layout

```
ostnv/camera.py    TC001 reader + synthetic demo camera
ostnv/render.py    image pipeline, palettes, overlays
ostnv/display.py   framebuffer / window output
ostnv/controls.py  GPIO buttons + keyboard
ostnv/__main__.py  entry point and CLI flags
scripts/install.sh Pi installer (packages, service, console hiding)
systemd/           boot service
cad/               printable housing (text-to-cad model, STL/STEP)
```
