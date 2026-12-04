#!/usr/bin/env python3
"""3 opções de layout pro carrossel do amigo secreto (fundo verde mantido): 1 FAIXA, 2 CARTÃO DE NATAL, 3 ENFEITE.
    /usr/bin/python3 amigo_opcoes.py      # out/amigo_opcoes.jpg"""
import os
import sys

from PIL import Image, ImageDraw, ImageFilter

sys.argv.append("--quadrado")
import amigo_secreto2 as AS  # noqa: E402
from amigo_secreto2 import E, W, H, MAR, PET, AMA, BR, VERM, A  # noqa: E402

ARQ, PERFIL, NOME, FICHA, FRASE = AS.JOGOS[2]
PERFIL1 = PERFIL.replace("\n", " ")
CREME = (255, 250, 238)
OURO = (214, 170, 60)


def brilho(img, cx, cy, r):
    m = Image.new("L", img.size, 0)
    ImageDraw.Draw(m).ellipse((cx - r, cy - r, cx + r, cy + r), fill=170)
    m = m.filter(ImageFilter.GaussianBlur(r * 0.35))
    img.alpha_composite(Image.composite(Image.new("RGBA", img.size, (255, 236, 160, 255)),
                                        Image.new("RGBA", img.size, (0, 0, 0, 0)), m))


def faixa(txt, w=980):
    """Faixa vermelha com pontas recortadas (fita de presente)."""
    h = 150
    im = Image.new("RGBA", (w + 20, h + 20), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    p = 60
    pts = [(0, 0), (w, 0), (w - p, h / 2), (w, h), (0, h), (p, h / 2)]
    d.polygon([(x + 12, y + 12) for x, y in pts], fill=MAR)
    d.polygon(pts, fill=VERM, outline=MAR, width=7)
    d.text((w / 2, 40), "PRA QUEM...", font=E.lilita(34), fill=AMA, anchor="mm")
    s = 56
    f = E.lilita(s)
    while d.textlength(txt, font=f) > w - 2 * p - 40:
        s -= 2
        f = E.lilita(s)
    d.text((w / 2, 98), txt, font=f, fill=BR, anchor="mm", stroke_width=3, stroke_fill=MAR)
    return im


def op1():
    img = AS.fundo()
    E.cola(img, faixa(PERFIL1.upper().replace("O AMIGO QUE ", "")), W / 2, 230, -2, 1, 1)
    brilho(img, W / 2, 590, 330)
    E.cola(img, E.jogo(os.path.join(A, ARQ), 470, 600), W / 2, 590, 3, 1, 1)
    E.cola(img, E.pilula(f"PRESENTE: {NOME}", 42, AMA, MAR, fonte_titulo=True), W / 2, 880, -1, 1, 1)
    E.cola(img, E.texto(FRASE, 30, BR, 800, larg_max=880), W / 2, 950, 0, 1, 1)
    E.cola(img, E.pilula(FICHA, 26, PET, BR), W / 2, 1015, 0, 1, 1)
    return img


def op2():
    img = AS.fundo()
    cw, ch = 860, 880
    card = Image.new("RGBA", (cw + 20, ch + 20), (0, 0, 0, 0))
    d = ImageDraw.Draw(card)
    d.rounded_rectangle((16, 16, cw + 16, ch + 16), 30, fill=MAR)
    d.rounded_rectangle((0, 0, cw, ch), 30, fill=CREME, outline=MAR, width=7)
    d.rounded_rectangle((22, 22, cw - 22, ch - 22), 20, outline=VERM, width=6)
    d.rounded_rectangle((34, 34, cw - 34, ch - 34), 16, outline=OURO, width=3)
    d.text((cw / 2, 92), "PRA QUEM...", font=E.lilita(36), fill=VERM, anchor="mm")
    for k, l in enumerate(PERFIL.split("\n")):
        d.text((cw / 2, 150 + k * 58), l, font=E.lilita(52), fill=MAR, anchor="mm")
    jg = E.jogo(os.path.join(A, ARQ), 420, 520)
    card.alpha_composite(jg, (int(cw / 2 - jg.width / 2), 250))
    d.text((cw / 2, 718), NOME, font=E.lilita(44), fill=PET, anchor="mm")
    d.text((cw / 2, 772), FICHA, font=E.fig(28, 800), fill=MAR, anchor="mm")
    E.cola(img, card, W / 2, 590, -2, 1, 1)
    return img


def op3():
    img = AS.fundo()
    jg = E.jogo(os.path.join(A, ARQ), 430, 520)
    cx, top = W / 2, 330
    d = ImageDraw.Draw(img)
    d.line((cx, 90, cx, top), fill=OURO, width=5)
    tampa = Image.new("RGBA", (120, 70), (0, 0, 0, 0))
    td = ImageDraw.Draw(tampa)
    td.ellipse((42, 0, 78, 30), outline=OURO, width=6)
    td.rounded_rectangle((8, 22, 112, 66), 10, fill=OURO, outline=MAR, width=4)
    brilho(img, cx, top + 250, 300)
    j = jg.rotate(-4, expand=True, resample=Image.BICUBIC)
    img.alpha_composite(j, (int(cx - j.width / 2), top + 40))
    img.alpha_composite(tampa, (int(cx - 60), top - 15))
    E.cola(img, E.titulo("PRA QUEM " + PERFIL.replace("o amigo que ", "").upper(), 62, AMA, larg_max=960), W / 2,
           215, -1, 1, 1)
    E.cola(img, E.pilula(f"PRESENTE: {NOME}", 42, VERM, BR, fonte_titulo=True), W / 2, 900, -1, 1, 1)
    E.cola(img, E.pilula(FICHA, 28, CREME, MAR), W / 2, 985, 1, 1, 1)
    return img


def main():
    ims = [op1(), op2(), op3()]
    sh = Image.new("RGB", (3 * 540 + 40, 600), "white")
    d = ImageDraw.Draw(sh)
    for k, im in enumerate(ims):
        sh.paste(im.convert("RGB").resize((540, 540)), (k * 560, 0))
        d.text((k * 560 + 270, 572), f"OPÇÃO {k + 1}: " + ("FAIXA", "CARTÃO DE NATAL", "ENFEITE PENDURADO")[k],
               font=E.lilita(30), fill=MAR, anchor="mm")
    out = os.path.join(AS.ROOT, "out", "amigo_opcoes.jpg")
    sh.save(out, quality=90)
    print(out)


if __name__ == "__main__":
    main()
