#!/usr/bin/env python3
"""Carrossel "COMO VOCÊ REAGE QUANDO PERDE?" ligado aos COMBOS do site (6/dez/2026, pedido dele): os mesmos 6
bichinhos do seu_perde.py, mas cada tipo de perdedor ganha um COMBO do site (combos/combos.py) no lugar do jogo:
leque com as caixas do combo + a oferta do combo em pílula. Final: "acha o seu combo no site".

    /usr/bin/python3 seu_perde_combos.py   # out/seu_perde_combos/01..08.png + stories/ + previa
"""
import os
import sys

from PIL import Image

import seu_perde as SP
import seu_signo as SS
from seu_mes import W, H, E, letra, selo, papel

ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(ROOT), "combos"))
import combos as C  # noqa: E402

TIPOS = [  # (tipo, frase, combo, jogos do combo, oferta, fundo pastel)
    ("O QUE VIRA\nA MESA", "NO COOPERATIVO É TODO MUNDO\nCONTRA O VILÃO: VIRA PRA QUEM?",
     "Marvel United + Pantera Negra", ["marvel-united", "marvel-united-rise-of-the-black-panther"],
     "EXPANSÃO PELA METADE!", (250, 214, 206)),
    ("O QUE PEDE\nREVANCHE", "TRÊS HITSTERS NA MESA:\nREVANCHE ATÉ A FESTA ACABAR",
     "Festa Hitster", ["hitster", "hitster-lado-b", "hitster-verao"], "3 PELO PREÇO DE 2!", (252, 230, 196)),
    ("O QUE \"DEIXOU\"\nVOCÊ GANHAR", "PERDEU O PRIMEIRO MISTÉRIO?\nTEM O 2 PRA PROVAR QUE É ESPERTO",
     "Convidados Indesejados 1 + 2", ["awkward-guests", "convidados-indesejados-2-os-casos-berwick"],
     "O 2 SAI PELA METADE!", (246, 222, 210)),
    ("O QUE CULPA\nO DADO", "AQUI QUEM ARREMESSA O DADO\nÉ VOCÊ: A CULPA É DA MIRA",
     "Dungeon Fighter + Fogo Neles!", ["dungeon-fighter", "dungeon-fighter-fire-at-will"],
     "EXPANSÃO PELA METADE!", (220, 236, 214)),
    ("O QUE NEM\nPERCEBEU", "PARTIDA DE 10 MINUTOS:\nNEM DEU TEMPO DE VER QUE PERDEU",
     "Linha Micro 1, 2 e 3", ["o-que-o-que", "duo-regna", "qui-quitanda"], "3 PELO PREÇO DE 1!", (226, 222, 236)),
    ("O DRAMÁTICO", "QUER DRAMA DE VERDADE?\nVOCÊ SOZINHO CONTRA O ASSASSINO",
     "Final Girl + Happy Trails", ["final-girl", "final-girl-the-happy-trails-horror"],
     "O FILME SAI PELA METADE!", (214, 230, 236)),
]


QUEBRA = {"Convidados Indesejados 1 + 2": "Convidados\nIndesejados 1 + 2"}


def tela_tipo(k):
    tipo, frase, combo, jogos, oferta, cor = TIPOS[k]
    img = papel(cor, k + 81)
    duas = "\n" in tipo
    letra(img, tipo, 100 if duas else 110, W / 2, 175 if duas else 160, semente=k)
    b = SP.bichinho(k, 480)
    if b.width > 780:
        b = b.resize((780, int(b.height * 780 / b.width)), Image.LANCZOS)
    img.alpha_composite(b, (int(W / 2 - b.width / 2), int(555 - b.height / 2)))
    letra(img, frase, 54, W / 2, 868, semente=k + 50)
    # leque com as caixas do combo, embaixo à direita
    lq = C.leque(jogos, 470, 300)
    lq = lq.crop(lq.getbbox())
    x0 = int(W - 20 - lq.width)
    y0 = int(H - 20 - lq.height)
    img.alpha_composite(lq, (x0, y0))
    # oferta em pílula, à esquerda, e o nome do combo à mão
    E.cola(img, E.pilula(oferta, 34, E.AMARELO, E.MARROM, fonte_titulo=True), x0 / 2 + 20, 1025, -3, 1, 1)
    nome = QUEBRA.get(combo, combo.replace(" + ", "\n+ ") if len(combo) > 18 else combo)
    letra(img, "combo:\n" + nome, 40, x0 / 2 + 20, 1125 + 22 * nome.count("\n"), (80, 70, 70), sw=1,
          semente=k + 90)
    selo(img, 34, H - 128, 150)
    return img


def tela_capa():
    """A capa do seu_perde, com "(e o combo certo pra você)" no lugar do "(seja sincero)"."""
    import random
    img = papel((252, 226, 200), 399)
    letra(img, "COMO VOCÊ\nREAGE QUANDO\nPERDE?", 112, W / 2, 620, semente=37)
    letra(img, "(e o combo certo pra você)", 54, W / 2, 855, (90, 70, 70), sw=2, semente=38)
    pos = [(190, 220), (540, 200), (890, 220), (190, 1150), (540, 1170), (890, 1150)]
    for k, (x, y) in enumerate(pos):
        cx = SP.bichinho(k, 290)
        if cx.width > 320:
            cx = cx.resize((320, int(cx.height * 320 / cx.width)), Image.LANCZOS)
        cx = cx.rotate(random.Random(k).uniform(-6, 6), expand=True, resample=Image.BICUBIC)
        img.alpha_composite(cx, (int(x - cx.width / 2), int(y - cx.height / 2)))
    selo(img, W / 2 - 65, 905, 130)
    return img


def tela_final():
    img = papel((250, 214, 206), 377)
    letra(img, "E VOCÊ,\nQUAL É?", 110, W / 2, 330, semente=33)
    letra(img, "comenta aqui e marca\naquele amigo que vira a mesa!", 58, W / 2, 580, (90, 70, 70), sw=2,
          semente=34)
    lg = E.logo(300)
    img.alpha_composite(lg, (int(W / 2 - lg.width / 2), 760))
    letra(img, "TEM COMBO NOVO NO SITE!\nO LINK TÁ NA BIO", 56, W / 2, 1150, semente=35)
    return img


def main():
    d = os.path.join(ROOT, "out", "seu_perde_combos")
    os.makedirs(os.path.join(d, "stories"), exist_ok=True)
    telas = [tela_capa()] + [tela_tipo(k) for k in range(6)] + [tela_final()]
    for k, im in enumerate(telas, 1):
        im.convert("RGB").save(os.path.join(d, f"{k:02d}.png"))
        SS.story_de(im, k == len(telas)).convert("RGB").save(os.path.join(d, "stories", f"story_{k:02d}.png"))
    sh = Image.new("RGB", (4 * 330 + 10, 2 * 420 + 10), (255, 255, 255))
    for k, im in enumerate(telas):
        sh.paste(im.convert("RGB").resize((320, 400), Image.LANCZOS), (10 + (k % 4) * 330, 10 + (k // 4) * 420))
    sh.save(os.path.join(ROOT, "out", "seu_perde_combos_previa.jpg"), quality=90)
    print("ok", len(telas))


if __name__ == "__main__":
    main()
