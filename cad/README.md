# Housing (v0): handheld with light hood

![Housing, exploded](housing.png)

Two printed parts, modelled with [text-to-cad](https://github.com/earthtojake/text-to-cad) (build123d):

| Part | File | Print |
|---|---|---|
| Shell: screen window + light hood on the back, MODE / ZOOM / POWER buttons and power-switch slot on top, USB-C charging slot underneath, four M3 screw bosses | `exports/shell.stl` | Hood side down, no supports needed except the small side holes (tiny bridges) |
| Front lid: TC001 lens window and a cradle that holds the camera flat against it | `exports/front_lid.stl` | Flat side down (cradle rails up), no supports |

`exports/housing.step` has both, for any CAD program. Hardware: four M3 heat-set inserts (4 mm hole) and four M3×8 screws.

## Measure before you print

The sizes in `housing.py` are typical values, not measurements of your parts. Screen boards, battery holders and charge boards vary by seller. With calipers, measure:

- the screen board (`screen_w`, `screen_h`, `screen_t`) and its visible area (`view_w`, `view_h`, `view_dx` if it isn't centred)
- the TC001 (`cam_l`, `cam_w`, `cam_t`) and where its lens sits (`lens_d`, `lens_from_end`)
- that the Pi Zero, the 2×18650 holder and the charge board fit in `inner_depth` behind the screen

Then rebuild and export:

```bash
curl -fsSL https://texttocad.dev/install.sh | sh     # once: installs `cad` and the viewer plugin
cad server start
cad run cad/housing.py                               # prints each part's id and a viewer link
cad model export <shell id> cad/exports/shell.stl
cad model export <front_lid id> cad/exports/front_lid.stl
```

Or open `housing.py` in Claude Code with the text-to-cad plugin and ask for changes ("make the hood 35 mm deep", "move the buttons to the right side"). The numbers can also be tuned live in the viewer.

Tip: print just the back 10 mm of the shell first (cut it in your slicer) to check the screen fit before the full print.

## Not in v0 yet

- Clips that hold the screen against the window (for now: a strip of foam tape or hot glue)
- Mounts for the Pi, battery holder and charge board (double-sided foam tape works)
- The VR-shell goggle version
