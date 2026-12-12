"""QR code generation for book copies."""
import os
import uuid
import qrcode

from app.core.config import settings


def generate_qr_token() -> str:
    """Unique token embedded in the QR image."""
    return uuid.uuid4().hex


def generate_qr_image(qr_token: str, copy_code: str) -> str:
    """Save a QR PNG to the static/qr directory and return its path."""
    os.makedirs(settings.QR_DIR, exist_ok=True)
    filename = f"{copy_code}.png"
    filepath = os.path.join(settings.QR_DIR, filename)
    qr = qrcode.QRCode(version=2, box_size=8, border=2)
    qr.add_data(qr_token)
    qr.make(fit=True)
    img = qr.make_image(fill_color="black", back_color="white")
    img.save(filepath)
    return filepath
