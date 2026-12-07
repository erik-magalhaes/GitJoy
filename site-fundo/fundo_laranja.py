#!/usr/bin/env python3
"""Padroniza as fotos do site (Rejoy) no fundo laranja (3/dez/2026, pedido dela/dele: "os jogos que não estão com fundo
laranja; o Gemini não conseguiu criar").

1. `baixa`: lista os 209 jogos da API (api.rejoy.com.br/api/boardgames, x-tenant-id: suavez) e baixa a foto principal
   → out/orig/<slug>.jpg. `classifica`: fração da borda que é laranja (HSV) → out/classe.json; < 0,9 = fora do padrão
   (conferido no olho: 13 são a capa chapada, sem foto 3D; Código Secreto Imagens tem capa laranja, mas também é chapada).
2. Para esses 13: foto 3D OFICIAL recortada (Marvel United = Spin Master/CMON de marvel-reels; Flip 7 A Vingança = Grok;
   Código Secreto Imagens e Segue o Fluxo = recortes de hobby-reels; Disney Coup = loja da Grok; Manopla do Infinito =
   Galápagos LVL201) pousada num fundo laranja de estúdio com a luz MÉDIA das 196 fotos do site (out/fundo_medio.npy),
   sombra de contato e sombra difusa, grão leve → out/novas/<slug>.jpg (1024x1024, como as do site).

    /usr/bin/python3 fundo_laranja.py      # out/novas/*.jpg + out/novas_folha.jpg
"""
import os

import cv2
import numpy as np
from PIL import Image, ImageFilter

ROOT = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(ROOT)
OUT = os.path.join(ROOT, "out")
S = 1024
MU = os.path.join(REPO, "marvel-reels", "assets", "caixas")
HC = os.path.join(REPO, "hobby-reels", "assets", "caixas")
OF = os.path.join(OUT, "oficial")

CAIXAS = {  # slug do site → foto 3D oficial
    "marvel-united": f"{MU}/base.png",
    "marvel-united-x-men": f"{MU}/xmen.png",
    "marvel-united-x-men-blue-team": f"{MU}/blue_team.png",
    "marvel-united-x-men-gold-team": f"{MU}/x_men_gold_team.png",
    "marvel-united-civil-war": f"{MU}/civil_war.png",
    "marvel-united-enter-the-spider-verse": f"{MU}/enter_the_spider_verse.png",
    "marvel-united-rise-of-the-black-panther": f"{MU}/rise_of_the_black_panther.png",
    "marvel-united-spider-geddon": f"{MU}/spider_geddon.png",
    "flip-7-with-a-vengeance": f"{REPO}/gravados-reels/assets/top10/flip_7_a_vinganca.png",
    "codenames-pictures": f"{HC}/c_digo_secreto_imagens.png",
    "segue-o-fluxo": f"{HC}/segue_o_fluxo.png",
    "marvel-united-multiverse": f"{MU}/multiverse.png",  # 7/dez: a do site já é laranja (foto real); ela pediu igual aos outros Marvel
    "disney-coup-artimanhas-ardilosas": f"{OF}/disney_coup.png",
    "infinity-gauntlet-a-love-letter-game": f"{OF}/manopla.png",
}


