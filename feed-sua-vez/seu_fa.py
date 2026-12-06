#!/usr/bin/env python3
"""Carrossel "QUE TIPO DE FÃ VOCÊ É?" (6/dez/2026): 6 bichinhos NOVOS que eles fizeram no Gemini (folha 3x2 →
assets/seu_fa/gemini_fa.jpg, ampliada 4x com Real-ESRGAN → gemini_fa_x4.jpg), cada tipo de fã com um COMBO do site
(combos/combos.py). Mesmo layout do seu_perde_combos.py; combos diferentes dos que saíram lá.

    /usr/bin/python3 seu_fa.py   # out/seu_fa/01..08.png + stories/ + out/seu_fa_previa.jpg
"""
import os
import random

import numpy as np
from PIL import Image

import seu_perde as SP
import seu_perde_combos as PC
import seu_signo as SS
from seu_mes import W, H, E, letra, selo, papel

ROOT = os.path.dirname(os.path.abspath(__file__))
GEMINI = os.path.join(ROOT, "assets", "seu_fa", "gemini_fa_x4.jpg")
_f = np.asarray(Image.open(GEMINI).convert("RGB")).astype(float)
SP._ns["GEMINI"] = GEMINI
SP._ns["FUNDO_GEMINI"] = np.median(np.concatenate([_f[:8].reshape(-1, 3), _f[-8:].reshape(-1, 3),
                                                   _f[:, :8].reshape(-1, 3), _f[:, -8:].reshape(-1, 3)]), 0)
SP._cache.clear()

PC.TIPOS = [  # (tipo, frase, combo, jogos do combo, oferta, fundo pastel)
    ("O FÃ DE\nSUPER-HERÓI", "JÁ SENTA NA MESA PRONTO\nPRA SALVAR O MUNDO",
     "Marvel United + Aranhaverso", ["marvel-united", "marvel-united-enter-the-spider-verse"],
     "EXPANSÃO PELA METADE!", (250, 216, 212)),
    ("O FÃ DE\nTERROR", "MORRE DE MEDO,\nMAS NÃO PERDE UM FILME",
     "Final Girl + Mansão Creech", ["final-girl", "final-girl-the-haunting-of-creech-manor"],
     "O FILME SAI PELA METADE!", (226, 220, 236)),
    ("O FÃ DE\nKARAOKÊ", "SABE A LETRA, O ANO\nE AINDA CANTA O SOLO",
     "Festa Hitster", ["hitster", "hitster-lado-b", "hitster-verao"], "3 PELO PREÇO DE 2!", (252, 232, 200)),
    ("O FÃ DE\nMISTÉRIO", "DESCONFIA DE TODO MUNDO\nDESDE O PRIMEIRO MINUTO",
     "Convidados Indesejados 1 + 2", ["awkward-guests", "convidados-indesejados-2-os-casos-berwick"],
     "O 2 SAI PELA METADE!", (246, 224, 206)),
    ("O FÃ DE JOGO\nRAPIDINHO", "JOGO DE DUAS HORAS? NÃO.\nTRÊS DE 10 MINUTOS? SIM!",
     "Linha Micro 4, 5 e 6", ["procuratos", "glifos", "glitches"], "3 PELO PREÇO DE 1!", (222, 234, 216)),
    ("O FÃ DE\nDESAFIO", "JURA QUE ACERTA O DADO\nNO ALVO DE OLHO FECHADO",
     "Dungeon Fighter + Fogo Neles!", ["dungeon-fighter", "dungeon-fighter-fire-at-will"],
     "EXPANSÃO PELA METADE!", (214, 230, 238)),
]


def tela_capa():
    img = papel((250, 228, 206), 411)
    letra(img, "QUE TIPO\nDE FÃ\nVOCÊ É?", 118, W / 2, 620, semente=41)
    letra(img, "(e o combo certo pra você)", 54, W / 2, 855, (90, 70, 70), sw=2, semente=42)
    pos = [(190, 220), (540, 200), (890, 220), (190, 1150), (540, 1170), (890, 1150)]
    for k, (x, y) in enumerate(pos):
        cx = SP.bichinho(k, 290)
        if cx.width > 320:
            cx = cx.resize((320, int(cx.height * 320 / cx.width)), Image.LANCZOS)
        cx = cx.rotate(random.Random(k + 7).uniform(-6, 6), expand=True, resample=Image.BICUBIC)
        img.alpha_composite(cx, (int(x - cx.width / 2), int(y - cx.height / 2)))
    selo(img, W / 2 - 65, 905, 130)
    return img


def tela_final():
    img = papel((226, 220, 236), 433)
    letra(img, "E VOCÊ,\nQUAL É?", 110, W / 2, 330, semente=43)
    letra(img, "comenta aqui e marca\naquele amigo que é fã de terror!", 58, W / 2, 580, (90, 70, 70), sw=2,
          semente=44)
    lg = E.logo(300)
    img.alpha_composite(lg, (int(W / 2 - lg.width / 2), 760))
    letra(img, "TEM COMBO NOVO NO SITE!\nO LINK TÁ NA BIO", 56, W / 2, 1150, semente=45)
    return img


def main():
    d = os.path.join(ROOT, "out", "seu_fa")
    os.makedirs(os.path.join(d, "stories"), exist_ok=True)
    telas = [tela_capa()] + [PC.tela_tipo(k) for k in range(6)] + [tela_final()]
    for k, im in enumerate(telas, 1):
        im.convert("RGB").save(os.path.join(d, f"{k:02d}.png"))
        SS.story_de(im, k == len(telas)).convert("RGB").save(os.path.join(d, "stories", f"story_{k:02d}.png"))
    sh = Image.new("RGB", (4 * 330 + 10, 2 * 420 + 10), (255, 255, 255))
    for k, im in enumerate(telas):
        sh.paste(im.convert("RGB").resize((320, 400), Image.LANCZOS), (10 + (k % 4) * 330, 10 + (k // 4) * 420))
    sh.save(os.path.join(ROOT, "out", "seu_fa_previa.jpg"), quality=90)
    print("ok", len(telas))


if __name__ == "__main__":
    main()
