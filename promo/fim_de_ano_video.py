#!/usr/bin/env python3
"""Vídeo de STORIES da promoção de fim de ano (21/dez): mesmo fundo Natal × Ano Novo, as informações entrando
aos poucos e o espaço do adesivo de LINK livre desde o 1º quadro (y≈1610–1740). SEM música e sem efeito sonoro.

0–0,9 s título · 0,9–3,3 s caixas caem uma a uma · 3,5 s "quanto antes, mais dias" · 6,2–11 s painel
SEG 21 = 12 dias / TER 22 = 11 / QUA 23 = 10 · volta às caixas no fim (emenda em loop).

    /usr/bin/python3 promo/fim_de_ano_video.py   → promo/out/fim_de_ano/story_video.mp4
"""
import math
import os
import random
import subprocess

import imageio_ffmpeg
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

import fim_de_ano as F

E = F.E
W, H, FPS, DUR = 1080, 1920, 30, 12.0


def ease(x):
    x = min(1, max(0, x))
    return 1 - (1 - x) ** 3


def back(x):
    x = min(1, max(0, x))
    c = 1.7
    return 1 + (c + 1) * (x - 1) ** 3 + c * (x - 1) ** 2


def pop(img, im, cx, cy, t0, t, dur=0.45):
    """entra crescendo com um pulinho; antes de t0 não aparece."""
    k = (t - t0) / dur
    if k <= 0:
        return
    s = max(0.05, back(k))
    a = ease(k * 1.6)
    w, h = max(1, int(im.width * s)), max(1, int(im.height * s))
    r = im.resize((w, h), Image.BICUBIC)
    if a < 1:
        r.putalpha(r.getchannel("A").point(lambda v: int(v * a)))
    img.alpha_composite(r, (int(cx - w / 2), int(cy - h / 2)))


def com_alfa(im, a):
    if a >= 1:
        return im
    r = im.copy()
    r.putalpha(r.getchannel("A").point(lambda v: int(v * a)))
    return r


# ---------------------------------------------------------------- camadas prontas
base = F.fundo(W, H, 17)
F.topo(base, 150)
# brilho dourado atrás das caixas
gl = Image.new("RGBA", (W, H), (0, 0, 0, 0))
ImageDraw.Draw(gl).ellipse((90, 560, 990, 1320), fill=(255, 210, 90, 120))
base.alpha_composite(gl.filter(ImageFilter.GaussianBlur(90)))
# link: fixo desde o começo
F.centro(base, E.titulo("garanta seus jogos aqui:", 54, (255, 255, 255)), 1450)
d = ImageDraw.Draw(base)
d.polygon([(500, 1495), (580, 1495), (580, 1535), (620, 1535), (540, 1595), (460, 1535), (500, 1535)],
          fill=F.DOURADO, outline=E.MARROM, width=6)
# y≈1610–1740 livre para o adesivo de link
rodape = E.texto("Alugue na opção de 7 dias até quarta, 23/12,\ne fique com os jogos até 2 de janeiro!", 34,
                 (255, 255, 255), 800, larg_max=960)

tit1 = E.titulo("ALUGA NO NATAL,", 92, (255, 255, 255))
tit2 = E.titulo("DEVOLVE NO ANO NOVO!", 92, F.DOURADO, larg_max=1000)
pil = E.pilula("QUANTO ANTES ALUGAR, MAIS DIAS DE JOGO!", 36, F.DOURADO)

# caixas: posição final de cada uma (mesmo arranjo do story_jogos)
CAIXAS = []
rnd = random.Random(4)
for paths, y, h in [(F.JOGOS[:3], 560, 250), (F.JOGOS[3:] + F.MAIS[:2], 780, 265), (F.MAIS[2:], 1010, 280)]:
    cx = [E.jogo(p, h) for p in paths]
    larg = sum(c.width for c in cx)
    gap = min(10, (1000 - larg) // max(1, len(cx) - 1))
    x = (W - (larg + gap * (len(cx) - 1))) // 2
    for c in cx:
        r = c.rotate(rnd.uniform(-6, 6), expand=True, resample=Image.BICUBIC)
        CAIXAS.append((r, int(x - (r.width - c.width) / 2), int(y + rnd.uniform(-12, 12))))
        x += c.width + gap

# painel dos dias
painel = Image.new("RGBA", (W, 760), (0, 0, 0, 0))
y = 0
for im, esp in [(E.titulo("ALUGOU NA...", 64, (255, 255, 255)), 0), (F.dias3(-1), 30),
                (E.titulo("todo mundo devolve\nsó em 2 de janeiro!", 56, F.DOURADO, larg_max=980), 40)]:
    y += esp
    painel.alpha_composite(im, ((W - im.width) // 2, y))
    y += im.height
painel = painel.crop((0, 0, W, y + 10))

T_PAINEL, T_VOLTA = 6.2, 11.0


def quadro(t):
    img = base.copy()
    pop(img, tit1, W / 2, 290 + tit1.height / 2, 0.1, t)
    pop(img, tit2, W / 2, 290 + tit1.height - 16 + tit2.height / 2, 0.4, t)
    # caixas: aparecem caindo; somem para o painel e voltam no fim
    sai = ease((t - T_PAINEL) / 0.4) * (1 - ease((t - T_VOLTA) / 0.5))
    for k, (r, x, y) in enumerate(CAIXAS):
        k0 = 0.9 + k * 0.26
        e = ease((t - k0) / 0.45)
        if e <= 0:
            continue
        a = e * (1 - sai)
        if a <= 0.01:
            continue
        img.alpha_composite(com_alfa(r, a), (x, int(y - 160 * (1 - e) + 40 * sai)))
    # painel dos dias
    ap = ease((t - T_PAINEL - 0.25) / 0.45) * (1 - ease((t - T_VOLTA + 0.4) / 0.4))
    if ap > 0.01:
        img.alpha_composite(com_alfa(painel, ap), (0, int(600 + 40 * (1 - ap))))
    pop(img, pil, W / 2, 1355, 3.5, t)
    pop(img, rodape, W / 2, 1810, 4.2, t)
    return img


def main():
    out = os.path.join(F.OUT, "story_video.mp4")
    ff = imageio_ffmpeg.get_ffmpeg_exe()
    p = subprocess.Popen([ff, "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                          "-r", str(FPS), "-i", "-", "-f", "lavfi", "-i", "anullsrc=r=44100:cl=stereo",
                          "-shortest", "-c:v", "libx264", "-crf", "18", "-preset", "medium", "-pix_fmt", "yuv420p",
                          "-c:a", "aac", "-b:a", "64k", "-movflags", "+faststart", out], stdin=subprocess.PIPE)
    for n in range(int(DUR * FPS)):
        p.stdin.write(np.asarray(quadro(n / FPS).convert("RGB")).tobytes())
    p.stdin.close()
    p.wait()
    print("ok", out)


if __name__ == "__main__":
    import sys
    if "--frame" in sys.argv:
        ts = [float(v) for v in sys.argv[sys.argv.index("--frame") + 1:]]
        fs = [quadro(t).convert("RGB").resize((360, 640)) for t in ts]
        sh = Image.new("RGB", (370 * len(fs) + 10, 660), (240, 236, 228))
        for k, f in enumerate(fs):
            sh.paste(f, (10 + 370 * k, 10))
        sh.save(os.path.join(F.OUT, "frames.jpg"))
    else:
        main()
