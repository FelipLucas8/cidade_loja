"""Tratamento automático das fotos dos produtos.

Isto NÃO é inteligência artificial: é um ajuste automático (enquadra em 4:5, equilibra
contraste e cor, dá nitidez). A foto original fica guardada e a loja escolhe qual usar.
Quando houver uma chave de um serviço de imagem com IA, o ponto de entrada é `enhance_with_ai`.
"""
import io
from pathlib import Path

from PIL import Image, ImageEnhance, ImageFilter, ImageOps, UnidentifiedImageError

POST_SIZE = (1080, 1350)  # 4:5, o formato que o Instagram mostra inteiro no feed
MAX_BYTES = 12 * 1024 * 1024


class BadImage(ValueError):
    pass


def load(data: bytes) -> Image.Image:
    if not data:
        raise BadImage("Nenhum arquivo foi enviado.")
    if len(data) > MAX_BYTES:
        raise BadImage("A foto passa de 12 MB. Tire uma menor ou comprima.")
    try:
        img = Image.open(io.BytesIO(data))
        img.load()
    except (UnidentifiedImageError, OSError):
        raise BadImage("Esse arquivo não parece uma foto (use JPG ou PNG).")
    return ImageOps.exif_transpose(img).convert("RGB")


def _gentle_contrast(img: Image.Image) -> Image.Image:
    """Ajusta claro e escuro pela luminosidade, igual nos três canais, para NÃO mudar a cor da peça.
    O ajuste é limitado: o preto nunca passa de 30 e o branco nunca fica abaixo de 200."""
    hist = ImageOps.grayscale(img).histogram()
    total = sum(hist)
    cut = total * 0.005

    def edge(values):
        acc = 0
        for i in values:
            acc += hist[i]
            if acc > cut:
                return i
        return None

    low = min(edge(range(256)) or 0, 30)
    high = max(edge(range(255, -1, -1)) or 255, 200)
    if high - low < 20:
        return img
    scale = 255.0 / (high - low)
    lut = [max(0, min(255, round((i - low) * scale))) for i in range(256)]
    return img.point(lut * 3)


def polish(img: Image.Image) -> Image.Image:
    out = ImageOps.fit(img, POST_SIZE, method=Image.Resampling.LANCZOS, centering=(0.5, 0.5))
    out = _gentle_contrast(out)
    return out.filter(ImageFilter.UnsharpMask(radius=2, percent=60, threshold=3))


def enhance_with_ai(img: Image.Image) -> Image.Image:
    """Ponto de ligação para um serviço de imagem com IA. Ainda não configurado."""
    raise NotImplementedError("A melhoria com IA ainda não está ligada.")


def render_post(img: Image.Image, treated: bool) -> Image.Image:
    """A foto que a loja mostra: tratada (ajuste automático) ou só enquadrada em 4:5."""
    if treated:
        return polish(img)
    return ImageOps.fit(img, POST_SIZE, method=Image.Resampling.LANCZOS, centering=(0.5, 0.5))


def save_photos(data: bytes, media_dir: Path, key: str) -> tuple[str, str]:
    """Guarda a original (sem dados de localização) e a versão tratada. Devolve os dois nomes de arquivo."""
    img = load(data)
    media_dir.mkdir(parents=True, exist_ok=True)
    original = f"{key}-original.jpg"
    main = f"{key}-post.jpg"
    img.save(media_dir / original, "JPEG", quality=92)
    polish(img).save(media_dir / main, "JPEG", quality=90, optimize=True)
    return original, main