def recorta_branco(ent, sai):
    """Foto em fundo branco (Galápagos): branco ligado à borda vira transparente, borda suavizada."""
    im = np.asarray(Image.open(ent).convert("RGB"))
    claro = (im.min(2) > 238).astype(np.uint8)
    n, lab = cv2.connectedComponents(claro)
    bordas = set(lab[0]) | set(lab[-1]) | set(lab[:, 0]) | set(lab[:, -1])
    fundo = np.isin(lab, [b for b in bordas if b and claro[lab == b].any()])
    a = (~fundo).astype(np.uint8) * 255
    n, lab, st, _ = cv2.connectedComponentsWithStats(a)
    a = (lab == 1 + np.argmax(st[1:, 4])).astype(np.uint8) * 255
    # furo do gancho (branco fechado no alto da embalagem) também é vazado
    ys = np.nonzero(a.any(1))[0]
    topo = ys[0] + (ys[-1] - ys[0]) * 0.25
    n2, lab2, st2, _ = cv2.connectedComponentsWithStats(claro)
    for k in range(1, n2):
        x, y, w, h, area = st2[k]
        if area > 800 and y + h < topo and not fundo[lab2 == k].any():
            a[lab2 == k] = 0
    a = cv2.erode(a, np.ones((3, 3), np.uint8))
    a = cv2.GaussianBlur(a, (3, 3), 0)
    ys, xs = np.nonzero(a)
    rgba = np.dstack([im, a])[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    Image.fromarray(rgba, "RGBA").save(sai)


def fundo(semente=1):
    """Fundo de estúdio laranja: superfície suave ajustada à média das fotos do site (só células bem amostradas)."""
    m = np.load(os.path.join(OUT, "fundo_medio.npy"))
    c = np.load(os.path.join(OUT, "fundo_cnt.npy"))
    yy, xx = np.mgrid[0:32, 0:32] / 31.0 - 0.5
    ok = c > 120
    X = np.stack([np.ones_like(xx), xx, yy, xx * xx, yy * yy, xx * yy], -1)
    coef = [np.linalg.lstsq(X[ok], m[..., k][ok], rcond=None)[0] for k in range(3)]
    gy, gx = np.mgrid[0:S, 0:S] / (S - 1.0) - 0.5
    G = np.stack([np.ones_like(gx), gx, gy, gx * gx, gy * gy, gx * gy], -1)
    img = np.stack([G @ coef[k] for k in range(3)], -1)
    rng = np.random.default_rng(semente)
    img += rng.normal(0, 1.6, (S, S, 1))
    return img


def pousa(slug):
    box = Image.open(CAIXAS[slug]).convert("RGBA")
    box = box.crop(box.getbbox())
    esc = min(800 / box.width, 860 / box.height)
    box = box.resize((int(box.width * esc), int(box.height * esc)), Image.LANCZOS)
    x0, y0 = (S - box.width) // 2, 955 - box.height
    img = fundo()
    alfa = np.zeros((S, S), np.float32)
    alfa[y0:y0 + box.height, x0:x0 + box.width] = np.asarray(box)[..., 3] / 255.0
    # sombra difusa (luz de cima à esquerda) + sombra de contato no pé da caixa
    dif = np.roll(np.roll(alfa, 18, 0), 26, 1)
    dif = cv2.GaussianBlur(dif, (0, 0), 34) * 0.42
    cont = np.zeros((S, S), np.float32)
    cols = np.nonzero(alfa.max(0) > 0.5)[0]
    cv2.ellipse(cont, (int((cols[0] + cols[-1]) / 2), 952), (int((cols[-1] - cols[0]) / 2 * 1.02), 14), 0, 0, 360, 1, -1)
    cont = cv2.GaussianBlur(cont, (0, 0), 9) * 0.55
    sombra = np.clip(dif + cont, 0, 0.75)[..., None]
    img = img * (1 - sombra) + np.array([95, 38, 10]) * sombra
    # luz quente do estúdio sobre a caixa (bem leve, para "sentar" no ambiente)
    rgb = np.asarray(box)[..., :3].astype(np.float32)
    rgb = rgb * 0.96 + np.array([255, 170, 110]) * 0.04
    a = alfa[y0:y0 + box.height, x0:x0 + box.width, None]
    reg = img[y0:y0 + box.height, x0:x0 + box.width]
    img[y0:y0 + box.height, x0:x0 + box.width] = reg * (1 - a) + rgb * a
    return Image.fromarray(np.clip(img, 0, 255).astype(np.uint8))


def main():
    os.makedirs(os.path.join(OUT, "novas"), exist_ok=True)
    if not os.path.exists(f"{OF}/manopla.png"):
        recorta_branco(f"{OF}/manopla.jpg", f"{OF}/manopla.png")
    ims = []
    for slug in CAIXAS:
        im = pousa(slug)
        im.save(os.path.join(OUT, "novas", f"{slug}.jpg"), quality=94)
        ims.append(im)
    t = 300
    folha = Image.new("RGB", (5 * t, 3 * t), "white")
    for i, im in enumerate(ims):
        folha.paste(im.resize((t, t)), (i % 5 * t, i // 5 * t))
    folha.save(os.path.join(OUT, "novas_folha.jpg"))
    print(len(ims), "fotos em", os.path.join(OUT, "novas"))


if __name__ == "__main__":
    main()
