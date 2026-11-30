"""Turns raw thermal frames into a display image.

Pipeline (all at sensor resolution until the final resize, to stay light on a
Pi Zero 2 W):

  raw uint16 -> auto gain (percentile stretch, smoothed over time)
             -> optional local-contrast boost (CLAHE)
             -> digital zoom (center crop)
             -> palette LUT -> resize to screen -> overlays -> brightness
"""

from __future__ import annotations

from dataclasses import dataclass, field

import cv2
import numpy as np

from .camera import raw_to_celsius


def _lut_from_cv(colormap: int) -> np.ndarray:
    gray = np.arange(256, dtype=np.uint8).reshape(256, 1)
    return cv2.applyColorMap(gray, colormap).reshape(256, 3)


def _build_palettes() -> dict[str, np.ndarray]:
    ramp = np.arange(256, dtype=np.uint8)
    white_hot = np.stack([ramp, ramp, ramp], axis=1)
    black_hot = white_hot[::-1].copy()
    red_night = np.stack([np.zeros(256, np.uint8), np.zeros(256, np.uint8), ramp], axis=1)
    return {
        "white hot": white_hot,
        "black hot": black_hot,
        "ironbow": _lut_from_cv(cv2.COLORMAP_INFERNO),
        "rainbow": _lut_from_cv(cv2.COLORMAP_JET),
        "red night": red_night,  # BGR: red only, kinder to dark-adapted eyes
    }


PALETTES = _build_palettes()
PALETTE_NAMES = list(PALETTES)
ZOOM_LEVELS = (1.0, 2.0, 4.0)


@dataclass
class ViewState:
    palette: int = 0
    zoom: int = 0
    brightness: float = 1.0  # 0.15 .. 1.0, applied to the final image
    detail: bool = True      # CLAHE local contrast
    overlay: bool = True     # crosshair temp, hotspot marker, labels
    message: str = ""        # transient on-screen message
    message_frames: int = 0

    def flash(self, text: str, frames: int = 40) -> None:
        self.message, self.message_frames = text, frames

    def next_palette(self) -> None:
        self.palette = (self.palette + 1) % len(PALETTE_NAMES)
        self.flash(PALETTE_NAMES[self.palette])

    def next_zoom(self) -> None:
        self.zoom = (self.zoom + 1) % len(ZOOM_LEVELS)
        self.flash(f"{ZOOM_LEVELS[self.zoom]:g}x")

    def toggle_dim(self) -> None:
        self.brightness = 0.25 if self.brightness > 0.5 else 1.0
        self.flash("dim" if self.brightness < 1 else "bright")


