#!/usr/bin/env python3
"""ALERTA do Domingo de Jogos (7/dez/2026, pedido dela: "mais alarmista, que chame atenção; vou turbinar no Instagram").
Cara de ALERTA: fundo vermelho escuro, fitas zebradas amarelo/preto "ATENÇÃO", sirene vermelha com fachos girando,
"NÃO FICA DE FORA!", "SÓ 30 VAGAS" carimbado, prêmio (1, 2, 3, Lucha!) e "RESERVA AGORA:" + seta com o espaço do adesivo.
SEM "últimas vagas" (as reservas ainda estavam baixas: urgência só com o que é verdade: 30 vagas, é esse domingo, prêmio).
Tudo importante entre y 300 e 1560 (área segura de anúncio).

    /usr/bin/python3 alerta.py      # out/alerta/story.png + out/alerta_{com_som,para_musica}_final.mp4 (7 s, loop)
"""
import math
import os

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

import domingo as D
import premio as P
import desafio_hitster as DH
import kit as K
import sons as S
from tarde import E, W, H, MAR, AMA, BR
from motor import FPS

OUT = D.OUT
PASTA = os.path.join(OUT, "alerta")
DUR = 7.0
VERM = (214, 30, 38)
PRETO = (25, 18, 14)
GIRO = 1.4  # segundos por volta da sirene (5 voltas em 7 s = loop)


def fundo():
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    r = np.sqrt(((xx - W / 2) / W) ** 2 + ((yy - 430) / H) ** 2)
    a = np.clip(1 - r * 1.6, 0, 1)[..., None]
    img = np.array([96, 10, 16], np.float32) * (1 - a) + np.array([190, 22, 30], np.float32) * a
    return Image.fromarray(img.astype(np.uint8)).convert("RGBA")


FUNDO = fundo()


def fita(txt, rot):
    w, h = 1500, 96
    im = Image.new("RGBA", (w, h), AMA + (255,))
    d = ImageDraw.Draw(im)
    for x in range(-h, w + h, 70):
        d.polygon([(x, 0), (x + 34, 0), (x + 34 - h, h), (x - h, h)], fill=PRETO)
    faixa = Image.new("RGBA", (w, 60), AMA + (255,))
    fd = ImageDraw.Draw(faixa)
    f = E.lilita(46)
    x = 10
    while x < w:
        fd.text((x, 30), txt, font=f, fill=PRETO, anchor="lm")
        x += fd.textlength(txt, font=f) + 30
    im.alpha_composite(faixa, (0, 18))
    d.rectangle((0, 0, w - 1, h - 1), outline=PRETO, width=6)
    return im.rotate(rot, expand=True, resample=Image.BICUBIC)


FITA1, FITA2 = fita("ATENÇÃO  ·  NÃO FICA DE FORA", -5), fita("ATENÇÃO  ·  É ESSE DOMINGO", 4)


def sirene(t):
    """Sirene vermelha com fachos de luz girando."""
    s = 520
    im = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    luz = Image.new("L", (s, s), 0)
    d = ImageDraw.Draw(luz)
    a0 = 360 * (t / GIRO)
    for k in (0, 180):
        d.pieslice((0, 0, s, s), a0 + k - 22, a0 + k + 22, fill=255)
    luz = luz.filter(ImageFilter.GaussianBlur(14))
    yy, xx = np.mgrid[0:s, 0:s].astype(np.float32)
    queda = np.clip(1 - np.hypot(xx - s / 2, yy - s / 2) / (s / 2), 0, 1) ** 0.7   # some antes da borda (sem quadrado)
    luz = Image.fromarray((np.asarray(luz, np.float32) * queda).astype(np.uint8))
    im.paste((255, 215, 150, 255), (0, 0), luz)
    pulso = 0.6 + 0.4 * abs(math.cos(math.pi * t / GIRO))
    brilho = Image.new("L", (s, s), 0)
    ImageDraw.Draw(brilho).ellipse((140, 120, 380, 360), fill=int(200 * pulso))
    im.paste((255, 120, 90, 255), (0, 0), brilho.filter(ImageFilter.GaussianBlur(40)))
    d = ImageDraw.Draw(im)
    cx = s / 2
    d.rectangle((cx - 120, 330, cx + 120, 385), fill=PRETO, outline=MAR, width=6)       # base
    d.pieslice((cx - 95, 150, cx + 95, 430), 180, 360, fill=(230, 30, 35), outline=MAR, width=6)  # cúpula
    d.rectangle((cx - 95, 288, cx + 95, 332), fill=(230, 30, 35))
    d.line((cx - 95, 290, cx - 95, 332), fill=MAR, width=6)
    d.line((cx + 95, 290, cx + 95, 332), fill=MAR, width=6)
    d.ellipse((cx - 55, 200, cx - 20, 270), fill=(255, 190, 180))                         # reflexo
    return im


