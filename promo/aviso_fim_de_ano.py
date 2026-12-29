"""Story de aviso (29/dez/2026): entregas até amanhã, 30/12, retiradas até 31/12 às 12h e volta ao normal em 02/01.
Fundo da promoção de fim de ano (Natal × Ano Novo na diagonal), dois cartões de calendário.

    /usr/bin/python3 aviso_fim_de_ano.py     # out/fim_de_ano/story_aviso_prazos.png
"""
import os
import sys

from PIL import Image, ImageDraw

ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ROOT)
import fim_de_ano as F  # noqa: E402

E = F.E
W, H = 1080, 1920


def cartao(dia, mes, semana, linha1, linha2, cor, w=880, h=330):
    card = E.bloco(w, h, F.CREME, raio=36)
    d = ImageDraw.Draw(card)
    # folhinha do dia à esquerda
    fx, fy, fw, fh = 34, 34, 250, h - 68
    d.rounded_rectangle((fx + 6, fy + 6, fx + fw + 6, fy + fh + 6), 24, fill=E.MARROM)
    d.rounded_rectangle((fx, fy, fx + fw, fy + fh), 24, fill=(255, 255, 255), outline=E.MARROM, width=6)
    d.rounded_rectangle((fx, fy, fx + fw, fy + 72), 24, fill=cor, outline=E.MARROM, width=6)
    d.rectangle((fx + 6, fy + 40, fx + fw - 6, fy + 66), fill=cor)
    d.text((fx + fw / 2, fy + 38), mes, font=E.lilita(40), fill=(255, 255, 255), anchor="mm")
    d.text((fx + fw / 2, fy + 140), dia, font=E.lilita(118), fill=E.MARROM, anchor="mm")
    d.text((fx + fw / 2, fy + fh - 30), semana, font=E.fig(30, 900), fill=cor, anchor="mm")
    # texto à direita
    tx = fx + fw + 40
    d.text((tx, h / 2 - 48), linha1, font=E.lilita(70), fill=cor, anchor="lm")
    d.text((tx, h / 2 + 42), linha2, font=E.lilita(58), fill=E.MARROM, anchor="lm")
    return card


def story():
    img = F.fundo(W, H, semente=11)
    F.centro(img, E.logo(300), 380)
    F.centro(img, E.pilula("AVISO DE FIM DE ANO", 42, F.DOURADO), 560)
    t = E.titulo("ÚLTIMOS DIAS", 120, (255, 255, 255))
    E.cola(img, t, W / 2, 690, rot=-2)
    t = E.titulo("PRA GARANTIR SEU JOGO!", 72, F.DOURADO)
    E.cola(img, t, W / 2, 815, rot=-2)
    E.cola(img, cartao("30", "DEZEMBRO", "QUARTA", "ENTREGAS", "ATÉ AMANHÃ", F.VERMELHO), W / 2, 1060, rot=-1.5)
    E.cola(img, cartao("31", "DEZEMBRO", "QUINTA", "RETIRADAS", "ATÉ AS 12H", F.NOITE), W / 2, 1420, rot=1.5)
    t = E.titulo("A PARTIR DE 02/01, TUDO VOLTA AO NORMAL!", 46, (255, 255, 255))
    F.centro(img, t, 1640)
    p = E.pilula("RESERVE PELO LINK NA BIO", 40, F.DOURADO)
    F.centro(img, p, 1745)
    return img


if __name__ == "__main__":
    os.makedirs(F.OUT, exist_ok=True)
    o = os.path.join(F.OUT, "story_aviso_prazos.png")
    story().convert("RGB").save(o)
    print(o)
