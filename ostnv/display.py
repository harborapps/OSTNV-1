"""Output backends.

* FramebufferDisplay: writes straight to /dev/fb0. No desktop needed, lowest
  overhead, the right choice on Raspberry Pi OS Lite with the 4" HDMI screen.
* WindowDisplay: an OpenCV window, for developing on a desktop or laptop.
"""

from __future__ import annotations

import os

import cv2
import numpy as np


def _read_sys(path: str) -> str:
    with open(path) as f:
        return f.read().strip()


class FramebufferDisplay:
    def __init__(self, device: str = "/dev/fb0"):
        name = os.path.basename(device)
        base = f"/sys/class/graphics/{name}"
        w, h = (int(v) for v in _read_sys(f"{base}/virtual_size").split(","))
        self.bpp = int(_read_sys(f"{base}/bits_per_pixel"))
        try:
            self.stride = int(_read_sys(f"{base}/stride"))
        except OSError:
            self.stride = w * self.bpp // 8
        if self.bpp not in (16, 32):
            raise RuntimeError(f"unsupported framebuffer depth {self.bpp} bpp")
        self.size = (w, h)
        self.fb = np.memmap(device, dtype=np.uint8, mode="r+", shape=(h, self.stride))
        self._hide_cursor()

    @staticmethod
    def _hide_cursor() -> None:
        try:
            with open("/sys/class/graphics/fbcon/cursor_blink", "w") as f:
                f.write("0")
        except OSError:
            pass

    def show(self, bgr: np.ndarray) -> None:
        w, h = self.size
        if bgr.shape[:2] != (h, w):
            bgr = cv2.resize(bgr, (w, h))
        if self.bpp == 32:
            pixels = cv2.cvtColor(bgr, cv2.COLOR_BGR2BGRA)  # XRGB8888 little-endian
        else:
            pixels = cv2.cvtColor(bgr, cv2.COLOR_BGR2BGR565)
        row_bytes = w * self.bpp // 8
        self.fb[:, :row_bytes] = pixels.reshape(h, row_bytes)

    def poll_key(self) -> int:
        return -1  # buttons are handled by controls.py on the device

    def close(self) -> None:
        self.fb[:] = 0
        self.fb.flush()


class WindowDisplay:
    def __init__(self, width: int = 800, height: int = 480, fullscreen: bool = False):
        self.size = (width, height)
        self.name = "OSTNV-1"
        cv2.namedWindow(self.name, cv2.WINDOW_NORMAL)
        if fullscreen:
            cv2.setWindowProperty(self.name, cv2.WND_PROP_FULLSCREEN, cv2.WINDOW_FULLSCREEN)
        else:
            cv2.resizeWindow(self.name, width, height)

    def show(self, bgr: np.ndarray) -> None:
        cv2.imshow(self.name, bgr)

    def poll_key(self) -> int:
        return cv2.waitKey(1) & 0xFF

    def close(self) -> None:
        cv2.destroyAllWindows()


class NullDisplay:
    """Discards frames; used for headless benchmarking (--bench)."""

    def __init__(self, width: int = 800, height: int = 480):
        self.size = (width, height)

    def show(self, bgr: np.ndarray) -> None:
        pass

    def poll_key(self) -> int:
        return -1

    def close(self) -> None:
        pass
