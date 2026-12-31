#!/usr/bin/env python3
"""Vídeo de STORIES de Feliz Ano Novo (31/12/2026). 10 s, SEM som.
Fundo = a imagem de listras com estrelas douradas que ELE mandou (feed-sua-vez/assets/reveillon/fundo_estrelas.jpg).
O ano em PEÇAS DE MADEIRA de tabuleiro: 2 0 2 6 caem, o 6 sai pulando, o 7 cai no lugar, confete, mensagem.

    /usr/bin/python3 promo/feliz_2027.py   → promo/out/fim_de_ano/story_feliz_2027.{mp4,png}
    /usr/bin/python3 promo/feliz_2027.py --frame 1 3 9.9
"""
import math
import os
import subprocess
import sys

import imageio_ffmpeg
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

import fim_de_ano as F
import fim_de_ano_video as V

E = F.E
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W, H, FPS, DUR = 1080, 1920, 30, 10.0
CREME = (250, 244, 228)
CORES = [E.LARANJA, E.PETROLEO, E.AMARELO, (250, 250, 250), (232, 90, 140), (90, 190, 120)]
CAVEAT = os.path.join(ROOT, "tikal-reels", "assets", "fonts", "Caveat.ttf")

BASE = Image.open(os.path.join(ROOT, "feed-sua-vez", "assets", "reveillon", "fundo_estrelas.jpg")) \
    .convert("RGBA").resize((W, H), Image.LANCZOS)
