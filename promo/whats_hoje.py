#!/usr/bin/env python3
"""Imagem pro WhatsApp do ÚLTIMO DIA da promoção de fim de ano (23/12), 1080x1350, sem espaço de link
(o link vai no texto). Usa as peças de fim_de_ano_amanha.py --hoje.

    /usr/bin/python3 promo/whats_hoje.py   → promo/out/fim_de_ano/whats_hoje.png
"""
import os
import sys

sys.argv.append("--hoje")
import fim_de_ano as F  # noqa: E402
import fim_de_ano_amanha as A  # noqa: E402

E = F.E
W, H = 1080, 1350


def main():
    img = F.fundo(W, H, 23)
    F.topo(img, 40)
    F.centro(img, A.tit1, 240)
    F.centro(img, A.tit2, 355)
    F.centro(img, E.pilula("QUARTA, 23/12 · A PROMO ACABA HOJE", 32, (255, 255, 255)), 440)
    cx, cy = A.CX0, 545
    img.alpha_composite(A.cal, (cx, cy))
    c = A.CAR
    img.alpha_composite(c, (int(cx + 580 + 205 - c.width / 2), int(cy - 22 - c.height / 2)))
    F.centro(img, E.titulo("alugando HOJE: 10 DIAS DE JOGO!", 58, F.DOURADO, larg_max=1000), 905)
    F.monte(img, [(F.MONTE[:6], 180)], 975, 0, semente=7, brilho=False)
    F.centro(img, E.titulo("ALUGA NO NATAL, DEVOLVE NO ANO NOVO!", 42, (255, 255, 255), larg_max=1000), 1222)
    F.centro(img, E.pilula("SUAVEZ.REJOY.COM.BR", 34, (255, 255, 255)), 1290)
    out = os.path.join(F.OUT, "whats_hoje.png")
    img.convert("RGB").save(out)
    print("ok", out)


if __name__ == "__main__":
    main()
