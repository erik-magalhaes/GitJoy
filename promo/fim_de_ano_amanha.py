#!/usr/bin/env python3
"""Vídeo de STORIES da promoção de fim de ano para TERÇA 22/12: "SÓ ATÉ AMANHÃ!" (a promo acaba quarta, 23/12).
Mesmo fundo e mesmo espaço do link do `fim_de_ano_video.py` (y≈1610–1740 livre desde o 1º quadro). SEM som.

0–1,3 s "SÓ ATÉ AMANHÃ!" tremendo · 1,6 s calendário SEG riscado / TER aceso / QUA · 2,8 s carimbo "ÚLTIMO DIA!"
no QUA · 3,6 s "alugando hoje: 11 dias de jogo" · 6,0 s caixas caem · 10 s.

    /usr/bin/python3 promo/fim_de_ano_amanha.py   → promo/out/fim_de_ano/story_amanha.mp4
"""
import math
import os
import subprocess
import sys

import imageio_ffmpeg
import numpy as np
from PIL import Image, ImageDraw

import fim_de_ano as F
import fim_de_ano_video as V

E = F.E
W, H, FPS, DUR = 1080, 1920, 30, 10.0
HOJE = "--hoje" in sys.argv   # quarta 23/12: "ÚLTIMO DIA! / É HOJE!"

tit1 = E.titulo("É HOJE:" if HOJE else "SÓ ATÉ", 110, (255, 255, 255))
tit2 = E.titulo("ÚLTIMO DIA!" if HOJE else "AMANHÃ!", 150 if HOJE else 190, F.DOURADO, larg_max=1000)
pil_dia = E.pilula("QUARTA, 23/12 · A PROMO ACABA HOJE" if HOJE else "QUARTA, 23/12 · ÚLTIMO DIA DA PROMO", 36,
                   (255, 255, 255))
cal = F.dias3(2 if HOJE else 1)
CX0 = (W - cal.width) // 2
CY0 = 790
hoje = E.titulo("alugando HOJE:\n10 DIAS DE JOGO!" if HOJE else "alugando HOJE:\n11 DIAS DE JOGO!", 66, F.DOURADO, larg_max=980)
aluga = E.titulo("ALUGA NO NATAL,\nDEVOLVE NO ANO NOVO!", 56, (255, 255, 255), larg_max=1000)
rodape = E.texto(("Alugue na opção de 7 dias ATÉ HOJE, 23/12," if HOJE else "Alugue na opção de 7 dias até amanhã, 23/12,")
                 + "\ne fique com os jogos até 2 de janeiro!", 34,
                 (255, 255, 255), 800, larg_max=960)


def carimbo():
    im = Image.new("RGBA", (330, 130), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((6, 6, 324, 124), 18, fill=(255, 255, 255, 235), outline=F.VERMELHO, width=10)
    d.text((165, 66), "É HOJE!" if HOJE else "ÚLTIMO DIA!", font=E.lilita(54), fill=F.VERMELHO, anchor="mm")
    return im.rotate(-14, expand=True, resample=Image.BICUBIC)


CAR = carimbo()
if HOJE:   # menor e no canto de cima do QUA, pra não cobrir o 23 nem os 10 dias
    CAR = CAR.resize((int(CAR.width * 0.72), int(CAR.height * 0.72)), Image.BICUBIC)
CAR_XY = (CX0 + 580 + 205, CY0 - 28) if HOJE else (CX0 + 580 + 125, CY0 + 200)
# caixas em 2 fileiras no lugar do calendário
CAIXAS = []
for paths, y, h in [(F.MONTE[:5], 745, 215), (F.MONTE[5:10], 965, 225)]:
    cx = [E.jogo(p, h) for p in paths]
    larg = sum(c.width for c in cx)
    gap = min(10, (1000 - larg) // max(1, len(cx) - 1))
    x = (W - (larg + gap * (len(cx) - 1))) // 2
    for k, c in enumerate(cx):
        r = c.rotate([-5, 4, -3, 5, -4][k], expand=True, resample=Image.BICUBIC)
        CAIXAS.append((r, int(x - (r.width - c.width) / 2), y))
        x += c.width + gap

T_TROCA = 5.6


def quadro(t):
    img = V.base.copy()
    # título tremendo de leve (urgência) e pulsando
    tr = 6 * math.sin(t * 38) if t > 1.0 else 0
    V.pop(img, tit1, W / 2, 370, 0.05, t)
    s = 1 + 0.04 * math.sin(t * 6.5) if t > 1.0 else 1
    t2 = tit2.resize((int(tit2.width * s), int(tit2.height * s)), Image.BICUBIC) if s != 1 else tit2
    V.pop(img, t2, W / 2 + tr, 370 + tit1.height / 2 + t2.height / 2 - 20, 0.35, t)
    V.pop(img, pil_dia, W / 2, 680, 1.0, t)
    # calendário + carimbo + "hoje"
    sai = V.ease((t - T_TROCA) / 0.4)
    a = V.ease((t - 1.6) / 0.4) * (1 - sai)
    if a > 0.01:
        img.alpha_composite(V.com_alfa(cal, a), (CX0, int(CY0 + 50 * (1 - a) - 40 * sai)))
        k = (t - 2.8) / 0.25
        if k > 0:
            sc = 1 + 1.2 * max(0, 1 - k)
            c = CAR.resize((int(CAR.width * sc), int(CAR.height * sc)), Image.BICUBIC)
            c = V.com_alfa(c, min(1, k) * (1 - sai))
            img.alpha_composite(c, (int(CAR_XY[0] - c.width / 2), int(CAR_XY[1] - c.height / 2 - 40 * sai)))
        ah = V.ease((t - 3.6) / 0.4) * (1 - sai)
        if ah > 0.01:
            img.alpha_composite(V.com_alfa(hoje, ah), ((W - hoje.width) // 2, int(1150 + 30 * (1 - ah))))
    # depois: caixas caindo + "aluga no natal"
    for n, (r, x, y) in enumerate(CAIXAS):
        e = V.ease((t - T_TROCA - 0.2 - n * 0.12) / 0.4)
        if e > 0:
            img.alpha_composite(V.com_alfa(r, e), (x, int(y - 150 * (1 - e))))
    aa = V.ease((t - T_TROCA - 1.4) / 0.4)
    if aa > 0.01:
        img.alpha_composite(V.com_alfa(aluga, aa), ((W - aluga.width) // 2, int(1225 + 30 * (1 - aa))))
    V.pop(img, rodape, W / 2, 1810, 0.6, t)
    return img


def main():
    nome = "story_hoje" if HOJE else "story_amanha"
    out = os.path.join(F.OUT, nome + ".mp4")
    ff = imageio_ffmpeg.get_ffmpeg_exe()
    p = subprocess.Popen([ff, "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                          "-r", str(FPS), "-i", "-", "-f", "lavfi", "-i", "anullsrc=r=44100:cl=stereo",
                          "-shortest", "-c:v", "libx264", "-crf", "18", "-preset", "medium", "-pix_fmt", "yuv420p",
                          "-c:a", "aac", "-b:a", "64k", "-movflags", "+faststart", out], stdin=subprocess.PIPE)
    for n in range(int(DUR * FPS)):
        p.stdin.write(np.asarray(quadro(n / FPS).convert("RGB")).tobytes())
    p.stdin.close()
    p.wait()
    quadro(4.5).convert("RGB").save(os.path.join(F.OUT, nome + ".png"))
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
