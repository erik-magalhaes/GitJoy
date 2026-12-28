"""Capa do Reels "PESSOA NOVA EM 2027" (Jéssica, 28/dez/2026). Frase dele: "mudando ou não de personalidade,
sempre tem um jogo pra você". Foto dela sorrindo e olhando pra câmera, confete dourado de Ano Novo no alto,
"PESSOA NOVA EM 2027?" + pílula com a frase e os 6 jogos do vídeo em leque. Tudo dentro de y 285–1635.

    /usr/bin/python3 capa_novo2027.py        # out/capa_novo2027_{1,2}.png
"""
import os
import random
import subprocess
import sys

import cv2
import imageio_ffmpeg
import numpy as np
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter

ROOT = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(ROOT)
sys.path.insert(0, os.path.join(REPO, "assinatura-reels"))
import estilo as E  # noqa: E402

W, H = 1080, 1920
OUT = os.path.join(ROOT, "out")
A = os.path.join(ROOT, "assets", "novo2027")
JOGOS = ["harmonies", "coup", "next-station-london", "throw-throw-burrito", "mao-de-vaca", "passaporte-mundo"]
OPCOES = {"1": ("064107", 15.7), "2": ("063338", 5.0), "11": ("064107", 17.0)}
OURO = (255, 199, 31)
PERMITE_AFASTAR = {}
AJUSTE = {"11": dict(largura=1, yrosto=905)}   # a 11 está colada na câmera: sem zoom, rosto mais alto


def quadro(src, t):
    o = os.path.join(OUT, f"_capa_novo2027_{src}_{t}.png")
    if not os.path.exists(o):
        subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(), "-y", "-loglevel", "error", "-ss", str(t), "-i",
                        os.path.join(ROOT, "brutos", "dez28", f"{src}.mp4"), "-frames:v", "1", o], check=True)
    return Image.open(o).convert("RGB")


def fundo(src, t, largura=330, yrosto=1010):
    im = quadro(src, t)
    a = np.asarray(im)[:, :, ::-1].copy()
    det = cv2.FaceDetectorYN.create(os.path.join(ROOT, "assets", "modelos", "yunet.onnx"), "", (a.shape[1], a.shape[0]), 0.6)
    _, fc = det.detect(a)
    x, y, w, h = max(fc, key=lambda q: q[2])[:4]
    z = largura / w if PERMITE_AFASTAR.get(src, False) else max(1.0, largura / w)
    # a foto inteira cabe só se z = 1; o que faltar em cima vira a própria parede (espelhada e desfocada)
    cx, cy = x + w / 2, y + h / 2
    big = im.resize((int(im.width * z), int(im.height * z)), Image.LANCZOS)
    ox = int(W / 2 - cx * z)
    oy = int(yrosto - cy * z)
    ox = min(0, max(W - big.width, ox))
    tela = im.resize((W, H), Image.LANCZOS).filter(ImageFilter.GaussianBlur(30))  # sobra = a própria foto desfocada
    if oy > 0:
        topo = big.crop((0, 0, big.width, oy)).transpose(Image.FLIP_TOP_BOTTOM).filter(ImageFilter.GaussianBlur(18))
        tela.paste(topo, (ox, 0))
    tela.paste(big, (ox, oy))
    tela = ImageEnhance.Contrast(tela).enhance(1.04)
    tela = tela.filter(ImageFilter.UnsharpMask(1.4, 35, 3)).convert("RGBA")
    yy = np.arange(H)[:, None]
    # céu de Ano Novo: azul-noite no alto, sumindo antes do rosto; e pé escuro pros jogos
    g = np.clip((680 - yy) / 520, 0, 1) ** 1.1 * 235
    noite = Image.new("RGBA", (W, H), (18, 30, 70, 255))
    noite.putalpha(Image.fromarray(np.repeat(g, W, 1).astype(np.uint8)))
    tela.alpha_composite(noite)
    g = np.clip((yy - 1300) / 450, 0, 1) ** 1.2 * 200
    pe = Image.new("RGBA", (W, H), (18, 30, 70, 255))
    pe.putalpha(Image.fromarray(np.repeat(g, W, 1).astype(np.uint8)))
    tela.alpha_composite(pe)
    confete(tela)
    return tela


def confete(img):
    r = random.Random(2027)
    d = ImageDraw.Draw(img)
    cores = [OURO, (255, 236, 160), (250, 250, 250), (244, 136, 37), (28, 124, 150)]
    for _ in range(140):
        x = r.uniform(0, W)
        y = r.uniform(0, 700) if r.random() < 0.8 else r.uniform(1400, H)
        if 300 < x < 780 and 760 < y < 1250:
            continue
        c = r.choice(cores)
        if r.random() < 0.5:
            s = r.uniform(5, 11)
            d.ellipse((x - s, y - s, x + s, y + s), fill=c)
        else:
            s, a = r.uniform(8, 18), r.uniform(0, 3.14)
            dx, dy = np.cos(a) * s, np.sin(a) * s
            d.line((x - dx, y - dy, x + dx, y + dy), fill=c, width=7)
    # estrelinhas de brilho
    for _ in range(14):
        x, y, s = r.uniform(40, W - 40), r.uniform(40, 650), r.uniform(14, 26)
        d.polygon([(x, y - s), (x + s * .25, y - s * .25), (x + s, y), (x + s * .25, y + s * .25),
                   (x, y + s), (x - s * .25, y + s * .25), (x - s, y), (x - s * .25, y - s * .25)], fill=(255, 240, 190))


