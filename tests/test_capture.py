import hashlib
from collections import namedtuple
from unittest.mock import patch, MagicMock
import io

from PIL import Image

from server.capture.screen import ScreenCapture

_Size = namedtuple("Size", ["width", "height"])


def _make_fake_grab(width=100, height=100, color=(255, 0, 0)):
    """Create a fake mss grab result."""
    rgb = bytes(color) * (width * height)
    grab = MagicMock()
    grab.rgb = rgb
    grab.size = _Size(width, height)
    return grab


class TestScreenCapture:
    @patch("server.capture.screen.mss.mss")
    def test_capture_returns_valid_jpeg(self, mock_mss):
        grab = _make_fake_grab()
        ctx = MagicMock()
        ctx.monitors = [None, {"width": 100, "height": 100}]
        ctx.grab.return_value = grab
        mock_mss.return_value.__enter__ = MagicMock(return_value=ctx)
        mock_mss.return_value.__exit__ = MagicMock(return_value=False)

        sc = ScreenCapture(quality=50)
        result = sc.capture_frame()

        assert result is not None
        w, h, data = result
        assert w == 100
        assert h == 100
        img = Image.open(io.BytesIO(data))
        assert img.format == "JPEG"
        assert img.size == (100, 100)

    @patch("server.capture.screen.mss.mss")
    def test_change_detection_same_frame(self, mock_mss):
        grab = _make_fake_grab()
        ctx = MagicMock()
        ctx.monitors = [None, {"width": 100, "height": 100}]
        ctx.grab.return_value = grab
        mock_mss.return_value.__enter__ = MagicMock(return_value=ctx)
        mock_mss.return_value.__exit__ = MagicMock(return_value=False)

        sc = ScreenCapture()
        first = sc.capture_frame()
        assert first is not None

        second = sc.capture_frame()
        assert second is None, "Identical frame should return None"

    @patch("server.capture.screen.mss.mss")
    def test_change_detection_different_frame(self, mock_mss):
        grab1 = _make_fake_grab(color=(255, 0, 0))
        grab2 = _make_fake_grab(color=(0, 255, 0))

        ctx = MagicMock()
        ctx.monitors = [None, {"width": 100, "height": 100}]
        ctx.grab.side_effect = [grab1, grab2]
        mock_mss.return_value.__enter__ = MagicMock(return_value=ctx)
        mock_mss.return_value.__exit__ = MagicMock(return_value=False)

        sc = ScreenCapture()
        first = sc.capture_frame()
        assert first is not None

        second = sc.capture_frame()
        assert second is not None, "Changed frame should be returned"

    def test_quality_clamping(self):
        sc = ScreenCapture(quality=150)
        assert sc.quality == 100
        sc.quality = -10
        assert sc.quality == 1

    def test_fps_clamping(self):
        sc = ScreenCapture(max_fps=60)
        assert sc.max_fps == 30
        sc.max_fps = 0
        assert sc.max_fps == 1
