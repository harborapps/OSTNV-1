"""OSTNV-1 handheld housing with light hood (v0), for text-to-cad (https://github.com/earthtojake/text-to-cad).

Two printed parts:
  shell      the body: screen window + light hood on the back, button holes and power-switch slot on top,
             USB-C charging slot on the bottom, four screw bosses at the front (M3 heat-set inserts)
  front_lid  screws onto the front: lens window for the TC001 and a cradle that holds the camera

The part sizes below are typical values, NOT measurements of your parts. Before printing,
measure your screen board, TC001, battery holder and charge board with calipers and change the
numbers (or tune them in the text-to-cad viewer). Then print a test piece: see cad/README.md.

    cad run cad/housing.py
    cad model export <id> shell.stl
"""

import build123d as bd
from cad import model

# ---- parts inside (measure yours) ----
SCREEN_W = model.param("screen_w", 96.0, min=60, max=140, unit="mm")      # 4" HDMI board, long side
SCREEN_H = model.param("screen_h", 62.0, min=40, max=100, unit="mm")      # board, short side
SCREEN_T = model.param("screen_t", 9.0, min=3, max=25, unit="mm")        # board + glass, without connectors
VIEW_W = model.param("view_w", 87.0, min=40, max=130, unit="mm")         # visible display area
VIEW_H = model.param("view_h", 53.0, min=30, max=90, unit="mm")
VIEW_DX = model.param("view_dx", 0.0, min=-20, max=20, unit="mm")        # display offset from board centre
CAM_L = model.param("cam_l", 70.0, min=30, max=100, unit="mm")           # TC001 body
CAM_W = model.param("cam_w", 30.0, min=15, max=50, unit="mm")
CAM_T = model.param("cam_t", 13.0, min=6, max=30, unit="mm")
LENS_D = model.param("lens_d", 12.0, min=5, max=30, unit="mm")           # lens window diameter
LENS_FROM_END = model.param("lens_from_end", 15.0, min=5, max=60, unit="mm")  # lens centre to the camera's far end
INNER_D = model.param("inner_depth", 48.0, min=25, max=90, unit="mm")    # room for Pi, 2x18650 holder, boost board

# ---- printing ----
WALL = model.param("wall", 2.4, min=1.6, max=4, unit="mm")
FIT = model.param("fit", 0.4, min=0, max=1, unit="mm")                   # clearance around each part
HOOD = model.param("hood_depth", 25.0, min=0, max=60, unit="mm")         # light hood behind the screen
BUTTON_D = model.param("button_d", 12.3, min=6, max=20, unit="mm")       # 12 mm momentary buttons
INSERT_D = model.param("insert_hole_d", 4.0, min=2.5, max=6, unit="mm")  # M3 heat-set insert hole
SCREW_D = model.param("screw_clear_d", 3.4, min=2.5, max=5, unit="mm")

BOSS = 8.0  # screw boss width


def _inner():
    w = SCREEN_W + 2 * FIT
    h = SCREEN_H + 2 * FIT
    d = SCREEN_T + INNER_D
    return w, h, d