_lg = E.logo(190)
BASE.alpha_composite(_lg, ((W - _lg.width) // 2, 140))


def peca(ch, s=210, semente=0):
    """Peça quadrada de madeira com o número, contorno marrom e sombra sólida."""
    rng = np.random.default_rng(semente)
    m = 16
    im = Image.new("RGBA", (s + m * 2, s + m * 2), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((12, 14, s + 12, s + 14), 34, fill=E.MARROM)               # sombra
    # madeira: degradê + veios
    yy, xx = np.mgrid[0:s, 0:s]
    veio = np.sin(yy / 9.0 + 2.2 * np.sin(xx / 47.0 + semente)) * 7 + rng.normal(0, 3, (s, s))
    luz = 1 + 0.10 * (1 - (xx + yy) / (2 * s))
    wood = np.stack([238 + veio, 200 + veio * 0.9, 140 + veio * 0.7], -1) * luz[..., None]
    wim = Image.fromarray(wood.clip(0, 255).astype("uint8")).convert("RGBA")
    mk = Image.new("L", (s, s), 0)
    ImageDraw.Draw(mk).rounded_rectangle((0, 0, s - 1, s - 1), 34, fill=255)
    im.paste(wim, (0, 0), mk)
    d.rounded_rectangle((0, 0, s - 1, s - 1), 34, outline=E.MARROM, width=8)
    d.rounded_rectangle((14, 14, s - 15, s - 15), 24, outline=(255, 236, 200, 120), width=3)  # chanfro
    f = E.lilita(int(s * 0.74))
    d.text((s / 2 + 4, s / 2 + 10), ch, font=f, fill=(120, 80, 40, 120), anchor="mm")   # baixo-relevo
    d.text((s / 2, s / 2 + 6), ch, font=f, fill=E.MARROM, anchor="mm")
    return im


DIG = [peca(c, semente=k) for k, c in enumerate("2026")]
SETE = peca("7", semente=7)
PASSO, Y_PECA = 228, 700
XS = [W / 2 + (k - 1.5) * PASSO for k in range(4)]
ROT = [-4, 3, -2, 4]

tit1 = E.titulo("FELIZ", 120, (255, 255, 255), larg_max=1000)
tit2 = E.titulo("ANO NOVO!", 140, E.AMARELO, larg_max=1000)


def cartao():
    w, h = 900, 430
    im = Image.new("RGBA", (w + 20, h + 20), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((14, 16, w + 14, h + 16), 36, fill=E.MARROM)
    d.rounded_rectangle((0, 0, w, h), 36, fill=CREME, outline=E.MARROM, width=7)
    d.text((w / 2, 78), "Obrigado por cada partida,", font=E.fig(46, 800), fill=E.MARROM, anchor="mm")
    d.text((w / 2, 138), "cada mesa cheia e cada revanche!", font=E.fig(46, 800), fill=E.MARROM, anchor="mm")
    d.line((w / 2 - 120, 190, w / 2 + 120, 190), fill=E.LARANJA, width=5)
    d.text((w / 2, 252), "Que 2027 venha", font=E.lilita(64), fill=E.PETROLEO, anchor="mm")
    d.text((w / 2, 326), "com a mesa cheia!", font=E.lilita(64), fill=E.PETROLEO, anchor="mm")
    d.text((w / 2, 392), "com carinho, Erik e Jéssica", font=ImageFont.truetype(CAVEAT, 46), fill=E.LARANJA,
           anchor="mm")
    return im.rotate(-1.5, expand=True, resample=Image.BICUBIC)


CARTAO = cartao()

# confete: estouro no 7 (t = T7) e depois chuva contínua que fecha em loop leve
T7 = 2.85
rng = np.random.default_rng(27)
ESTOURO = [dict(a=rng.uniform(-math.pi, 0), v=rng.uniform(500, 1300), c=CORES[k % 6], r=rng.uniform(0, 6.3),
                vr=rng.uniform(-9, 9), s=rng.uniform(14, 26)) for k in range(90)]
CHUVA = [dict(x=rng.uniform(0, W), t0=rng.uniform(T7, DUR), v=rng.uniform(180, 320), c=CORES[k % 6],
              r=rng.uniform(0, 6.3), vr=rng.uniform(-5, 5), s=rng.uniform(12, 22), bal=rng.uniform(0, 6.3))
         for k in range(110)]


def papelzinho(d, x, y, s, rot, cor):
    c, sn = math.cos(rot), math.sin(rot)
    pts = [(-s / 2, -s / 4), (s / 2, -s / 4), (s / 2, s / 4), (-s / 2, s / 4)]
    d.polygon([(x + px * c - py * sn, y + px * sn + py * c) for px, py in pts], fill=cor)


def cola(img, im, cx, cy, rot=0, esc=1.0):
    if esc != 1:
        im = im.resize((max(1, int(im.width * esc)), max(1, int(im.height * esc))), Image.BICUBIC)
    if rot:
        im = im.rotate(rot, expand=True, resample=Image.BICUBIC)
    img.alpha_composite(im, (int(cx - im.width / 2), int(cy - im.height / 2)))


def cai(img, im, x, rot, t0, t):
    """peça cai do alto e quica na posição."""
    k = (t - t0) / 0.55
    if k <= 0:
        return
    if k < 1:
        y = -200 + (Y_PECA + 200) * (k * k)
    else:
        q = (t - t0 - 0.55)
        y = Y_PECA - 60 * abs(math.sin(q * 9)) * math.exp(-q * 7)
    cola(img, im, x, y, rot)


def quadro(t):
    img = BASE.copy()
    d = ImageDraw.Draw(img)
    # 2 0 2 — caem um a um
    for k in range(3):
        cai(img, DIG[k], XS[k], ROT[k], 0.15 + k * 0.25, t)
    # o 6: cai, treme, pula pra fora girando
    if t < 1.75:
        cai(img, DIG[3], XS[3], ROT[3], 0.9, t)
    elif t < 2.2:
        tr = 7 * math.sin(t * 70)
        cola(img, DIG[3], XS[3] + tr, Y_PECA, ROT[3] + tr)
    else:
        q = t - 2.2
        if q < 1.2:
            cola(img, DIG[3], XS[3] + 900 * q, Y_PECA - 900 * q + 1300 * q * q, ROT[3] - 400 * q)
    # o 7 cai no lugar (com brilho)
    if t > T7 - 0.55:
        if t > T7:
            g = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            a = int(150 * math.exp(-(t - T7) * 2.5) + 40)
            ImageDraw.Draw(g).ellipse((XS[3] - 190, Y_PECA - 190, XS[3] + 190, Y_PECA + 190),
                                      fill=(255, 215, 90, a))
            img.alpha_composite(g.filter(ImageFilter.GaussianBlur(50)))
        cai(img, SETE, XS[3], 2, T7 - 0.55, t)
    # títulos
    V.pop(img, tit1, W / 2, 965, 3.3, t)
    s = 1 + 0.03 * math.sin((t - 4) * 5) if t > 4 else 1
    t2 = tit2.resize((int(tit2.width * s), int(tit2.height * s)), Image.BICUBIC) if s != 1 else tit2
    V.pop(img, t2, W / 2, 965 + tit1.height / 2 + tit2.height / 2 - 14, 3.55, t)
    V.pop(img, CARTAO, W / 2, 1500, 4.5, t, dur=0.55)
    # confete
    d = ImageDraw.Draw(img)
    if t > T7:
        q = t - T7
        for p in ESTOURO:
            x = XS[3] + math.cos(p["a"]) * p["v"] * q * math.exp(-q * 0.8)
            y = Y_PECA + math.sin(p["a"]) * p["v"] * q * math.exp(-q * 0.8) + 520 * q * q
            if -50 < y < H + 50:
                papelzinho(d, x, y, p["s"], p["r"] + p["vr"] * q, p["c"])
        for p in CHUVA:
            q = t - p["t0"]
            if q > 0:
                y = -30 + p["v"] * q
                x = p["x"] + 30 * math.sin(q * 2 + p["bal"])
                if y < H + 30:
                    papelzinho(d, x, y, p["s"], p["r"] + p["vr"] * q, p["c"])
    return img


def main():
    out = os.path.join(F.OUT, "story_feliz_2027.mp4")
    ff = imageio_ffmpeg.get_ffmpeg_exe()
    p = subprocess.Popen([ff, "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                          "-r", str(FPS), "-i", "-", "-f", "lavfi", "-i", "anullsrc=r=44100:cl=stereo",
                          "-shortest", "-c:v", "libx264", "-crf", "18", "-preset", "medium", "-pix_fmt", "yuv420p",
                          "-c:a", "aac", "-b:a", "64k", "-movflags", "+faststart", out], stdin=subprocess.PIPE)
    for n in range(int(DUR * FPS)):
        p.stdin.write(np.asarray(quadro(n / FPS).convert("RGB")).tobytes())
    p.stdin.close()
    p.wait()
    quadro(DUR - 0.1).convert("RGB").save(out.replace(".mp4", ".png"))
    print("ok", out)


if __name__ == "__main__":
    if "--frame" in sys.argv:
        ts = [float(v) for v in sys.argv[sys.argv.index("--frame") + 1:]]
        fs = [quadro(t).convert("RGB").resize((360, 640)) for t in ts]
        sh = Image.new("RGB", (370 * len(fs) + 10, 660), (240, 236, 228))
        for k, f in enumerate(fs):
            sh.paste(f, (10 + 370 * k, 10))
        sh.save(os.path.join(F.OUT, "frames.jpg"))
    else:
        main()
