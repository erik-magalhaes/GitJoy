#!/usr/bin/env python3
"""Imagem do LEMBRETE no WhatsApp pra quem já recebeu o convite do Domingo de Jogos 13/12 (29/nov, pedido dele:
"cria uma imagem e adiciona que vamos ter premiação"). Mesmo estilo vermelho do kit (guarda-chuvinhas + pisca-pisca);
destaque no Desafio Hitster valendo o 1, 2, 3, Lucha! + outros prêmios. Sem "restam N vagas" (número só no texto).

    /usr/bin/python3 whats_premio.py      # out/domingo/whats_premio.png (1080x1350)
"""
import os

from PIL import ImageDraw

import domingo as D
import domingo_carrossel as DC
import desafio_hitster as DH
from tarde import E, TB, MAR, PET, LAR, AMA, BR

VERDE = (24, 110, 66)


def main():
    img = DC.base(5.0)
    E.cola(img, E.titulo("TÁ CHEGANDO!", 124, AMA), 540, 300, -2, 1, 1)
    E.cola(img, E.pilula("DOMINGO DE JOGOS · ESPECIAL DE NATAL", 40, VERDE, BR, fonte_titulo=True), 540, 420, 1, 1, 1)
    E.cola(img, E.titulo("E VAI TER\nPREMIAÇÃO!", 96, LAR), 360, 590, -2, 1, 1)
    E.cola(img, DH.caixa(300), 850, 600, 7, 1, 1)
    for x, y, s, c, r in ((680, 470, 58, AMA, -12), (1010, 760, 56, PET, 10), (690, 760, 48, BR, 8)):
        E.cola(img, DH.nota(s, c), x, y, r, 1, 1)
    E.cola(img, E.pilula("DESAFIO HITSTER: TODAS AS MESAS JOGAM JUNTAS", 34, PET, BR, fonte_titulo=True),
           540, 795, 0, 1, 1)
    E.cola(img, DH.premio_bloco(), 540, 960, -1, 1, 1)
    y = 1135
    for txt, cor, ct in ((f"{D.DATA} · {D.HORA}", BR, MAR), ("BECA’S CAFÉ · RUA SOROCABA, 35 · MAUÁ", BR, MAR)):
        E.cola(img, E.pilula(txt, 34, cor, ct, fonte_titulo=True), 540, y, 0, 1, 1)
        y += 78
    E.cola(img, E.pilula("RESPONDE AQUI QUE A GENTE GUARDA SUA VAGA!", 32, AMA, MAR, fonte_titulo=True),
           540, 1295, 0, 1, 1)
    os.makedirs(os.path.join(D.OUT, "domingo"), exist_ok=True)
    out = os.path.join(D.OUT, "domingo", "whats_premio.png")
    img.convert("RGB").save(out)
    print("ok", out)


if __name__ == "__main__":
    main()
