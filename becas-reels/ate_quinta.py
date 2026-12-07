#!/usr/bin/env python3
"""Story "RESERVAS SÓ ATÉ QUINTA" do Domingo de Jogos (7/dez/2026). Ela não gostou do alerta (sirene/fitas zebradas):
"faz do zero" e usa "reserva só até quinta, 10/12" (= o prazo interno do mínimo; o mínimo NUNCA aparece).
Visual aprovado do domingo (vermelho de Natal + guarda-chuvinhas + pisca-pisca) com peça nova: a SEMANA de 7 a 13/12
numa tira de calendário, a quinta circulada à caneta ("último dia pra reservar") e o domingo em destaque ("é o dia!").
Espaço do adesivo de link logo abaixo da seta (y ≈ 1640–1780).

    /usr/bin/python3 ate_quinta.py     # out/ate_quinta/story.png
"""
import math
import os

from PIL import Image, ImageDraw

import domingo as D
from tarde import E, W, H, MAR, PET, AMA, BR

PASTA = os.path.join(D.OUT, "ate_quinta")
VERDE = (24, 110, 66)
VERM = (214, 36, 44)
DIAS = [("SEG", 7), ("TER", 8), ("QUA", 9), ("QUI", 10), ("SEX", 11), ("SÁB", 12), ("DOM", 13)]


def caneta(d, cx, cy, rx, ry, cor=VERM, w=9):
    """Círculo feito à mão: duas voltas levemente diferentes."""
    for k, (dr, a0) in enumerate(((0, -20), (7, 10))):
        pts = []
        for i in range(0, 380, 6):
            a = math.radians(i + a0)
            r = 1 + 0.04 * math.sin(i * 0.05 + k)
            pts.append((cx + (rx + dr) * r * math.cos(a), cy + (ry + dr * 0.6) * r * math.sin(a)))
        d.line(pts, fill=cor, width=w - 3 * k, joint="curve")


def semana():
    w, h = 1000, 330
    s = 12
    im = Image.new("RGBA", (w + s + 4, h + s + 4), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((s, s, s + w, s + h), 34, fill=MAR)
    d.rounded_rectangle((0, 0, w, h), 34, fill=D.CREME, outline=MAR, width=7)
    d.rounded_rectangle((0, 0, w, 86), 34, fill=VERDE, outline=MAR, width=7)
    d.rectangle((7, 50, w - 7, 83), fill=VERDE)
    d.line((0, 86, w, 86), fill=MAR, width=7)
    d.text((w / 2, 46), "DEZEMBRO · ESSA SEMANA", font=E.lilita(46), fill=BR, anchor="mm")
    cw = w / 7
    for i, (nome, n) in enumerate(DIAS):
        cx = cw * (i + 0.5)
        if i:
            d.line((cw * i, 100, cw * i, h - 16), fill=(225, 210, 190), width=3)
        if nome == "DOM":
            d.rounded_rectangle((cw * i + 8, 98, cw * (i + 1) - 8, h - 12), 20, fill=AMA, outline=MAR, width=5)
        d.text((cx, 135), nome, font=E.lilita(34), fill=MAR, anchor="mm")
        cor = VERM if nome in ("QUI", "DOM") else MAR
        d.text((cx, 215), str(n), font=E.lilita(84), fill=cor, anchor="mm")
        if nome == "QUI":
            caneta(d, cx, 216, 56, 46)
    d.text((cw * 3.5, 290), "último dia\npra reservar", font=E.fig(22, 900), fill=VERM, anchor="mm", align="center",
           spacing=0)
    d.text((cw * 6.5, 290), "é o dia!", font=E.fig(24, 900), fill=MAR, anchor="mm")
    return im


def info():
    w, h = 940, 250
    c = E.bloco(w, h, D.CREME, raio=36, ow=7, sombra=12).copy()
    d = ImageDraw.Draw(c)
    sel = E.pilula("DOMINGO, 13/12 · DAS 13H ÀS 19H", 40, AMA, MAR, fonte_titulo=True)
    c.alpha_composite(sel, (int(w / 2 - sel.width / 2), 22))
    d.text((w / 2, 125), D.ENDERECO, font=D.cabe(D.ENDERECO, w - 80, 34), fill=MAR, anchor="mm")
    d.text((w / 2, 175), "R$ 40 · R$ 25 viram consumação no café", font=E.fig(34, 900), fill=MAR, anchor="mm")
    d.text((w / 2, 220), "jogos, monitoria e Desafio Hitster valendo prêmio", font=E.fig(29, 700), fill=PET,
           anchor="mm")
    return c


def seta():
    s = Image.new("RGBA", (120, 140), (0, 0, 0, 0))
    d = ImageDraw.Draw(s)
    pts = [(42, 0), (78, 0), (78, 70), (112, 70), (60, 136), (8, 70), (42, 70)]
    d.polygon(pts, fill=AMA)
    d.line(pts + [pts[0]], fill=MAR, width=6)
    return s


def arte():
    img = D.fundo(3.0)
    E.cola(img, E.pilula("DOMINGO DE JOGOS · ESPECIAL DE NATAL", 34, VERDE, BR, fonte_titulo=True), W / 2, 395, 1, 1, 1)
    E.cola(img, E.titulo("RESERVAS SÓ\nATÉ QUINTA!", 118, AMA), W / 2, 560, -2, 1, 1)
    E.cola(img, semana(), W / 2, 905, 0, 1, 1)
    E.cola(img, info(), W / 2, 1225, 0, 1, 1)
    E.cola(img, E.pilula("garanta sua vaga aqui:", 46, BR, MAR), W / 2, 1450, 0, 1, 1)
    E.cola(img, seta(), W / 2, 1545, 0, 0.6, 1)
    return img.convert("RGB")


if __name__ == "__main__":
    os.makedirs(PASTA, exist_ok=True)
    arte().save(os.path.join(PASTA, "story.png"))
    print(os.path.join(PASTA, "story.png"))
