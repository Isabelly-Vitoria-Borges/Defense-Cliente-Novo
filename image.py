import base64
import io
from PIL import Image


MAX_SIZE = (500, 500)
MAX_BYTES = 100 * 1024  # 100 KB


def image_to_base64(path: str) -> str:
    """Lê arquivo do disco, processa e retorna base64."""
    with open(path, "rb") as f:
        data = f.read()
    return _process(data)


def image_bytes_to_base64(data: bytes) -> str:
    """Recebe bytes brutos (upload via HTTP), processa e retorna base64."""
    return _process(data)


def _process(data: bytes) -> str:
    img = Image.open(io.BytesIO(data)).convert("RGB")

    # 1. Redimensiona para exatamente 500×500 (crop centralizado)
    img = _crop_center(img, MAX_SIZE)

    # 2. Comprime até caber em 100 KB
    compressed = _compress(img)

    return base64.b64encode(compressed).decode("utf-8")


def _crop_center(img: Image.Image, size: tuple[int, int]) -> Image.Image:
    """Redimensiona mantendo proporção e recorta o centro."""
    img.thumbnail((size[0] * 2, size[1] * 2), Image.LANCZOS)
    ratio = max(size[0] / img.width, size[1] / img.height)
    new_w = int(img.width * ratio)
    new_h = int(img.height * ratio)
    img = img.resize((new_w, new_h), Image.LANCZOS)

    left = (new_w - size[0]) // 2
    top  = (new_h - size[1]) // 2
    return img.crop((left, top, left + size[0], top + size[1]))


def _compress(img: Image.Image) -> bytes:
    """Reduz qualidade JPEG progressivamente até ficar abaixo de 100 KB."""
    quality = 92
    while quality >= 10:
        buf = io.BytesIO()
        img.save(buf, format="JPEG", quality=quality, optimize=True)
        result = buf.getvalue()
        if len(result) <= MAX_BYTES:
            return result
        quality -= 5

    # Último recurso: reduz resolução para metade e tenta de novo
    small = img.resize((250, 250), Image.LANCZOS)
    buf = io.BytesIO()
    small.save(buf, format="JPEG", quality=60, optimize=True)
    return buf.getvalue()
