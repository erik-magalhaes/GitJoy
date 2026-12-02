#!/usr/bin/env python3
"""Imagem do Domingo de Jogos com FOCO NA PREMIAÇÃO (2/dez/2026, pedido dele: "uma imagem com os detalhes do evento,
preço, mas com foco realmente na premiação"; o Reels do desafio ele não quis). Ainda sem nenhuma reserva.
Visual aprovado do domingo (vermelho natalino + guarda-chuvinhas + pisca-pisca). O PRÊMIO de verdade aparece: os
vouchers de locação (desafio_hitster.voucher) em leque = 1 aluguel grátis por pessoa da mesa campeã.

    /usr/bin/python3 premio.py      # out/premio/post.png (1080x1350) e story.png (1080x1920, com espaço do link)
"""
import os

from PIL import Image, ImageDraw

import domingo as D
import desafio_hitster as DH
from tarde import E, TB, W, MAR, PET, LAR, AMA, BR

PASTA = os.path.join(D.OUT, "premio")
VERDE = (24, 110, 66)


def leque(w):
    """3 vouchers em leque (o prêmio de verdade)."""
    vs = [DH.voucher(n).convert("RGBA") for n in (1, 2, 3)]
    vs = [v.resize((w, int(w * v.height / v.width)), Image.LANCZOS) for v in vs]
    tela = Image.new("RGBA", (int(w * 1.55), int(w * 1.05)), (0, 0, 0, 0))
    cx, cy = tela.width / 2, tela.height / 2
    for v, (dx, dy, r) in zip(vs, ((-0.2, 0.1, 9), (0.2, 0.08, -8), (0, -0.04, 1))):
        E.cola(tela, E.bloco(v.width + 16, v.height + 16, BR, raio=12, ow=5, sombra=12), cx + dx * w, cy + dy * w, r, 1, 1)
        E.cola(tela, v, cx + dx * w, cy + dy * w, r, 1, 1)
    return tela


def info(w=940):
    h = 300
    c = E.bloco(w, h, D.CREME, raio=36, ow=7, sombra=12).copy()
    d = ImageDraw.Draw(c)
    sel = E.pilula(f"{D.DATA} · {D.HORA}", 42, AMA, MAR, fonte_titulo=True)
    c.alpha_composite(sel, (int(w / 2 - sel.width / 2), 26))
    d.text((w / 2, 140), D.ENDERECO, font=D.cabe(D.ENDERECO, w - 80, 36), fill=MAR, anchor="mm")
    d.text((w / 2, 200), "R$ 40 · R$ 25 viram consumação no café", font=E.fig(36, 900), fill=MAR, anchor="mm")
    d.text((w / 2, 252), "a gente leva os jogos e ensina tudo", font=E.fig(32, 700), fill=PET, anchor="mm")
    return c


def arte(h):
    """Post 1080x1350 ou Story 1080x1920 (no Story tudo sobe um pouco e fica livre ~y 1470–1640 pro adesivo de link)."""
    img = D.fundo(3.0).crop((0, 0, W, h)) if h == 1350 else D.fundo(3.0)
    oy = 0 if h == 1350 else 40
    E.cola(img, E.pilula("DOMINGO DE JOGOS · ESPECIAL DE NATAL", 34, VERDE, BR, fonte_titulo=True), 540, oy + 175, 1, 1, 1)
    E.cola(img, E.titulo("TEM PRÊMIO\nNA MESA!", 118, AMA), 540, oy + 325, -2, 1, 1)
    E.cola(img, E.pilula("A MESA CAMPEÃ DO DESAFIO HITSTER GANHA:", 34, BR, MAR, fonte_titulo=True), 540, oy + 495, 0, 1, 1)
    E.cola(img, leque(400), 575, oy + 705, 0, 1, 1)
    E.cola(img, DH.caixa(230), 150, oy + 720, -8, 1, 1)
    for x, y, s_, c, r in ((945, oy + 585, 60, AMA, 10), (965, oy + 820, 52, PET, -8)):
        E.cola(img, DH.nota(s_, c), x, y, r, 1, 1)
    frase = E.bloco(900, 120, AMA, raio=30, ow=7, sombra=10).copy()
    d = ImageDraw.Draw(frase)
    d.text((450, 42), "1 ALUGUEL DE JOGO GRÁTIS", font=E.lilita(52), fill=D.VERM, anchor="mm", stroke_width=2,
           stroke_fill=MAR)
    d.text((450, 92), "pra CADA pessoa da mesa!", font=E.fig(36, 900), fill=MAR, anchor="mm")
    E.cola(img, frase, 540, oy + 950, -1, 1, 1)
    E.cola(img, info(), 540, oy + 1142, 0, 0.86, 1)
    if h == 1350:
        E.cola(img, E.pilula("VAGAS LIMITADAS · RESERVE PELO LINK NA BIO", 32, PET, BR, fonte_titulo=True), 540, 1308,
               0, 1, 1)
        return img.convert("RGB")
    E.cola(img, E.pilula("VAGAS LIMITADAS · GARANTA A SUA AQUI:", 38, PET, BR, fonte_titulo=True), 540, 1355, 0, 1, 1)
    E.cola(img, D.seta(), 540, 1440, 0, 0.45, 1)
    return img.convert("RGB")


def main():
    os.makedirs(PASTA, exist_ok=True)
    arte(1350).save(os.path.join(PASTA, "post.png"))
    arte(1920).save(os.path.join(PASTA, "story.png"))
    print("ok", PASTA)


if __name__ == "__main__":
    main()
