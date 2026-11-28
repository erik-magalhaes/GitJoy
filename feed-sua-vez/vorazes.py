#!/usr/bin/env python3
"""Carrossel "SE VOCÊ AMA JOGOS VORAZES..." (28/nov/2026, com o filme novo em alta). Sem nenhuma imagem/logo do filme:
só o tema. Conceito A ARENA: fundo carvão com brasas subindo, emblema circular dourado com flecha (genérico, não é o
tordo), cada jogo é um "DISTRITO" com a caixa iluminada como num pedestal da arena, letreiro em Cinzel dourado.

Jogos (lista mandada em 27/nov): King of Tokyo (a arena), Survive the Island (sobreviver), The Resistance (a rebelião),
Coup (o jogo da Capital), Unmatched: Robin Hood vs. Pé-Grande (o arqueiro), Mascarade (o jogo de aparências).
Fichas do site (`comum/dados/acervo_site.json`). 8 telas 1080x1350 + stories.

    /usr/bin/python3 vorazes.py       # out/vorazes/01..08.png + stories/ + previa.jpg
"""
import json
import math
import os
import random
import sys

from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(ROOT)
sys.path.insert(0, os.path.join(REPO, "assinatura-reels"))
import estilo as E  # noqa: E402

AC = os.path.join(REPO, "hobby-reels", "assets", "acervo")
OUT = os.path.join(ROOT, "out", "vorazes")
W, H = 1080, 1350
OURO = (226, 182, 92)
OURO2 = (255, 222, 150)
CARVAO = (22, 20, 22)
BRASA = (232, 96, 34)
CREME = (244, 236, 220)
CINZEL = os.path.join(REPO, "halloween-reels", "assets", "fonts", "Cinzel.ttf")
SITE = json.load(open(os.path.join(REPO, "comum", "dados", "acervo_site.json")))

JOGOS = [  # (caixa, chave no site, personagem, tema, motivo)
    ("king_of_tokyo.png", "King of Tokyo", "CATO", "A ARENA",
     "Força bruta, todo mundo contra todo mundo, e só o último de pé vence."),
    ("survive_the_island.png", "Survive The Island", "FINNICK", "A ILHA",
     "Ilha, mar, monstros marinhos e salvar os seus no meio do caos."),
    ("the_resistance.png", "The Resistance", "PRESIDENTE COIN", "A REBELIÃO",
     "Rebeldes contra a Capital... e nem todo aliado é confiável."),
    ("coup_inquisition.png", "Coup: Inquisition", "PRESIDENTE SNOW", "A CAPITAL",
     "Poder, blefe e manipulação pra tirar os rivais do caminho."),
    ("unmatched_robin_hood_vs_bigfoot.png", "Unmatched: Robin Hood vs. Bigfoot", "KATNISS", "O ARCO E FLECHA",
     "Arco, flecha e mira certeira num duelo 1x1."),
    ("mascarade_second_edition.png", "Mascarade (Second Edition)", "EFFIE TRINKET", "AS APARÊNCIAS",
     "Tudo é aparência: finja bem e conquiste o público."),
]
NOME_TELA = {"Coup: Inquisition": "Coup", "Unmatched: Robin Hood vs. Bigfoot": "Unmatched: Robin Hood vs. Pé-Grande",
             "Mascarade (Second Edition)": "Mascarade", "Survive The Island": "Survive the Island"}


def cinzel(s, peso=700):
    f = ImageFont.truetype(CINZEL, s)
    try:
        f.set_variation_by_axes([peso])
    except Exception:
        pass
    return f


def pinheiros(img, h, y_base, alt, cor, seed, n=14):
    rnd = random.Random(seed)
    d = ImageDraw.Draw(img)
    x = -60
    while x < W + 60:
        a = alt * rnd.uniform(0.6, 1.15)
        w = a * rnd.uniform(0.28, 0.38)
        yb = y_base + rnd.uniform(-20, 20)
        for k in range(6):  # camadas de galhos
            yy = yb - a * k / 6
            ww = w * (1 - k / 6.5)
            d.polygon([(x - ww, yy), (x + ww, yy), (x, yy - a / 4)], fill=cor)
        d.rectangle((x - w * 0.06, yb, x + w * 0.06, h), fill=cor)
        x += W / n * rnd.uniform(0.6, 1.3)


