#!/usr/bin/env python3
"""Capa do Reels do Domingo de Jogos 13/12 gravado pelo Erik (`domingo_erik.py`, 7/dez).

Quadro dele em tela cheia, recortado de y≥286 do bruto (NUNCA mostrar o topo da estante), pisca-pisca no alto, logo no
canto e o título no pé, dentro da área da grade (y 285–1635). O quadro mais nítido numa janela é escolhido sozinho.

    /usr/bin/python3 capa_domingo_erik.py        # opções → out/capa_domingo_erik_{1,2}.png + out/capa_domingo_erik_opcoes.jpg
"""
import os
import subprocess

import cv2
import numpy as np
from PIL import Image, ImageDraw

import kit as K
import domingo as D
from tarde import E, W, H, MAR, PET, AMA, BR

ROOT = os.path.dirname(os.path.abspath(__file__))
BRUTOS = os.path.join(ROOT, "brutos", "dez07")
OUT = os.path.join(ROOT, "out")
TOPO = 286
# (arquivo, início e fim da janela onde procurar o quadro mais nítido)
OPCOES = [("093359", 112.9, 114.6),   # entrando com a pilha de jogos
          ("093224", 35.0, 35.6)]     # sorrindo com o Hitster


def quadro(arq, a, b):
    melhor, nota = None, -1
    for t in np.arange(a, b, 0.1):
        r = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{t:.2f}", "-i", os.path.join(BRUTOS, arq + ".mp4"),
                            "-frames:v", "1", "-vf", f"crop=920:1636:80:{TOPO}", "-f", "image2pipe", "-vcodec", "png",
                            "-"], capture_output=True, check=True).stdout
        im = cv2.imdecode(np.frombuffer(r, np.uint8), cv2.IMREAD_COLOR)
        n = cv2.Laplacian(cv2.cvtColor(im, cv2.COLOR_BGR2GRAY)[200:900], cv2.CV_64F).var()
        if n > nota:
            melhor, nota = im, n
    return Image.fromarray(cv2.cvtColor(melhor, cv2.COLOR_BGR2RGB)).resize((W, H), Image.LANCZOS)


def capa(foto):
    img = foto.convert("RGBA")
    K.escurece(img, 1230, 1680, 175)
    img.alpha_composite(D._luzes(0), (0, 0))
    lg = E.logo(200)
    img.alpha_composite(lg, (W - lg.width - 30, 150))
    E.cola(img, D.selo_fim_de_ano(42), W / 2, 1250, -3, 1, 1)
    t = K.titulo("DOMINGO\nDE JOGOS", 140, AMA)
    img.alpha_composite(t, (int(W / 2 - t.width / 2), int(1430 - t.height / 2)))
    E.cola(img, E.pilula("13/12 · NO BECA’S CAFÉ", 46, PET, BR, fonte_titulo=True), W / 2, 1600, 2, 1, 1)
    return img.convert("RGB")


def main():
    os.makedirs(OUT, exist_ok=True)
    w, h = 405, 720
    sh = Image.new("RGB", (len(OPCOES) * (w + 10) + 10, h + 70), (240, 236, 228))
    d = ImageDraw.Draw(sh)
    for k, (arq, a, b) in enumerate(OPCOES):
        im = capa(quadro(arq, a, b))
        im.save(os.path.join(OUT, f"capa_domingo_erik_{k + 1}.png"))
        x = 10 + k * (w + 10)
        d.text((x + w / 2, 35), f"OPÇÃO {k + 1}", font=E.lilita(40), fill=MAR, anchor="mm")
        sh.paste(im.resize((w, h), Image.LANCZOS), (x, 60))
    sh.save(os.path.join(OUT, "capa_domingo_erik_opcoes.jpg"), quality=90)
    print("ok")


if __name__ == "__main__":
    main()
