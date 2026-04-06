from PyQt6.QtWidgets import QWidget, QVBoxLayout, QLabel
from PyQt6.QtGui import QPixmap, QImage
from PyQt6.QtCore import Qt

import qrcode
from PIL import Image as PILImage
import io


class QRWidget(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        layout = QVBoxLayout(self)
        layout.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self._qr_label = QLabel()
        self._qr_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._qr_label.setMinimumSize(250, 250)
        layout.addWidget(self._qr_label)

        self._url_label = QLabel()
        self._url_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._url_label.setWordWrap(True)
        self._url_label.setTextInteractionFlags(
            Qt.TextInteractionFlag.TextSelectableByMouse
        )
        self._url_label.setStyleSheet("color: #8888a0; font-size: 11px; margin-top: 8px;")
        layout.addWidget(self._url_label)

    def set_url(self, url: str) -> None:
        self._url_label.setText(url)
        qr = qrcode.QRCode(
            version=1,
            error_correction=qrcode.constants.ERROR_CORRECT_M,
            box_size=8,
            border=2,
        )
        qr.add_data(url)
        qr.make(fit=True)

        img = qr.make_image(fill_color="white", back_color="#1a1a24")
        buf = io.BytesIO()
        img.save(buf, format="PNG")
        buf.seek(0)

        qimage = QImage()
        qimage.loadFromData(buf.getvalue())
        pixmap = QPixmap.fromImage(qimage)
        scaled = pixmap.scaled(
            240, 240,
            Qt.AspectRatioMode.KeepAspectRatio,
            Qt.TransformationMode.SmoothTransformation,
        )
        self._qr_label.setPixmap(scaled)

    def clear(self) -> None:
        self._qr_label.clear()
        self._url_label.clear()