def carimbo():
    w, h = 760, 190
    im = Image.new("RGBA", (w + 20, h + 20), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((10, 10, w + 10, h + 10), 26, fill=BR, outline=PRETO, width=10)
    d.rounded_rectangle((26, 26, w - 6, h - 6), 18, outline=VERM, width=5)
    d.text((w / 2 + 10, 78), "SÓ 30 VAGAS", font=E.lilita(96), fill=VERM, anchor="mm")
    d.text((w / 2 + 10, 150), "e a reserva é antes do evento", font=E.fig(34, 900), fill=PRETO, anchor="mm")
    return im.rotate(-4, expand=True, resample=Image.BICUBIC)


def premio():
    w, h = 900, 250
    b = E.bloco(w, h, AMA, raio=34, ow=7, sombra=10).copy()
    d = ImageDraw.Draw(b)
    cx = P.premio(205)
    b.alpha_composite(cx, (30, int(h / 2 - cx.height / 2) - 4))
    x = 30 + cx.width + 30
    d.text((x, 66), "TEM PRÊMIO!", font=E.lilita(70), fill=VERM, anchor="lm", stroke_width=3, stroke_fill=MAR)
    d.text((x, 132), "quem vencer o Desafio Hitster", font=E.fig(32, 900), fill=MAR, anchor="lm")
    d.text((x, 174), "leva um 1, 2, 3, Lucha!", font=E.fig(32, 900), fill=MAR, anchor="lm")
    d.text((x, 214), "e outros prêmios", font=E.fig(28, 700), fill=MAR, anchor="lm")
    return b


CARIMBO, PREMIO = carimbo(), premio()


def seta():
    s = Image.new("RGBA", (140, 160), (0, 0, 0, 0))
    d = ImageDraw.Draw(s)
    pts = [(48, 0), (92, 0), (92, 80), (132, 80), (70, 156), (8, 80), (48, 80)]
    d.polygon(pts, fill=AMA)
    d.line(pts + [pts[0]], fill=PRETO, width=7)
    return s


SETA = seta()


def quadro(t, parado=False):
    img = FUNDO.copy()
    tre = 0 if parado else 3 * math.sin(t * 40) * (1 if (t % 1.4) < 0.25 else 0)  # tremidinha a cada volta
    img.alpha_composite(FITA1, (int(W / 2 - FITA1.width / 2), 150 - FITA1.height // 2))
    sr = sirene(t if not parado else 0.15)
    img.alpha_composite(sr, (int(W / 2 - sr.width / 2), 120))
    E.cola(img, E.titulo("NÃO FICA\nDE FORA!", 132, AMA), W / 2 + tre, 700, -3, 1, 1)
    E.cola(img, E.pilula("DOMINGO DE JOGOS · 13/12 · 13H ÀS 19H", 38, BR, PRETO, fonte_titulo=True), W / 2, 895, 1, 1, 1)
    E.cola(img, E.pilula("BECA’S CAFÉ · RUA SOROCABA, 35 · MAUÁ", 30, PRETO, BR, fonte_titulo=True), W / 2, 975, -1, 1, 1)
    pul = 1.0 if parado else 1 + 0.035 * abs(math.sin(math.pi * t / 0.7))
    E.cola(img, CARIMBO, W / 2, 1130, 0, pul, 1)
    E.cola(img, PREMIO, W / 2, 1360, 0, 1, 1)
    E.cola(img, E.pilula("RESERVA AGORA:", 50, AMA, PRETO, fonte_titulo=True), W / 2, 1540, 0, 1, 1)
    dy = 0 if parado else 12 * abs(math.sin(math.pi * t / 0.7))
    E.cola(img, SETA, W / 2, 1640 + dy, 0, 0.7, 1)      # adesivo de link logo abaixo (y ≈ 1700–1800)
    img.alpha_composite(FITA2, (int(W / 2 - FITA2.width / 2), 1860 - FITA2.height // 2))
    return img.convert("RGB")


def render(fi):
    return quadro(fi / FPS).tobytes()


def sirene_som(d):
    t = S.t_(d)
    f = 700 + 350 * np.sin(2 * np.pi * t / GIRO * 2)
    s = np.sin(2 * np.pi * np.cumsum(f) / S.SR) + 0.3 * np.sin(4 * np.pi * np.cumsum(f) / S.SR)
    return S.lp_fft(s, 2500) * 0.5


def main():
    os.makedirs(PASTA, exist_ok=True)
    quadro(1.0, parado=True).save(os.path.join(PASTA, "story.png"))
    com, sem = os.path.join(OUT, "_alerta_com.wav"), os.path.join(OUT, "_alerta_sem.wav")
    ev = [(0.0, sirene_som(DUR) * 0.5, 0.5)]
    S.grava(com, DUR, ev, S.musica_pop(DUR + 0.5, 0.0), musica_ganho=0.55, fx_ganho=0.35)
    S.grava(sem, DUR, [(0.0, np.full(int(DUR * S.SR), 1e-4), 1.0)], None)  # quase silêncio (loudnorm não aceita silêncio puro)
    K.entrega("alerta", DUR, render, com, sem)
    print("ok")


if __name__ == "__main__":
    main()
