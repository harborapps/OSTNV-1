"""Physical buttons (via gpiozero) and keyboard shortcuts.

Default wiring (BCM numbering, each button between the pin and GND,
internal pull-ups are used so no resistors are needed):

  GPIO 5  - MODE:  short press = next palette,  hold 1 s = dim/bright
  GPIO 6  - ZOOM:  short press = 1x / 2x / 4x,  hold 1 s = overlay on/off
  GPIO 13 - POWER: hold 3 s = safe shutdown

Keyboard (window mode): p palette, z zoom, d dim, o overlay, c detail, q quit.
"""

from __future__ import annotations

import subprocess
import threading

from .render import ViewState

DEFAULT_PINS = {"mode": 5, "zoom": 6, "power": 13}


class Controls:
    def __init__(self, state: ViewState, pins: dict[str, int] | None = None,
                 allow_shutdown: bool = True):
        self.state = state
        self.quit = threading.Event()
        self.allow_shutdown = allow_shutdown
        self._buttons = []
        self._lock = threading.Lock()
        self._setup_gpio(pins or DEFAULT_PINS)

    # -- GPIO -------------------------------------------------------------------

    def _setup_gpio(self, pins: dict[str, int]) -> None:
        try:
            from gpiozero import Button
        except ImportError:
            return  # not on a Pi, or gpiozero not installed: keyboard only
        try:
            mode = Button(pins["mode"], hold_time=1.0, bounce_time=0.03)
            zoom = Button(pins["zoom"], hold_time=1.0, bounce_time=0.03)
            power = Button(pins["power"], hold_time=3.0, bounce_time=0.03)
        except Exception as exc:  # no GPIO chip available, etc.
            print(f"[controls] GPIO unavailable ({exc}); keyboard only")
            return
        self._wire(mode, short=self.state.next_palette, held=self.state.toggle_dim)
        self._wire(zoom, short=self.state.next_zoom, held=self._toggle_overlay)
        power.when_held = self._shutdown
        self._buttons = [mode, zoom, power]

    def _wire(self, button, short, held) -> None:
        """Short press fires on release unless the hold action already fired."""
        flags = {"held": False}

        def on_held():
            flags["held"] = True
            with self._lock:
                held()

        def on_released():
            if not flags["held"]:
                with self._lock:
                    short()
            flags["held"] = False

        button.when_held = on_held
        button.when_released = on_released

    def _toggle_overlay(self) -> None:
        self.state.overlay = not self.state.overlay
        self.state.flash("overlay on" if self.state.overlay else "overlay off")

    def _shutdown(self) -> None:
        self.state.flash("shutting down", frames=100)
        self.quit.set()
        if self.allow_shutdown:
            subprocess.Popen(["sudo", "shutdown", "-h", "now"])

    # -- keyboard -----------------------------------------------------------------

    def handle_key(self, key: int) -> None:
        if key < 0 or key == 255:
            return
        ch = chr(key).lower()
        with self._lock:
            if ch == "p":
                self.state.next_palette()
            elif ch == "z":
                self.state.next_zoom()
            elif ch == "d":
                self.state.toggle_dim()
            elif ch == "o":
                self._toggle_overlay()
            elif ch == "c":
                self.state.detail = not self.state.detail
                self.state.flash("detail on" if self.state.detail else "detail off")
            elif ch in ("q", "\x1b"):
                self.quit.set()

    def close(self) -> None:
        for b in self._buttons:
            b.close()
