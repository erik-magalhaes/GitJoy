#!/usr/bin/env python3
"""Mural de fotos para o post do LinkedIn (29/nov/2026, pedido do Erik): os dois no Beca's, a estante, mesas da
tarde de jogos (só fotos sem rosto de cliente de frente) e os jogos expostos. Fotos reais, sem arte por cima.
Brutos em linkedin/brutos/ (fora do git; Drive de brutos 20261120_* + foto da estante que ele mandou no chat).

    python3 mural.py      # out/mural_linkedin.jpg (1200x1500, 4:5)
"""
import os

from PIL import Image, ImageDraw, ImageOps

ROOT = os.path.dirname(os.path.abspath(__file__))
B = lambda n: os.path.join(ROOT, "brutos", n)
W, H, G = 1200, 1500, 18
FUNDO = (250, 246, 239)


def trata_estante(im):
    """A foto da estante veio estourada (parede e caixas claras): segura as altas luzes no L do Lab, baixa um pouco a
    exposição e devolve um pouco de cor."""
    import cv2
    import numpy as np
    lab = cv2.cvtColor(np.asarray(im), cv2.COLOR_RGB2LAB).astype(np.float32)
    L = lab[..., 0] / 255
    joelho = 0.55
    alto = L > joelho
    L[alto] = joelho + (1 - joelho) * np.tanh((L[alto] - joelho) / (1 - joelho) * 1.0) * 0.82
    L = L ** 1.12
    lab[..., 0] = np.clip(L * 255, 0, 255)
    lab[..., 1:] = 128 + (lab[..., 1:] - 128) * 1.12
    out = cv2.cvtColor(np.clip(lab, 0, 255).astype(np.uint8), cv2.COLOR_LAB2RGB)
    return Image.fromarray(out)


def foto(nome, w, h, centro=(0.5, 0.5), espelha=False):
    im = ImageOps.exif_transpose(Image.open(B(nome))).convert("RGB")
    if nome == "estante.jpg":
        im = trata_estante(im)
    if espelha:  # selfie sai espelhada (a placa do Beca's fica ao contrário)
        im = ImageOps.mirror(im)
    im = ImageOps.fit(im, (w, h), Image.LANCZOS, centering=centro)
    m = Image.new("L", (w, h), 0)
    ImageDraw.Draw(m).rounded_rectangle((0, 0, w - 1, h - 1), 22, fill=255)
    out = Image.new("RGBA", (w, h))
    out.paste(im, (0, 0), m)
    return out


def mural():
    img = Image.new("RGBA", (W, H), FUNDO + (255,))
    cw = (W - 3 * G) // 2
    h1 = 880
    img.alpha_composite(foto("selfie1.jpg", cw, h1, (0.5, 0.55), espelha=True), (G, G))
    img.alpha_composite(foto("estante.jpg", cw, h1, (0.5, 0.35)), (2 * G + cw, G))
    y2 = 2 * G + h1
    h2 = H - y2 - G
    bw = (W - 4 * G) // 3
    for k, (n, c) in enumerate([("151857.jpg", (0.5, 0.45)), ("151917.jpg", (0.5, 0.5)), ("112018.jpg", (0.55, 0.62))]):
        img.alpha_composite(foto(n, bw, h2, c), (G + k * (bw + G), y2))
    return img.convert("RGB")


if __name__ == "__main__":
    os.makedirs(os.path.join(ROOT, "out"), exist_ok=True)
    out = os.path.join(ROOT, "out", "mural_linkedin.jpg")
    mural().save(out, quality=93)
    print(out)
