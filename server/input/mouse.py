from pynput.mouse import Button, Controller

from server.capture.screen import ScreenCapture

_BUTTON_MAP = {
    "left": Button.left,
    "right": Button.right,
    "middle": Button.middle,
}


class MouseController:
    def __init__(self, screen: ScreenCapture):
        self._ctrl = Controller()
        self._screen = screen

    def _abs_coords(self, rx: float, ry: float) -> tuple[int, int]:
        info = self._screen.get_monitor_info()
        x = info["left"] + int(rx * info["width"])
        y = info["top"] + int(ry * info["height"])
        return x, y

    def move(self, rx: float, ry: float) -> None:
        x, y = self._abs_coords(rx, ry)
        self._ctrl.position = (x, y)

    def click(self, rx: float, ry: float, button: str = "left") -> None:
        x, y = self._abs_coords(rx, ry)
        self._ctrl.position = (x, y)
        btn = _BUTTON_MAP.get(button, Button.left)
        self._ctrl.click(btn)

    def double_click(self, rx: float, ry: float, button: str = "left") -> None:
        x, y = self._abs_coords(rx, ry)
        self._ctrl.position = (x, y)
        btn = _BUTTON_MAP.get(button, Button.left)
        self._ctrl.click(btn, 2)

    def mouse_down(self, rx: float, ry: float, button: str = "left") -> None:
        x, y = self._abs_coords(rx, ry)
        self._ctrl.position = (x, y)
        btn = _BUTTON_MAP.get(button, Button.left)
        self._ctrl.press(btn)

    def mouse_up(self, rx: float, ry: float, button: str = "left") -> None:
        x, y = self._abs_coords(rx, ry)
        self._ctrl.position = (x, y)
        btn = _BUTTON_MAP.get(button, Button.left)
        self._ctrl.release(btn)

    def scroll(self, rx: float, ry: float, dx: int = 0, dy: int = 0) -> None:
        x, y = self._abs_coords(rx, ry)
        self._ctrl.position = (x, y)
        self._ctrl.scroll(dx, dy)