def capa(src, t, **kw):
    img = fundo(src, t, **kw)
    t1 = E.titulo("PESSOA NOVA", 128, E.BRANCO, E.MARROM, sw=12, sombra=10)
    E.cola(img, t1, W / 2, 400, rot=-3)
    t2 = E.titulo("EM 2027?", 150, OURO, E.MARROM, sw=12, sombra=10)
    E.cola(img, t2, W / 2, 560, rot=-3)
    p1 = E.pilula("MUDANDO OU NÃO DE PERSONALIDADE,", 40, E.BRANCO, E.MARROM, fonte_titulo=True)
    E.cola(img, p1, W / 2, 1265, rot=2)
    p2 = E.pilula("SEMPRE TEM UM JOGO PRA VOCÊ!", 48, (244, 136, 37), E.BRANCO, fonte_titulo=True)
    E.cola(img, p2, W / 2, 1345, rot=2)
    for i, j in enumerate(JOGOS):
        c = Image.open(os.path.join(A, j + ".jpg")).convert("RGB")
        c.thumbnail((158, 158))
        cart = E.bloco(c.width + 14, c.height + 14, E.BRANCO, raio=12, ow=5, sombra=6)
        cart.paste(c, (7, 7))
        x = W / 2 + (i - 2.5) * 166
        E.cola(img, cart, x, 1500 + abs(i - 2.5) * 16, rot=(-11, -7, -3, 3, 7, 11)[i])
    E.cola(img, E.logo(160), W - 135, 140, rot=4)
    return img


def capa_texto():
    """sem foto: noite de Ano Novo, título enorme no centro e as 6 caixas em 2 fileiras."""
    yy, xx = np.mgrid[0:H, 0:W]
    d = np.sqrt(((xx - W / 2) / W) ** 2 + ((yy - H * 0.45) / H) ** 2)
    a = np.clip(1 - d * 1.6, 0, 1)[..., None]
    arr = (np.array([12, 20, 52]) * (1 - a) + np.array([40, 62, 130]) * a).astype(np.uint8)
    img = Image.fromarray(arr).convert("RGBA")
    confete(img)
    r = random.Random(7)
    dr = ImageDraw.Draw(img)
    for _ in range(120):                       # confete também no meio e embaixo
        x, y = r.uniform(0, W), r.uniform(700, H)
        c = r.choice([OURO, (250, 250, 250), (244, 136, 37), (64, 170, 200)])
        s_ = r.uniform(5, 10)
        dr.ellipse((x - s_, y - s_, x + s_, y + s_), fill=c)
    E.cola(img, E.titulo("PESSOA NOVA", 150, E.BRANCO, E.MARROM, sw=13, sombra=11), W / 2, 420, rot=-3)
    E.cola(img, E.titulo("EM 2027?", 190, OURO, E.MARROM, sw=14, sombra=12), W / 2, 610, rot=-3)
    E.cola(img, E.pilula("MUDANDO OU NÃO DE PERSONALIDADE,", 44, E.BRANCO, E.MARROM, fonte_titulo=True), W / 2, 800, rot=2)
    E.cola(img, E.pilula("SEMPRE TEM UM JOGO PRA VOCÊ!", 54, (244, 136, 37), E.BRANCO, fonte_titulo=True), W / 2, 890, rot=2)
    for i, j in enumerate(JOGOS):
        c = Image.open(os.path.join(A, j + ".jpg")).convert("RGB")
        c.thumbnail((270, 270))
        cart = E.bloco(c.width + 18, c.height + 18, E.BRANCO, raio=16, ow=6, sombra=8)
        cart.paste(c, (9, 9))
        x = W / 2 + (i % 3 - 1) * 315
        y = 1155 + (i // 3) * 315 + (25 if i % 3 == 1 else 0)
        E.cola(img, cart, x, y, rot=(-6, 3, 7, 5, -4, -7)[i])
    E.cola(img, E.logo(160), W - 135, 140, rot=4)
    return img


def main():
    if sys.argv[1:] == ["texto"]:
        capa_texto().convert("RGB").save(os.path.join(OUT, "capa_novo2027_texto.png"))
        print("ok")
        return
    os.makedirs(OUT, exist_ok=True)
    ks = sys.argv[1:] or list(OPCOES)
    for k in ks:
        capa(*OPCOES[k], **AJUSTE.get(k, {})).convert("RGB").save(os.path.join(OUT, f"capa_novo2027_{k}.png"))
    print("ok")


if __name__ == "__main__":
    main()
