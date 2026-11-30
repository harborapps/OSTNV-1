"""Frame sources: the Topdon TC001 over USB (UVC) and a synthetic demo source.

The TC001 shows up as a UVC webcam that delivers 256x384 YUYV frames at 25 fps.
With OpenCV's RGB conversion turned off, each frame arrives as a (384, 256, 2)
uint8 array:

  * rows   0-191: the camera's own 8-bit preview image (ignored here)
  * rows 192-383: raw thermal data, one little-endian uint16 per pixel,
                  in units of 1/64 kelvin

So   celsius = raw / 64 - 273.15

(Format as documented by the PyThermalCamera project by Les Wright.)
"""

from __future__ import annotations

import glob
import time

import numpy as np

SENSOR_W = 256
SENSOR_H = 192


def raw_to_celsius(raw: np.ndarray) -> np.ndarray:
    """Convert raw TC001 thermal counts (1/64 K) to degrees Celsius."""
    return raw.astype(np.float32) / 64.0 - 273.15


def split_frame(frame: np.ndarray) -> np.ndarray:
    """Return the (192, 256) uint16 thermal plane from a raw (384, 256, 2) frame."""
    if frame.shape != (SENSOR_H * 2, SENSOR_W, 2):
        raise ValueError(f"unexpected TC001 frame shape {frame.shape}")
    thermal = np.ascontiguousarray(frame[SENSOR_H:])
    return thermal.view("<u2").reshape(SENSOR_H, SENSOR_W)


def find_tc001() -> str | None:
    """Best-effort search for the TC001 video node by its USB name."""
    for name_file in sorted(glob.glob("/sys/class/video4linux/video*/name")):
        try:
            with open(name_file) as f:
                name = f.read().strip().lower()
        except OSError:
            continue
        # The TC001 reports itself as a generic "USB Camera"; InfiRay-based
        # units may also say "infiray" / "p2". Index 0 of the node is the
        # capture node, so prefer even-numbered devices.
        if any(key in name for key in ("usb camera", "infiray", "topdon", "p2")):
            dev = "/dev/" + name_file.split("/")[-2]
            if int(dev.replace("/dev/video", "")) % 2 == 0:
                return dev
    return None


class TC001Camera:
    """Reads raw thermal frames from a TC001 via OpenCV/V4L2."""

    def __init__(self, device: str | None = None):
        import cv2  # imported lazily so tests run without a camera stack

        self._cv2 = cv2
        self.device = device or find_tc001() or "/dev/video0"
        self.cap = cv2.VideoCapture(self.device, cv2.CAP_V4L2)
        if not self.cap.isOpened():
            raise RuntimeError(f"could not open thermal camera at {self.device}")
        # Raw bytes, not RGB: this is what exposes the 16-bit thermal plane.
        self.cap.set(cv2.CAP_PROP_CONVERT_RGB, 0.0)

    def read(self) -> np.ndarray:
        """Return the latest thermal frame as (192, 256) uint16 raw counts."""
        ok, frame = self.cap.read()
        if not ok or frame is None:
            raise RuntimeError("thermal camera read failed (unplugged?)")
        frame = np.asarray(frame)
        if frame.ndim == 2:  # some OpenCV builds hand back (1, N) bytes
            frame = frame.reshape(SENSOR_H * 2, SENSOR_W, 2)
        return split_frame(frame)

    def close(self) -> None:
        self.cap.release()


class DemoCamera:
    """Synthetic scene for testing without hardware: a cool background,
    a warm 'person' walking across, and a hot spot. Returns raw counts."""

    def __init__(self, fps: float = 25.0):
        self.fps = fps
        self.t0 = time.monotonic()
        self._last = 0.0
        yy, xx = np.mgrid[0:SENSOR_H, 0:SENSOR_W]
        self.yy = yy.astype(np.float32)
        self.xx = xx.astype(np.float32)
        rng = np.random.default_rng(1)
        self.texture = rng.normal(0, 0.15, (SENSOR_H, SENSOR_W)).astype(np.float32)

    def read(self) -> np.ndarray:
        # Pace like a real 25 Hz sensor.
        wait = self._last + 1.0 / self.fps - time.monotonic()
        if wait > 0:
            time.sleep(wait)
        self._last = time.monotonic()
        t = self._last - self.t0

        temp = 8.0 + 3.0 * (self.yy / SENSOR_H) + self.texture  # cool night ground
        px = (t * 30.0) % (SENSOR_W + 60) - 30
        body = ((self.xx - px) / 14) ** 2 + ((self.yy - 110) / 45) ** 2 < 1
        head = ((self.xx - px) / 9) ** 2 + ((self.yy - 55) / 11) ** 2 < 1
        temp[body] = 29.0
        temp[head] = 33.5
        hot = ((self.xx - 200) ** 2 + (self.yy - 150) ** 2) < 36
        temp[hot] = 70.0  # e.g. a car exhaust
        temp += np.random.normal(0, 0.05, temp.shape).astype(np.float32)
        return ((temp + 273.15) * 64.0).astype(np.uint16)

    def close(self) -> None:
        pass