def fundo(h=H, seed=1):
    """A ARENA: céu escuro, floresta em 3 camadas com névoa, cúpula de força hexagonal e fogo subindo do chão."""
    rnd = random.Random(seed)
    img = Image.new("RGBA", (W, h), (16, 18, 22, 255))
    g = Image.new("L", (1, h))
    for y in range(h):
        g.putpixel((0, y), int(255 * (y / h) ** 1.6))
    img = Image.composite(Image.new("RGBA", (W, h), (52, 30, 24, 255)), img, g.resize((W, h)))
    # cúpula de força: hexágonos finos
    hexa = Image.new("RGBA", (W, h), (0, 0, 0, 0))
    hd = ImageDraw.Draw(hexa)
    r = 46
    for j in range(-1, int(h / (r * 1.5)) + 2):
        for i in range(-1, int(W / (r * 1.732)) + 2):
            cx = i * r * 1.732 + (r * 0.866 if j % 2 else 0)
            cy = j * r * 1.5
            pts = [(cx + r * math.cos(math.radians(60 * k + 30)), cy + r * math.sin(math.radians(60 * k + 30)))
                   for k in range(6)]
            hd.line(pts + [pts[0]], fill=(140, 190, 210, int(34 * max(0, 1 - cy / (h * 0.75)))), width=2)
    img.alpha_composite(hexa)
    pinheiros(img, h, h * 0.62, h * 0.32, (30, 34, 34), seed)
    nev = Image.new("RGBA", (W, h), (0, 0, 0, 0))
    ImageDraw.Draw(nev).rectangle((0, h * 0.55, W, h * 0.7), fill=(120, 110, 100, 60))
    img.alpha_composite(nev.filter(ImageFilter.GaussianBlur(40)))
    pinheiros(img, h, h * 0.74, h * 0.42, (18, 20, 20), seed + 1, 10)
    pinheiros(img, h, h * 0.9, h * 0.55, (8, 9, 10), seed + 2, 7)
    # fogo no pé da tela
    fogo = Image.new("RGBA", (W, h), (0, 0, 0, 0))
    fd = ImageDraw.Draw(fogo)
    for _ in range(70):
        x = rnd.uniform(-40, W + 40)
        a_ = rnd.uniform(80, 260)
        w = rnd.uniform(30, 70)
        c = rnd.choice([(232, 96, 34), (250, 150, 40), (200, 50, 20)])
        fd.polygon([(x - w, h + 10), (x + w, h + 10), (x + rnd.uniform(-20, 20), h - a_)], fill=c + (150,))
    img.alpha_composite(fogo.filter(ImageFilter.GaussianBlur(14)))
    br = Image.new("RGBA", (W, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(br)
    for _ in range(170):  # brasas subindo
        x, y, rr = rnd.uniform(0, W), rnd.uniform(0, h), rnd.uniform(1.5, 5)
        al = int(rnd.uniform(80, 240) * (y / h) ** 0.7)
        d.ellipse((x - rr, y - rr, x + rr, y + rr), fill=BRASA + (al,))
    img.alpha_composite(br.filter(ImageFilter.GaussianBlur(1.2)))
    return img


def tordo(w, forca=1.0):
    """Logo do tordo em chamas (imagem que ele mandou, fundo preto): o preto vira transparente (modo 'tela')."""
    im = Image.open(os.path.join(ROOT, "assets", "vorazes", "tordo.jpg")).convert("RGB").crop((150, 0, 660, 381))
    im = im.resize((w, int(im.height * w / im.width)), Image.LANCZOS)
    a = im.convert("L").point(lambda v: min(255, int(max(0, v - 12) * 1.6 * forca)))
    a = a.filter(ImageFilter.GaussianBlur(0.6))
    out = im.convert("RGBA")
    out.putalpha(a)
    return out


def emblema(r=90):
    """Broche dourado redondo com um pássaro em voo (desenho próprio, não é o logo do filme)."""
    k = 3
    R = r * k
    S = int(R * 2.5)
    im = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    c = S / 2
    d.ellipse((c - R, c - R, c + R, c + R), outline=OURO, width=int(R * 0.1))
    d.ellipse((c - R * 0.8, c - R * 0.8, c + R * 0.8, c + R * 0.8), outline=OURO, width=int(R * 0.035))
    # pássaro em voo: corpo, asas abertas para cima, cauda bifurcada
    u = R * 0.62
    corpo = [(c - u * 0.55, c + u * 0.05), (c - u * 0.2, c - u * 0.08), (c + u * 0.3, c - u * 0.02),
             (c + u * 0.55, c + u * 0.08), (c + u * 0.3, c + u * 0.16), (c - u * 0.25, c + u * 0.16)]
    d.polygon(corpo, fill=OURO2)
    for lado in (-1, 1):
        asa = [(c - u * 0.05, c - u * 0.02), (c + lado * u * 0.25 - u * 0.1, c - u * 0.75),
               (c + lado * u * 0.65 - u * 0.05, c - u * 0.95), (c + lado * u * 0.45, c - u * 0.55),
               (c + lado * u * 0.2 + u * 0.1, c - u * 0.05)]
        d.polygon(asa, fill=OURO2)
    d.polygon([(c - u * 0.5, c + u * 0.05), (c - u * 1.0, c - u * 0.12), (c - u * 0.78, c + u * 0.1),
               (c - u * 1.0, c + u * 0.32), (c - u * 0.5, c + u * 0.14)], fill=OURO2)
    d.polygon([(c + u * 0.55, c + u * 0.04), (c + u * 0.78, c + u * 0.1), (c + u * 0.55, c + u * 0.13)], fill=OURO)
    sh = Image.new("RGBA", im.size, (0, 0, 0, 0))
    sh.putalpha(im.getchannel("A").filter(ImageFilter.GaussianBlur(R * 0.08)))
    out = Image.new("RGBA", im.size, (0, 0, 0, 0))
    out.alpha_composite(Image.composite(Image.new("RGBA", im.size, BRASA + (200,)), sh, sh.getchannel("A")))
    out.alpha_composite(im)
    return out.resize((S // k, S // k), Image.LANCZOS)


def texto_ouro(txt, s, larg=1000, cor=OURO2):
    f = cinzel(s)
    d0 = ImageDraw.Draw(Image.new("L", (1, 1)))
    while d0.textlength(txt.split("\n")[0], font=f) > larg and s > 20:
        s -= 2
        f = cinzel(s)
    l, t, r, b = d0.multiline_textbbox((0, 0), txt, font=f, align="center", spacing=int(s * 0.15))
    im = Image.new("RGBA", (int(r - l + 60), int(b - t + 60)), (0, 0, 0, 0))
    gl = Image.new("RGBA", im.size, (0, 0, 0, 0))
    ImageDraw.Draw(gl).multiline_text((30 - l, 30 - t), txt, font=f, fill=BRASA + (160,), align="center",
                                      spacing=int(s * 0.15))
    im.alpha_composite(gl.filter(ImageFilter.GaussianBlur(12)))
    ImageDraw.Draw(im).multiline_text((30 - l, 30 - t), txt, font=f, fill=cor, align="center", spacing=int(s * 0.15),
                                      stroke_width=2, stroke_fill=(90, 50, 20))
    return im


def centro(img, im, cx, cy):
    img.alpha_composite(im, (int(cx - im.width / 2), int(cy - im.height / 2)))


def pedestal(img, caixa, cx, cy, h=520):
    """Caixa iluminada de cima (facho) sobre um pedestal de pedra."""
    luz = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(luz).polygon([(cx - 70, 0), (cx + 70, 0), (cx + 330, cy + h * 0.6), (cx - 330, cy + h * 0.6)],
                                fill=(255, 220, 160, 50))
    img.alpha_composite(luz.filter(ImageFilter.GaussianBlur(30)))
    d = ImageDraw.Draw(img)
    py = cy + h * 0.47
    d.ellipse((cx - 310, py - 30, cx + 310, py + 60), fill=(40, 44, 48))
    d.ellipse((cx - 300, py - 55, cx + 300, py + 35), fill=(150, 156, 160), outline=(210, 216, 220), width=4)
    d.ellipse((cx - 230, py - 38, cx + 230, py + 18), outline=(100, 106, 110), width=3)
    gl = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(gl).ellipse((cx - 330, cy - h * 0.55, cx + 330, cy + h * 0.55), fill=BRASA + (70,))
    img.alpha_composite(gl.filter(ImageFilter.GaussianBlur(70)))
    cxim = E.jogo(caixa, h, int(h * 1.1))
    centro(img, cxim, cx, cy)


def tela_jogo(k):
    arq, chave, pers, tema, frase = JOGOS[k]
    img = fundo(seed=k + 3)
    centro(img, texto_ouro("SE VOCÊ É TIME", 38, cor=OURO), W / 2, 85)
    centro(img, texto_ouro(pers, 92, larg=980), W / 2, 180)
    pl = E.pilula(tema, 36, (150, 30, 24), CREME, fonte_titulo=True)
    centro(img, pl, W / 2, 285)
    centro(img, tordo(900, 0.35), W / 2, 600)
    pedestal(img, os.path.join(AC, arq), W / 2, 620, 450)
    nome = NOME_TELA.get(chave, chave)
    d = ImageDraw.Draw(img)
    f = E.lilita(64)
    while d.textlength(nome, font=f) > 980:
        f = E.lilita(f.size - 2)
    d.text((W / 2, 945), nome, font=f, fill=CREME, anchor="mm", stroke_width=4, stroke_fill=(40, 20, 10))
    tx = E.texto(frase, 38, CREME, 700, larg_max=900)
    centro(img, tx, W / 2, 1040)
    s = SITE[chave]
    a_, b_ = s['jogadores'].split('–')
    jog = f"{a_} jogadores" if a_ == b_ else f"{a_} a {b_} jogadores"
    ficha = f"{jog}  ·  {s['tempo'].replace('min', ' min')}"
    pl = E.pilula(ficha, 34, OURO, (40, 20, 10), fonte_titulo=True)
    centro(img, pl, W / 2, 1165)
    centro(img, E.logo(150), W - 110, H - 75)
    return img.convert("RGB")


def capa():
    img = fundo(seed=1)
    centro(img, tordo(560), W / 2, 215)
    centro(img, texto_ouro("SE VOCÊ AMA\nJOGOS VORAZES...", 84), W / 2, 500)
    lq = E.leque([os.path.join(AC, j[0]) for j in JOGOS], 330, passo=0.55)
    if lq.width > W - 40:
        lq = lq.resize((W - 40, int(lq.height * (W - 40) / lq.width)), Image.LANCZOS)
    gl = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(gl).ellipse((60, 600, W - 60, 1100), fill=BRASA + (60,))
    img.alpha_composite(gl.filter(ImageFilter.GaussianBlur(80)))
    centro(img, lq, W / 2, 880)
    centro(img, texto_ouro("...VAI CURTIR ESSES\nJOGOS DE TABULEIRO", 58, cor=OURO), W / 2, 1180)
    pl = E.pilula("ARRASTA PRO LADO", 30, OURO, (40, 20, 10), fonte_titulo=True)
    centro(img, pl, W / 2, 1290)
    return img.convert("RGB")


def final():
    img = fundo(seed=9)
    centro(img, tordo(440), W / 2, 175)
    centro(img, texto_ouro("QUE COMECEM\nOS JOGOS!", 104), W / 2, 450)
    tx = E.texto("Todos esses estão no acervo da Sua Vez.\nAluga e chama a galera pra arena!", 40, CREME, 800,
                 larg_max=940)
    centro(img, tx, W / 2, 650)
    for i, txt in enumerate(("Retire em Mauá ou receba em casa", "Reserve pelo link na bio")):
        pl = E.pilula(txt, 40, OURO if i else CREME, (40, 20, 10), fonte_titulo=True)
        centro(img, pl, W / 2, 775 + i * 92)
    centro(img, texto_ouro("Comenta: de qual time você é?", 44, cor=OURO), W / 2, 1000)
    tx2 = E.texto("E que a sorte esteja sempre a seu favor.", 34, CREME, 700, larg_max=900)
    centro(img, tx2, W / 2, 1075)
    centro(img, E.logo(230), W / 2, 1210)
    return img.convert("RGB")


def story_de(tela, ultima=False):
    st = fundo(1920, seed=21)
    st.alpha_composite(tela.convert("RGBA"), (0, 285))
    if ultima:
        pl = E.pilula("reserve aqui:", 40, OURO, (40, 20, 10), fonte_titulo=True)
        centro(st, pl, W / 2, 1700)
    return st.convert("RGB")


def main():
    os.makedirs(os.path.join(OUT, "stories"), exist_ok=True)
    telas = [capa()] + [tela_jogo(k) for k in range(len(JOGOS))] + [final()]
    for i, t in enumerate(telas, 1):
        t.save(os.path.join(OUT, f"{i:02d}.png"))
        story_de(t, i == len(telas)).save(os.path.join(OUT, "stories", f"story_{i:02d}.png"))
    sh = Image.new("RGB", (4 * 400, 2 * 500), "white")
    for i, t in enumerate(telas):
        sh.paste(t.resize((400, 500)), ((i % 4) * 400, (i // 4) * 500))
    sh.save(os.path.join(OUT, "previa.jpg"), quality=85)
    print("ok")


if __name__ == "__main__":
    main()