def shell_body():
    w, h, d = _inner()
    W, H, D = w + 2 * WALL, h + 2 * WALL, d + WALL  # back wall closed, front open
    # Box with its back face on z=0, open front at z=D.
    body = bd.Box(W, H, D, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))
    body -= bd.Pos(0, 0, WALL) * bd.Box(w, h, d, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))
    # Screen window through the back wall.
    body -= bd.Pos(VIEW_DX, 0, 0) * bd.Box(VIEW_W, VIEW_H, WALL, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))
    # Light hood: a tube behind the window that blocks stray light around the eyes.
    if HOOD > 0:
        # Outside flush with the body and inside flush with the window, so it prints hood-down with no overhang.
        hood_o = bd.Box(W, H, HOOD, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MAX))
        hood_i = bd.Pos(VIEW_DX, 0, 0) * bd.Box(VIEW_W, VIEW_H, HOOD,
                                                align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MAX))
        body += hood_o - hood_i
    # Screw bosses in the four inner corners, flush with the open front.
    bz = WALL + SCREEN_T + 2 + BOSS  # wedges start behind the screen so they don't press on it
    for sx in (-1, 1):
        for sy in (-1, 1):
            x, y = sx * (w / 2 - BOSS / 2), sy * (h / 2 - BOSS / 2)
            boss = bd.Pos(x, y, bz) * bd.Box(BOSS, BOSS, D - bz, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))
            # 45-degree wedge under the boss, growing out of the corner, so it prints without support.
            cx, cy = sx * (w / 2 - 0.25), sy * (h / 2 - 0.25)
            wedge = bd.loft([bd.Plane.XY.offset(bz - BOSS) * bd.Pos(cx, cy) * bd.Rectangle(0.5, 0.5),
                             bd.Plane.XY.offset(bz) * bd.Pos(x, y) * bd.Rectangle(BOSS, BOSS)])
            body += boss + wedge
            body -= bd.Pos(x, y, D - 8) * bd.Cylinder(INSERT_D / 2, 8, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))
    # Top (+Y): three buttons (MODE, ZOOM, POWER) and a latching-switch slot.
    top_z = WALL + SCREEN_T + INNER_D * 0.45
    for x in (-24, -8, 8):
        body -= bd.Pos(x, H / 2 - WALL / 2, top_z) * bd.Rot(90, 0, 0) * bd.Cylinder(BUTTON_D / 2, WALL * 3)
    body -= bd.Pos(28, H / 2 - WALL / 2, top_z) * bd.Box(13.5, WALL * 3, 8.5)
    # Bottom (-Y): USB-C charging slot.
    body -= bd.Pos(0, -H / 2 + WALL / 2, WALL + SCREEN_T + INNER_D * 0.6) * bd.Box(10, WALL * 3, 4.5)
    body.label = "shell"
    body.color = "#2b2d31"
    return body


def front_lid_body():
    w, h, d = _inner()
    W, H = w + 2 * WALL, h + 2 * WALL
    T = WALL + 0.6
    lid = bd.Box(W, H, T, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))
    for sx in (-1, 1):
        for sy in (-1, 1):
            x, y = sx * (w / 2 - BOSS / 2), sy * (h / 2 - BOSS / 2)
            lid -= bd.Pos(x, y, 0) * bd.Cylinder(SCREW_D / 2, T, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))
            lid -= bd.Pos(x, y, T - 1.8) * bd.Cylinder(3.1, 1.8, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))  # M3 head recess
    # Camera lies flat against the inside of the lid, lens facing out, centred left-right.
    lens_x = CAM_L / 2 - LENS_FROM_END
    lid -= bd.Pos(lens_x, 0, 0) * bd.Cylinder(LENS_D / 2 + FIT, T, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))
    # Cradle: two rails along the camera's long sides and one end stop, on the inner face (z<0).
    rail_h = CAM_T * 0.7
    for sy in (-1, 1):
        rail = bd.Box(CAM_L * 0.8, 2.4, rail_h, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MAX))
        lid += bd.Pos(0, sy * (CAM_W / 2 + FIT + 1.2), 0) * rail
    lid += bd.Pos(CAM_L / 2 + FIT + 1.2, 0, 0) * bd.Box(2.4, CAM_W * 0.6, rail_h, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MAX))
    lid.label = "front_lid"
    lid.color = "#3a3d44"
    return lid


@model
def shell():
    return shell_body()


@model
def front_lid():
    return front_lid_body()


@model
def housing():
    """Both parts in place, lid on the front."""
    w, h, d = _inner()
    s = shell().shape
    l = bd.Pos(0, 0, d + WALL) * front_lid().shape
    s.label, l.label = "shell", "front_lid"
    return bd.Compound(children=[s, l], label="housing")


if __name__ == "__main__":
    shell()
    front_lid()
    housing()
