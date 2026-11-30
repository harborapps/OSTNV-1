import numpy as np
import pytest

from ostnv.camera import SENSOR_H, SENSOR_W, DemoCamera, raw_to_celsius, split_frame
from ostnv.render import PALETTE_NAMES, ZOOM_LEVELS, Renderer, ViewState


def make_raw_frame(celsius: np.ndarray) -> np.ndarray:
    """Build a raw (384, 256, 2) TC001 frame with the given thermal plane."""
    raw16 = ((celsius + 273.15) * 64).astype("<u2")
    frame = np.zeros((SENSOR_H * 2, SENSOR_W, 2), np.uint8)
    frame[SENSOR_H:] = raw16.view(np.uint8).reshape(SENSOR_H, SENSOR_W, 2)
    return frame


def test_split_and_convert_roundtrip():
    temps = np.full((SENSOR_H, SENSOR_W), 20.0, np.float32)
    temps[96, 128] = 36.6
    raw = split_frame(make_raw_frame(temps))
    c = raw_to_celsius(raw)
    assert raw.shape == (SENSOR_H, SENSOR_W)
    assert c[96, 128] == pytest.approx(36.6, abs=0.02)
    assert c[0, 0] == pytest.approx(20.0, abs=0.02)


def test_split_rejects_wrong_shape():
    with pytest.raises(ValueError):
        split_frame(np.zeros((192, 256, 2), np.uint8))


@pytest.mark.parametrize("fill", [False, True])
@pytest.mark.parametrize("zoom", range(len(ZOOM_LEVELS)))
def test_render_shapes_all_modes(fill, zoom):
    cam = DemoCamera(fps=1000)
    r = Renderer(800, 480, fill=fill)
    for p in range(len(PALETTE_NAMES)):
        state = ViewState(palette=p, zoom=zoom)
        out = r.render(cam.read(), state)
        assert out.shape == (480, 800, 3)
        assert out.dtype == np.uint8


def test_hot_object_is_brighter_in_white_hot():
    temps = np.full((SENSOR_H, SENSOR_W), 10.0, np.float32)
    temps[80:110, 120:140] = 35.0
    raw = split_frame(make_raw_frame(temps))
    r = Renderer(256, 192)
    out = r.render(raw, ViewState(palette=0, overlay=False, detail=False))
    assert out[95, 130].mean() > 200
    assert out[10, 10].mean() < 40


def test_dim_mode_darkens():
    cam = DemoCamera(fps=1000)
    raw = cam.read()
    r = Renderer()
    bright = r.render(raw, ViewState(overlay=False)).mean()
    s = ViewState(overlay=False)
    s.toggle_dim()
    s.message_frames = 0
    dim = r.render(raw, s).mean()
    assert dim < bright * 0.4


@pytest.mark.parametrize("bpp", [16, 32])
def test_framebuffer_writes(tmp_path, monkeypatch, bpp):
    import ostnv.display as d

    w, h = 64, 48
    fb_file = tmp_path / "fb0"
    fb_file.write_bytes(b"\0" * (w * h * bpp // 8))
    values = {"virtual_size": f"{w},{h}", "bits_per_pixel": str(bpp),
              "stride": str(w * bpp // 8)}
    monkeypatch.setattr(d, "_read_sys", lambda p: values[p.rsplit("/", 1)[1]])
    disp = d.FramebufferDisplay(str(fb_file))
    img = np.zeros((h, w, 3), np.uint8)
    img[:, :, 2] = 255  # pure red
    disp.show(img)
    disp.fb.flush()
    data = fb_file.read_bytes()
    if bpp == 32:
        assert data[:4] == bytes([0, 0, 255, 255])
    else:
        assert int.from_bytes(data[:2], "little") == 0xF800
