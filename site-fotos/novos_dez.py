#!/usr/bin/env python3
"""Fotos dos jogos NOVOS do site Rejoy sem imagem (11/dez): caixa OFICIAL recortada sobre fundo laranja liso com
sombra, 1024x1024, no padrão das outras fotos do site (render da caixa no laranja ~(228,118,40)).
Fontes: Coffee Rush Grab & Go = Galápagos CFR101 (PNG com alfa); Emblems e Kingdom Crossing = loja da Across the
Board (tcdn); Kluster = site da Borderline Editions (box_kluster.webp, fundo branco).

    /usr/bin/python3 novos_dez.py <pasta_com_os_originais>   # → out/novos_dez/*.jpg
"""
import os
import sys

import cv2
import numpy as np
from PIL import Image, ImageFilter

S = 1024
SRC = sys.argv[1]
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "out", "novos_dez")

JOGOS = {
    "Coffee Rush Grab & Go": ("coffee_gg.png", None),
    "Kingdom Crossing": ("kingdom_crossing_1_20261016145550_8e62dc1e68d5.png", None),
    "Emblems": ("emblems_3_20261016151301_96b8797af770.png", "branco"),
    "Kluster": ("bl_box.png", "branco_topo"),
}


def sem_branco(im, topo=False):
    a = np.array(im.convert("RGB"))
    if topo:                                  # Borderline: a caixa fica no alto; embaixo vêm ícones (cortar)
        a = a[: int(a.shape[0] * 0.56)]
    h, w = a.shape[:2]
    claro = (a.min(axis=2) > 236).astype(np.uint8)
    if topo:                                  # caixa preta: o reflexo cinza do chão não é caixa → só o escuro
        claro = (a.max(axis=2) > 150).astype(np.uint8)
        obj = (1 - claro).astype(np.uint8)
        obj = cv2.morphologyEx(obj, cv2.MORPH_CLOSE, np.ones((9, 9), np.uint8))
        return _casco(a, obj)
    m = np.zeros((h + 2, w + 2), np.uint8)
    fundo = np.zeros((h, w), np.uint8)
    for x, y in [(0, 0), (w - 1, 0), (0, h - 1), (w - 1, h - 1), (w // 2, 0), (w // 2, h - 1)]:
        if claro[y, x]:
            cv2.floodFill(claro.copy(), m, (x, y), 1, flags=4 | (255 << 8) | cv2.FLOODFILL_MASK_ONLY)
    fundo = m[1:-1, 1:-1] > 0
    obj = (~fundo).astype(np.uint8)
    return _casco(a, obj)


def _casco(a, obj):
    n, lab, st, _ = cv2.connectedComponentsWithStats(obj, 8)
    k = 1 + np.argmax(st[1:, cv2.CC_STAT_AREA])
    obj = (lab == k).astype(np.uint8)
    hull = cv2.convexHull(cv2.findNonZero(obj))
    mask = np.zeros_like(obj)
    cv2.fillConvexPoly(mask, hull, 255)
    mask = cv2.erode(mask, np.ones((3, 3), np.uint8))
    mask = cv2.GaussianBlur(mask, (3, 3), 0)
    rgba = np.dstack([a, mask])
    return Image.fromarray(rgba, "RGBA")


def fundo():
    y, x = np.mgrid[0:S, 0:S].astype(float) / S
    d = np.sqrt((x - 0.55) ** 2 + (y - 0.45) ** 2)
    base = np.array([238, 128, 44.0])
    borda = np.array([214, 104, 30.0])
    t = np.clip(d / 0.8, 0, 1)[..., None]
    img = base * (1 - t) + borda * t
    img = img + np.random.default_rng(1).normal(0, 1.2, img.shape)
    return Image.fromarray(np.clip(img, 0, 255).astype(np.uint8)).convert("RGBA")


def monta(caixa):
    bb = caixa.getchannel("A").getbbox()
    caixa = caixa.crop(bb)
    esc = min(0.74 * S / caixa.width, 0.80 * S / caixa.height)
    caixa = caixa.resize((round(caixa.width * esc), round(caixa.height * esc)), Image.LANCZOS)
    img = fundo()
    x = (S - caixa.width) // 2
    y = (S - caixa.height) // 2 + 10
    # sombra de contato + sombra suave
    a = caixa.getchannel("A")
    for off, blur, op in ((22, 40, 0.38), (6, 10, 0.35)):
        sh = Image.new("L", (S, S), 0)
        sh.paste(a.point(lambda v: int(v * op)), (x + off, y + off))
        sh = sh.filter(ImageFilter.GaussianBlur(blur))
        img.alpha_composite(Image.merge("RGBA", [Image.new("L", (S, S), c) for c in (90, 38, 8)] + [sh]))
    img.alpha_composite(caixa, (x, y))
    return img.convert("RGB")


def main():
    os.makedirs(OUT, exist_ok=True)
    for nome, (arq, modo) in JOGOS.items():
        im = Image.open(os.path.join(SRC, arq))
        if modo is None:
            im = im.convert("RGBA")
        else:
            im = sem_branco(im, topo=(modo == "branco_topo"))
        monta(im).save(os.path.join(OUT, nome.replace("&", "e").replace(" ", "_") + ".jpg"), quality=95)
        print("ok", nome)


if __name__ == "__main__":
    main()
