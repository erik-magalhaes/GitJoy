#!/usr/bin/env python3
"""Aviso de ADIAMENTO (era cancelamento; 11/dez virou adiado) do Domingo de Jogos 13/12 (11/dez, pedido deles: "faz uma arte e coloca pra lerem a
legenda"). Mesmo fundo vermelho do kit (reconhecem o evento); cartão creme com o aviso, data riscada, "LEIA A
LEGENDA" + seta. Sem motivo na arte (vai na legenda).

    /usr/bin/python3 cancelado.py   # out/domingo/cancelado_{post,story}.png
"""
import os

from PIL import Image, ImageDraw

import domingo as D
import domingo_carrossel as DC
from tarde import E, MAR, LAR, AMA, BR

CREME = (255, 248, 236)
VERM = (200, 30, 40)


def cartao():
    w, h = 900, 760
    im = E.bloco(w, h, CREME, raio=40, ow=7, sombra=14)
    c = Image.new("RGBA", im.size, (0, 0, 0, 0))
    E.cola(c, E.titulo("AVISO\nIMPORTANTE", 104, LAR), w / 2, 150, 0, 1, 1)
    E.cola(c, E.texto("O nosso", 46, MAR, 700), w / 2, 300, 0, 1, 1)
    E.cola(c, E.texto("DOMINGO DE JOGOS", 60, MAR, 900), w / 2, 362, 0, 1, 1)
    p = E.pilula("13/12 · BECA’S CAFÉ", 44, AMA, MAR, fonte_titulo=True)
    E.cola(c, p, w / 2, 452, -2, 1, 1)
    E.cola(c, E.titulo("FOI ADIADO", 88, BR, contorno=VERM), w / 2, 570, -1, 1, 1)
    E.cola(c, E.texto("Quem já reservou:\na gente te chama no WhatsApp.", 36, MAR, 700, larg_max=820),
           w / 2, 680, 0, 1, 1)
    im.alpha_composite(c)
    return im


def tela(h_total, y0, chamada="LEIA A LEGENDA"):
    img = DC.fundo_parado().crop((0, 0, 1080, h_total)) if h_total <= 1920 else None
    E.cola(img, E.logo(240), 540, y0 + 40, 0, 1, 1)
    E.cola(img, cartao(), 540, y0 + 560, 0, 1, 1)
    E.cola(img, E.pilula(chamada, 54 if len(chamada) < 20 else 44, AMA, MAR, fonte_titulo=True), 540, y0 + 1020, 1, 1, 1)
    E.cola(img, D.seta(), 540, y0 + 1140, 0, 0.6, 1)
    return img.convert("RGB")


def main():
    pasta = os.path.join(D.OUT, "domingo")
    os.makedirs(pasta, exist_ok=True)
    tela(1350, 130).save(os.path.join(pasta, "cancelado_post.png"))
    tela(1920, 380, "DETALHES NO NOSSO ÚLTIMO POST").save(os.path.join(pasta, "cancelado_story.png"))
    print("ok", pasta)


if __name__ == "__main__":
    main()