@dataclass
class Renderer:
    width: int = 800
    height: int = 480
    fill: bool = False      # True: crop to fill the screen; False: letterbox
    agc_smoothing: float = 0.85
    _lo: float | None = field(default=None, init=False)
    _hi: float | None = field(default=None, init=False)
    _clahe: object = field(default=None, init=False)

    def __post_init__(self) -> None:
        self._clahe = cv2.createCLAHE(clipLimit=1.5, tileGridSize=(4, 4))

    # -- stages ---------------------------------------------------------------

    def auto_gain(self, raw: np.ndarray) -> np.ndarray:
        """Stretch raw counts to 0-255 between the 1st and 99th percentile.
        The range is smoothed over frames so the image doesn't pump."""
        sample = raw[::4, ::4]
        lo, hi = np.percentile(sample, (1, 99)).astype(np.float32)
        hi = max(hi, lo + 64.0)  # at least 1 K of span, avoids amplifying noise
        a = self.agc_smoothing
        self._lo = lo if self._lo is None else a * self._lo + (1 - a) * lo
        self._hi = hi if self._hi is None else a * self._hi + (1 - a) * hi
        scaled = (raw.astype(np.float32) - self._lo) * (255.0 / (self._hi - self._lo))
        return np.clip(scaled, 0, 255).astype(np.uint8)

    @staticmethod
    def zoom_crop(img: np.ndarray, zoom: float) -> np.ndarray:
        if zoom <= 1:
            return img
        h, w = img.shape[:2]
        ch, cw = int(h / zoom), int(w / zoom)
        y0, x0 = (h - ch) // 2, (w - cw) // 2
        return img[y0:y0 + ch, x0:x0 + cw]

    def fit(self, img: np.ndarray) -> tuple[np.ndarray, tuple[int, int, float]]:
        """Resize to the screen. Returns the canvas and (x_off, y_off, scale)."""
        h, w = img.shape[:2]
        scale = (max if self.fill else min)(self.width / w, self.height / h)
        nw, nh = int(round(w * scale)), int(round(h * scale))
        resized = cv2.resize(img, (nw, nh), interpolation=cv2.INTER_LINEAR)
        canvas = np.zeros((self.height, self.width, 3), np.uint8)
        x0, y0 = (self.width - nw) // 2, (self.height - nh) // 2
        sx0, sy0 = max(0, -x0), max(0, -y0)
        dx0, dy0 = max(0, x0), max(0, y0)
        cw, ch = min(nw - sx0, self.width - dx0), min(nh - sy0, self.height - dy0)
        canvas[dy0:dy0 + ch, dx0:dx0 + cw] = resized[sy0:sy0 + ch, sx0:sx0 + cw]
        return canvas, (x0, y0, scale)

    # -- main entry -----------------------------------------------------------

    def render(self, raw: np.ndarray, state: ViewState) -> np.ndarray:
        gray = self.auto_gain(raw)
        if state.detail:
            gray = self._clahe.apply(gray)

        zoom = ZOOM_LEVELS[state.zoom]
        gray = self.zoom_crop(gray, zoom)
        raw_view = self.zoom_crop(raw, zoom)

        lut = PALETTES[PALETTE_NAMES[state.palette]]
        color = lut[gray]  # (h, w, 3) BGR
        canvas, (x0, y0, scale) = self.fit(color)

        if state.overlay:
            self._draw_overlay(canvas, raw_view, state, x0, y0, scale)
        if state.message_frames > 0:
            self._label(canvas, state.message, (self.width // 2, self.height - 24), center=True)
            state.message_frames -= 1

        if state.brightness < 1.0:
            canvas = cv2.convertScaleAbs(canvas, alpha=state.brightness)
        return canvas

    # -- overlays -------------------------------------------------------------

    def _draw_overlay(self, canvas, raw_view, state, x0, y0, scale) -> None:
        h, w = raw_view.shape
        night = PALETTE_NAMES[state.palette] == "red night"
        ink = (0, 0, 255) if night else (255, 255, 255)

        # Center crosshair + spot temperature.
        cy, cx = h // 2, w // 2
        spot = float(raw_to_celsius(raw_view[cy - 1:cy + 2, cx - 1:cx + 2]).mean())
        px, py = self.width // 2, self.height // 2
        cv2.line(canvas, (px - 14, py), (px - 4, py), ink, 2)
        cv2.line(canvas, (px + 4, py), (px + 14, py), ink, 2)
        cv2.line(canvas, (px, py - 14), (px, py - 4), ink, 2)
        cv2.line(canvas, (px, py + 4), (px, py + 14), ink, 2)
        self._label(canvas, f"{spot:.1f}C", (px + 18, py - 10), ink=ink)

        # Hottest point marker.
        iy, ix = np.unravel_index(int(np.argmax(raw_view)), raw_view.shape)
        hot = float(raw_to_celsius(raw_view[iy, ix]))
        hx, hy = int(x0 + (ix + 0.5) * scale), int(y0 + (iy + 0.5) * scale)
        if 0 <= hx < self.width and 0 <= hy < self.height:
            cv2.circle(canvas, (hx, hy), 10, (0, 0, 255) if not night else ink, 2)
            self._label(canvas, f"{hot:.0f}C", (hx + 12, hy + 5), ink=ink)

        zoom = ZOOM_LEVELS[state.zoom]
        self._label(canvas, f"{PALETTE_NAMES[state.palette]}  {zoom:g}x", (8, 22), ink=ink)

    @staticmethod
    def _label(canvas, text, org, ink=(255, 255, 255), center=False) -> None:
        font, size, thick = cv2.FONT_HERSHEY_SIMPLEX, 0.6, 1
        if center:
            (tw, _), _ = cv2.getTextSize(text, font, size, thick)
            org = (org[0] - tw // 2, org[1])
        cv2.putText(canvas, text, org, font, size, (0, 0, 0), thick + 2, cv2.LINE_AA)
        cv2.putText(canvas, text, org, font, size, ink, thick, cv2.LINE_AA)
