"""Efeitos engraçados do vídeo dos cooperativos de Natal: touca de Papai Noel que segue a cabeça (rosto pelo Haar do
OpenCV), tela vermelha tremendo, brilhos, balões de blá-blá, corações, aviãozinho."""
import math
import os
import subprocess
from functools import lru_cache

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFilter


@lru_cache(None)
def touca(larg):
    """a touca com a faixa branca de 'larg' px (arredondado de 4 em 4 para o cache)."""
    base = _touca_base()
    larg = max(40, int(round(larg / 4) * 4))
    esc = larg / 560
    return base.resize((round(base.width * esc), round(base.height * esc)), Image.LANCZOS)


@lru_cache(None)
def _touca_base():
    """touca de Papai Noel (ponta caída pra direita), faixa branca com ~560 px de largura."""
    S = 4
    w, h = 700 * S, 620 * S
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    # cone vermelho: curva da base esquerda até a ponta caída à direita
    pts = []
    for k in range(41):
        u = k / 40
        x = (110 + 230 * u + 280 * u ** 3) * S
        y = (470 - 420 * math.sin(u * math.pi * 0.62) + 130 * u ** 2.2) * S
        pts.append((x, y))
    ponta = pts[-1]
    for k in range(41):
        u = 1 - k / 40
        x = (590 - 40 * u ** 0.6 - 0 * u) * S if u > 0.95 else (600 - 120 * (u ** 1.4)) * S
        y = (470 - 260 * math.sin(u * math.pi * 0.5) * (1 - u) * 2 + 0) * S
        pts.append((x, y))
    # simplifica: lado direito reto da ponta até a base direita
    pts = pts[:41] + [((585) * S, (330) * S), (600 * S, 470 * S)]
    d.polygon(pts, fill=(196, 28, 36, 255))
    # sombra do lado direito (volume)
    sh = Image.new("L", (w, h), 0)
    ImageDraw.Draw(sh).polygon([(p[0] + 60 * S, p[1] + 25 * S) for p in pts[:41]] + [(700 * S, 470 * S), (700 * S, 0)], fill=0)
    som = Image.new("L", (w, h), 0)
    ImageDraw.Draw(som).polygon(pts, fill=255)
    lado = Image.new("L", (w, h), 0)
    ImageDraw.Draw(lado).ellipse((380 * S, 120 * S, 760 * S, 620 * S), fill=110)
    lado = lado.filter(ImageFilter.GaussianBlur(40 * S))
    escuro = Image.new("RGBA", (w, h), (90, 0, 10, 255))
    im.paste(escuro, (0, 0), Image.fromarray(np.minimum(np.asarray(lado), np.asarray(som))))
    luz = Image.new("L", (w, h), 0)
    ImageDraw.Draw(luz).ellipse((150 * S, 160 * S, 330 * S, 460 * S), fill=70)
    luz = luz.filter(ImageFilter.GaussianBlur(35 * S))
    im.paste(Image.new("RGBA", (w, h), (255, 120, 120, 255)), (0, 0), Image.fromarray(np.minimum(np.asarray(luz), np.asarray(som))))
    # faixa de pelúcia: várias bolinhas brancas
    rng = np.random.default_rng(3)
    def pelo(cx, cy, rx, ry, n):
        for _ in range(n):
            a = rng.uniform(0, 2 * math.pi)
            r = rng.uniform(0, 1) ** 0.5
            x, y = cx + rx * r * math.cos(a), cy + ry * r * math.sin(a)
            rr = rng.uniform(26, 44) * S
            g = int(rng.uniform(228, 255))
            d.ellipse((x - rr, y - rr, x + rr, y + rr), fill=(g, g, g + 0 if g < 255 else 255, 255))
    for k in range(9):
        cx = (90 + k * 65) * S
        pelo(cx, 505 * S, 55 * S, 45 * S, 14)
    pelo(ponta[0], ponta[1], 55 * S, 55 * S, 40)
    # contorno marrom de adesivo
    a = im.split()[3].point(lambda v: 255 if v > 40 else 0)
    borda = a.filter(ImageFilter.MaxFilter(2 * 6 * S + 1))
    fundo = Image.new("RGBA", (w, h), (63, 36, 18, 0))
    fundo.putalpha(borda)
    fundo.alpha_composite(im)
    im = fundo.resize((w // S, h // S), Image.LANCZOS)
    return im.crop(im.getbbox())


_casc = None


def _detector():
    """YuNet do opencv_zoo (comum/modelos/yunet.onnx); o OpenCV 5 desta máquina não tem mais o Haar."""
    global _casc
    if _casc is None:
        m = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "comum", "modelos", "yunet.onnx")
        _casc = cv2.FaceDetectorYN.create(m, "", (540, 960), 0.7)
    return _casc


def rostos(ent, a, b, ffmpeg, passo=0.2):
    """[(t, cx, topo, larg)] do maior rosto, em coordenadas 1080x1920, de a até b no bruto."""
    n = int((b - a) / passo) + 1
    p = subprocess.run([ffmpeg, "-loglevel", "error", "-ss", f"{a:.3f}", "-i", ent, "-t", f"{b - a + 0.1:.3f}",
                        "-vf", f"fps={1 / passo},scale=540:960", "-f", "rawvideo", "-pix_fmt", "bgr24", "-"],
                       capture_output=True, check=True)
    buf = p.stdout
    out = []
    q = 540 * 960 * 3
    for k in range(len(buf) // q):
        g = np.frombuffer(buf[k * q:(k + 1) * q], np.uint8).reshape(960, 540, 3)
        _, fs = _detector().detect(g)
        if fs is not None and len(fs):
            x, y, w, h = max(fs, key=lambda f: f[2] * f[3])[:4]
            out.append((a + k * passo, (x + w / 2) * 2, y * 2, w * 2))
    return out
