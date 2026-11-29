#!/usr/bin/env python3
"""Capa / abertura do ASMR do Flamecraft (29/nov/2026, pedido dela): quadro parado da caixa (bruto 188,3 s, com o mesmo
zoom do vídeo) + "ASMR" e "arrumando o FLAMECRAFT", identidade da Jéssica (Lilita One + Figtree, contorno marrom,
sombra sólida). Tudo dentro de y 285–1635 (grade do perfil). Também entra como 1,5 s parado no começo do vídeo.

    python3 capa.py      # out/capa_asmr.png
"""
import os
import subprocess as sp

from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.abspath(__file__))
FONTES = os.path.join(ROOT, "..", "assinatura-reels", "assets", "fonts")
MARROM, AMARELO, BRANCO, LARANJA = (63, 36, 18), (255, 199, 31), (250, 250, 250), (244, 136, 37)


def fonte(nome, tam):
    return ImageFont.truetype(os.path.join(FONTES, nome), tam)


def texto(txt, f, cor, contorno=10, sombra=10):
    l, t, r, b = f.getbbox(txt, stroke_width=contorno)
    im = Image.new("RGBA", (r - l + sombra + 4, b - t + sombra + 4), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.text((-l + sombra, -t + sombra), txt, font=f, fill=MARROM, stroke_width=contorno, stroke_fill=MARROM)
    d.text((-l, -t), txt, font=f, fill=cor, stroke_width=contorno, stroke_fill=MARROM)
    return im


def cola(img, im, cx, cy, giro=0):
    if giro:
        im = im.rotate(giro, expand=True, resample=Image.BICUBIC)
    img.alpha_composite(im, (int(cx - im.width / 2), int(cy - im.height / 2)))


def placa(w, h, cor=BRANCO, raio=36, borda=8, sombra=12):
    im = Image.new("RGBA", (w + sombra, h + sombra), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((sombra, sombra, w + sombra - 1, h + sombra - 1), raio, fill=MARROM)
    d.rounded_rectangle((0, 0, w - 1, h - 1), raio, fill=cor, outline=MARROM, width=borda)
    return im


def capa():
    q = os.path.join(ROOT, "out", "capa_quadro.png")
    sp.run(["ffmpeg", "-v", "error", "-y", "-ss", "188.3", "-i", os.path.join(ROOT, "brutos", "asmr.mp4"),
            "-frames:v", "1", "-vf", "crop=916:1628:62:186,scale=1080:1920:flags=lanczos", q], check=True)
    img = Image.open(q).convert("RGBA")
    # ASMR grande no alto, sobre o roxo da mesa / canto da caixa
    cola(img, texto("ASMR", fonte("LilitaOne.ttf", 230), AMARELO, 14, 14), 330, 400, 5)
    # placa embaixo, sobre a mão
    p = placa(820, 300)
    d = ImageDraw.Draw(p)
    d.text((410, 92), "arrumando o", font=fonte("Figtree.ttf", 62), fill=MARROM, anchor="mm")
    p.alpha_composite(t := texto("FLAMECRAFT", fonte("LilitaOne.ttf", 118), LARANJA, 8, 8), (410 - t.width // 2, 140))
    cola(img, p, 540, 1460, -2)
    logo = Image.open(os.path.join(ROOT, "..", "hobby-reels", "assets", "logo_suavez.png")).convert("RGBA")
    logo = logo.resize((200, int(200 * logo.height / logo.width)), Image.LANCZOS)
    img.alpha_composite(logo, (1080 - 40 - logo.width, 300))
    return img.convert("RGB")


if __name__ == "__main__":
    out = os.path.join(ROOT, "out", "capa_asmr.png")
    capa().save(out)
    print(out)
