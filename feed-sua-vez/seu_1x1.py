#!/usr/bin/env python3
"""Versões QUADRADAS (1080x1080) dos carrosséis de bichinhos com combos (6/dez/2026, pedido dele: "não ficou 1x1"):
"Como você reage quando perde?" (seu_perde_combos.py) e "Que tipo de fã você é?" (seu_fa.py). Mesmas telas, peças
reposicionadas e menores para caber no quadrado.

    /usr/bin/python3 seu_1x1.py   # out/seu_perde_combos_1x1/ e out/seu_fa_1x1/ (01..08.png) + prévias
"""
import importlib
import os
import random

from PIL import Image

import seu_mes as SM
import seu_perde as SP
import seu_perde_combos as PC
from seu_mes import W, E, letra, selo, papel

ROOT = os.path.dirname(os.path.abspath(__file__))
H = 1080
SM.H = H  # papel() usa o H do seu_mes


def tela_tipo(k):
    tipo, frase, combo, jogos, oferta, cor = PC.TIPOS[k]
    img = papel(cor, k + 81)
    duas = "\n" in tipo
    letra(img, tipo, 84 if duas else 96, W / 2, 125 if duas else 110, semente=k)
    b = SP.bichinho(k, 370)
    if b.width > 620:
        b = b.resize((620, int(b.height * 620 / b.width)), Image.LANCZOS)
    img.alpha_composite(b, (int(W / 2 - b.width / 2), int(428 - b.height / 2)))
    letra(img, frase, 46, W / 2, 692, semente=k + 50)
    lq = PC.C.leque(jogos, 400, 255)
    lq = lq.crop(lq.getbbox())
    x0 = int(W - 20 - lq.width)
    img.alpha_composite(lq, (x0, int(H - 20 - lq.height)))
    E.cola(img, E.pilula(oferta, 30, E.AMARELO, E.MARROM, fonte_titulo=True), x0 / 2 + 20, 812, -3, 1, 1)
    nome = PC.QUEBRA.get(combo, combo.replace(" + ", "\n+ ") if len(combo) > 18 else combo)
    letra(img, "combo:\n" + nome, 36, x0 / 2 + 20, 900 + 20 * nome.count("\n"), (80, 70, 70), sw=1,
          semente=k + 90)
    selo(img, 30, H - 115, 135)
    return img


def tela_capa(titulo, cor, semente, giro):
    img = papel(cor, semente)
    letra(img, titulo, 96, W / 2, 470, semente=semente % 97)
    letra(img, "(e o combo certo pra você)", 46, W / 2, 680, (90, 70, 70), sw=2, semente=semente % 97 + 1)
    pos = [(190, 165), (540, 150), (890, 165), (190, 930), (540, 945), (890, 930)]
    for k, (x, y) in enumerate(pos):
        cx = SP.bichinho(k, 230)
        if cx.width > 260:
            cx = cx.resize((260, int(cx.height * 260 / cx.width)), Image.LANCZOS)
        cx = cx.rotate(random.Random(k + giro).uniform(-6, 6), expand=True, resample=Image.BICUBIC)
        img.alpha_composite(cx, (int(x - cx.width / 2), int(y - cx.height / 2)))
    selo(img, W / 2 - 55, 725, 110)
    return img


def tela_final(cor, semente, amigo):
    img = papel(cor, semente)
    letra(img, "E VOCÊ,\nQUAL É?", 100, W / 2, 210, semente=semente % 97)
    letra(img, "comenta aqui e marca\n" + amigo, 52, W / 2, 420, (90, 70, 70), sw=2, semente=semente % 97 + 1)
    lg = E.logo(250)
    img.alpha_composite(lg, (int(W / 2 - lg.width / 2), 540))
    letra(img, "TEM COMBO NOVO NO SITE!\nO LINK TÁ NA BIO", 52, W / 2, 935, semente=semente % 97 + 2)
    return img


def salva(nome, telas):
    d = os.path.join(ROOT, "out", nome)
    os.makedirs(d, exist_ok=True)
    for k, im in enumerate(telas, 1):
        im.convert("RGB").save(os.path.join(d, f"{k:02d}.png"))
    sh = Image.new("RGB", (4 * 330 + 10, 2 * 330 + 10), (255, 255, 255))
    for k, im in enumerate(telas):
        sh.paste(im.convert("RGB").resize((320, 320), Image.LANCZOS), (10 + (k % 4) * 330, 10 + (k // 4) * 330))
    sh.save(os.path.join(ROOT, "out", nome + "_previa.jpg"), quality=90)


def main():
    # 1) como você reage quando perde (bichinhos do seu_perde)
    salva("seu_perde_combos_1x1",
          [tela_capa("COMO VOCÊ\nREAGE QUANDO\nPERDE?", (252, 226, 200), 399, 0)]
          + [tela_tipo(k) for k in range(6)]
          + [tela_final((250, 214, 206), 377, "aquele amigo que vira a mesa!")])
    # 2) que tipo de fã você é (importar o seu_fa troca a folha do Gemini e os TIPOS)
    importlib.import_module("seu_fa")
    SM.H = H
    salva("seu_fa_1x1",
          [tela_capa("QUE TIPO\nDE FÃ\nVOCÊ É?", (250, 228, 206), 411, 7)]
          + [tela_tipo(k) for k in range(6)]
          + [tela_final((226, 220, 236), 433, "aquele amigo que é fã de terror!")])
    print("ok")


if __name__ == "__main__":
    main()
