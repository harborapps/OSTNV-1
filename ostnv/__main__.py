"""Entry point:  python3 -m ostnv [options]

Examples
  python3 -m ostnv                      # TC001 -> /dev/fb0 (on the Pi)
  python3 -m ostnv --window             # TC001 -> desktop window
  python3 -m ostnv --demo --window      # no hardware: synthetic scene
  python3 -m ostnv --demo --bench 200   # measure render speed, no display
"""

from __future__ import annotations

import argparse
import time

from .camera import DemoCamera, TC001Camera
from .controls import Controls
from .render import PALETTE_NAMES, Renderer, ViewState


def parse_args(argv=None):
    p = argparse.ArgumentParser(prog="ostnv", description="OSTNV-1 thermal viewer")
    p.add_argument("--device", help="thermal camera video node (default: auto, then /dev/video0)")
    p.add_argument("--demo", action="store_true", help="use a synthetic scene instead of the camera")
    p.add_argument("--window", action="store_true", help="show in a desktop window instead of /dev/fb0")
    p.add_argument("--fullscreen", action="store_true", help="fullscreen window (with --window)")
    p.add_argument("--fb", default="/dev/fb0", help="framebuffer device (default /dev/fb0)")
    p.add_argument("--size", default="800x480", help="output size for window/bench mode")
    p.add_argument("--fill", action="store_true", help="crop to fill the screen instead of letterboxing")
    p.add_argument("--palette", default="white hot", choices=PALETTE_NAMES)
    p.add_argument("--no-detail", action="store_true", help="disable local contrast boost")
    p.add_argument("--no-shutdown", action="store_true", help="power button quits instead of shutting down")
    p.add_argument("--bench", type=int, metavar="N", help="render N frames headless and print fps")
    return p.parse_args(argv)


def main(argv=None) -> int:
    args = parse_args(argv)
    w, h = (int(v) for v in args.size.lower().split("x"))

    if args.bench:
        from .display import NullDisplay
        display = NullDisplay(w, h)
    elif args.window:
        from .display import WindowDisplay
        display = WindowDisplay(w, h, fullscreen=args.fullscreen)
    else:
        from .display import FramebufferDisplay
        display = FramebufferDisplay(args.fb)

    camera = DemoCamera(fps=1000 if args.bench else 25) if args.demo else TC001Camera(args.device)
    renderer = Renderer(width=display.size[0], height=display.size[1], fill=args.fill)
    state = ViewState(palette=PALETTE_NAMES.index(args.palette), detail=not args.no_detail)
    controls = Controls(state, allow_shutdown=not args.no_shutdown)

    frames, t_start, t_report = 0, time.monotonic(), time.monotonic()
    try:
        while not controls.quit.is_set():
            raw = camera.read()
            display.show(renderer.render(raw, state))
            controls.handle_key(display.poll_key())
            frames += 1
            if args.bench and frames >= args.bench:
                break
            now = time.monotonic()
            if not args.bench and now - t_report >= 10:
                print(f"[ostnv] {frames / (now - t_start):.1f} fps")
                t_report = now
    except KeyboardInterrupt:
        pass
    finally:
        elapsed = time.monotonic() - t_start
        if args.bench:
            print(f"rendered {frames} frames in {elapsed:.2f}s = {frames / elapsed:.1f} fps")
        controls.close()
        camera.close()
        display.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
