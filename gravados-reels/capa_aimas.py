"""Capa do Reels "AI, MAS…" (Erik, dez/2026).

Quadro do bruto com ele fazendo a cara de "chato" (ombros pra cima), do peito pra cima, balão de fala "AI, MAS…"
saindo dele, pílula "TODA DESCULPA TEM UM JOGO!" e os 4 jogos do vídeo (fotos do site) em leque no pé.
Tudo importante dentro de y 285–1635 (grade do perfil).

    python3 capa_aimas.py      # out/capa_aimas_{A,B}.png
"""
import os
import subprocess
import sys

import imageio_ffmpeg
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter

ROOT = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(ROOT)
sys.path.insert(0, os.path.join(REPO, "assinatura-reels"))
import estilo as E  # noqa: E402

W, H = 1080, 1920
OUT = os.path.join(ROOT, "out")
A = os.path.join(ROOT, "assets", "aimas")
# (bruto, tempo, zoom, centro x, topo y no bruto)
QUADROS = {"A": ("094520", 140.4, 1.25, 560, 120), "B": ("094520", 3.6, 1.25, 560, 90)}
JOGOS = ["telma", "hitster", "dead-by-daylight-the-board-game", "say-my-name"]


def quadro(bruto, t):
    o = os.path.join(OUT, f"_capa_aimas_{bruto}_{t}.png")
    if not os.path.exists(o):
        subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(), "-y", "-loglevel", "error", "-ss", str(t), "-i",
                        os.path.join(ROOT, "brutos", "dez13", f"{bruto}.mp4"), "-frames:v", "1", o], check=True)
    return Image.open(o).convert("RGB")


def fundo(bruto, t, z, cx, topo):
    im = quadro(bruto, t)
    w, h = W / z, H / z
    x0 = min(max(0, cx - w / 2), im.width - w)
    im = im.crop((int(x0), int(topo), int(x0 + w), int(topo + h)))
    if im.size != (W, H):
        im = im.resize((W, H), Image.LANCZOS)
    im = ImageEnhance.Contrast(im).enhance(1.04)
    im = im.filter(ImageFilter.UnsharpMask(1.6, 35, 3)).convert("RGBA")
    # escurece o pé pra destacar o texto
    g = Image.new("L", (1, H))
    for y in range(H):
        g.putpixel((0, y), int(max(0, min(1, (y - 900) / 700)) ** 1.3 * 200))
    sombra = Image.new("RGBA", (W, H), (30, 16, 6, 255))
    sombra.putalpha(g.resize((W, H)))
    im.alpha_composite(sombra)
    return im


def balao(txt, s=190):
    t = E.titulo(txt, s, E.MARROM, E.BRANCO, sw=0, sombra=0)
    bw, bh = t.width + 120, t.height + 70
    im = Image.new("RGBA", (bw + 30, bh + 140), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    rabo = [(bw * 0.62, 10), (bw * 0.80, 150), (bw * 0.47, 120)]
    for dx, cor in ((16, E.MARROM), (0, None)):
        r = [(x + dx, y + dx) for x, y in rabo]
        d.polygon(r, fill=E.MARROM if cor else E.BRANCO, outline=E.MARROM, width=9)
        d.rounded_rectangle((dx, 130 + dx, bw + dx, 130 + bh + dx), radius=bh // 2,
                            fill=E.MARROM if cor else E.BRANCO, outline=E.MARROM, width=9)
    d.polygon([(bw * 0.60, 140), (bw * 0.79, 145), (bw * 0.50, 135)], fill=E.BRANCO)
    im.alpha_composite(t, (int(bw / 2 - t.width / 2), int(130 + bh / 2 - t.height / 2)))
    return im


def capa(k):
    img = fundo(*QUADROS[k])
    b = balao("AI, MAS…", 150)
    E.cola(img, b, W / 2 - 20, 1075, rot=3)
    p = E.pilula("TODA DESCULPA TEM UM JOGO!", 50, E.AMARELO, E.MARROM, fonte_titulo=True)
    E.cola(img, p, W / 2, 1390, rot=-2)
    for i, j in enumerate(JOGOS):
        c = Image.open(os.path.join(A, j + ".jpg")).convert("RGB")
        c.thumbnail((210, 210))
        cart = E.bloco(c.width + 16, c.height + 16, E.BRANCO, raio=14, ow=5, sombra=7)
        cart.paste(c, (8, 8))
        E.cola(img, cart, 225 + i * 210, 1562, rot=(-8, 4, -4, 8)[i])
    E.cola(img, E.logo(190), W - 130, 370, rot=4)
    return img


def balao_lado(txt, s=120):
    """Balão com o rabinho saindo pela ESQUERDA (aponta pra boca dele)."""
    t = E.titulo(txt, s, E.MARROM, E.BRANCO, sw=0, sombra=0)
    bw, bh = t.width + 110, t.height + 80
    R = 70
    im = Image.new("RGBA", (R + bw + 30, bh + 30), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    for dx, sombra in ((14, True), (0, False)):
        cor = E.MARROM if sombra else E.BRANCO
        d.polygon([(dx, bh * 0.70 + dx), (R + 40 + dx, bh * 0.40 + dx), (R + 50 + dx, bh * 0.78 + dx)],
                  fill=cor, outline=E.MARROM, width=9)
        d.rounded_rectangle((R + dx, dx, R + bw + dx, bh + dx), radius=70, fill=cor, outline=E.MARROM, width=9)
    d.polygon([(R - 4, bh * 0.43), (R + 30, bh * 0.42), (R + 36, bh * 0.75), (R - 4, bh * 0.72)], fill=E.BRANCO)
    im.alpha_composite(t, (int(R + bw / 2 - t.width / 2), int(bh / 2 - t.height / 2)))
    return im


def capa_maos():
    """Quadro 2 da folha (094520, mãos abertas; 4,8 s = o mais nítido perto de 4,7): SEM ampliar o quadro (zoom 1,
    pixel original) e caixas RECORTADAS em alta (fotos do site de 1024 px → assets/capa_aimas/) entre as mãos."""
    img = fundo("094520", 4.8, 1.0, 540, 0)
    E.cola(img, balao_lado("AI,\nMAS…", 82), 858, 770, rot=-4)
    cx, cy = 470, 1235
    caixas = ["telma", "hitster", "dbd", "say-my-name"]
    for i, j in enumerate(caixas):
        cx_i = cx + (i - 1.5) * 175
        E.cola(img, E.jogo(os.path.join(ROOT, "assets", "capa_aimas", j + ".png"), 300, larg=260),
               cx_i, cy + abs(i - 1.5) * 18, rot=(10, 4, -4, -10)[i])
    p = E.pilula("TODA DESCULPA TEM UM JOGO!", 52, E.AMARELO, E.MARROM, fonte_titulo=True)
    E.cola(img, p, W / 2, 1500, rot=-2)
    E.cola(img, E.logo(190), 150, 375, rot=-4)
    return img


def main():
    capa_maos().convert("RGB").save(os.path.join(OUT, "capa_aimas_maos.png"))
    for k in QUADROS:
        capa(k).convert("RGB").save(os.path.join(OUT, f"capa_aimas_{k}.png"))
    print("ok")


if __name__ == "__main__":
    main()
