# OSTNV-1 build guide

## Parts

| Part | Notes | Approx. cost |
|---|---|---|
| Topdon TC001 (USB-C / Android version) | **256×192 native sensor.** Not the "TC001 Mini" (96×96) or "Lite". | ~$150 |
| Raspberry Pi Zero 2 W | | ~$15 |
| microSD card, 16–32 GB | Raspberry Pi OS Lite (64-bit) | ~$8 |
| Small heatsink for the Zero | | ~$5 |
| Micro-USB (male) → USB-C (female) OTG adapter | The Zero's data port is micro-USB | ~$6 |
| 4" HDMI IPS screen, 800×480 | HDMI (not SPI or DPI) so it runs 25 fps and leaves GPIO free | ~$35–45 |
| Mini-HDMI → HDMI adapter or short cable | Or a flat FPC adapter kit for a slimmer build | ~$5–8 |
| 2× 18650 cells (protected) + 1S holder | Wired in **parallel** (3.7 V nominal) | ~$15 |
| 1S charge + 5 V boost module, ≥2 A out, USB-C charging | e.g. IP5306-style "18650 power bank" board | ~$5–8 |
| Latching power switch | Between the boost module and the 5 V rail | ~$2 |
| 3× momentary push buttons | Mode, zoom, power | ~$3 |
| 3D-printed housing with light hood | Filament; model and STLs in [cad/](../cad/README.md). Measure your parts first | ~$10 |
| *Optional:* VR headset shell | Turns the 4" screen into goggles | ~$15 |

**Total, not counting the TC001: about $110–140.**

## Wiring

```
                    ┌─────────────────────────────┐
 TC001 ──USB-C──OTG─┤ micro-USB "USB" (data) port │
                    │                             │
 4" screen ◄─HDMI───┤ mini-HDMI                   │  Raspberry Pi Zero 2 W
                    │                             │
 5 V rail ──────────┤ pin 2 (5V)  / pin 6 (GND)   │
                    │                             │
 MODE  button ──────┤ pin 29 (GPIO 5)  + GND 30   │
 ZOOM  button ──────┤ pin 31 (GPIO 6)  + GND 34   │
 POWER button ──────┤ pin 33 (GPIO 13) + GND 39   │
                    └─────────────────────────────┘

 18650 ×2 (parallel) → charge/boost module → switch → 5 V rail → Pi + screen power
```

- Buttons go between the GPIO pin and ground. No resistors needed (internal pull-ups).
- Power the screen from the same 5 V rail (most 4" HDMI screens take 5 V on a micro-USB port).
- Budget about 1.5–2 A at 5 V for the Pi, screen and camera together.

## Software setup

1. Flash **Raspberry Pi OS Lite (64-bit)** with Raspberry Pi Imager. In the imager settings, set Wi-Fi, a username, and enable SSH.
2. Boot, SSH in, then:
   ```bash
   sudo apt install -y git
   git clone https://github.com/harborapps/OSTNV-1.git
   cd OSTNV-1
   sudo ./scripts/install.sh
   sudo reboot
   ```
3. After reboot the viewer starts on its own. If the screen stays on the text console, see troubleshooting below.

## Controls

| Button | Short press | Hold |
|---|---|---|
| MODE | next palette (white hot → black hot → ironbow → rainbow → red night) | 1 s: dim / bright |
| ZOOM | 1× → 2× → 4× | 1 s: overlay on/off |
| POWER | — | 3 s: safe shutdown |

## Troubleshooting

- **Camera not found:** run `v4l2-ctl --list-devices`. The TC001 usually shows up as `USB Camera`. Pass its node explicitly with `--device /dev/videoN` in `systemd/ostnv.service`.
- **Screen shows the wrong resolution or nothing:** add `video=HDMI-A-1:800x480M@60` to the end of `/boot/firmware/cmdline.txt` (one line, space-separated), then reboot.
- **Check speed:** `python3 -m ostnv --demo --bench 300` prints render fps. It should stay well above the camera's 25 fps.
- **Logs:** `journalctl -u ostnv -f`

## Next steps

- Housing: handheld with hood v0 is in [cad/](../cad/README.md); next, screen clips and internal mounts, then the VR-shell goggle version
- Battery level on screen
- Optional fusion with an IMX462 low-light camera + 850 nm IR illuminator
