"""Carrossel "QUE JOGO EU ALUGARIA PRO RÉVEILLON?" (30/dez/2026, ideia do Erik): um jogo por lugar da virada + o porquê.
Conceito CARTÃO-POSTAL DA VIRADA: noite azul com fogos dourados; cada tela é um postal creme (cena colorida com o
lugar, carimbo com a caixa do jogo, marca do correio "31 DEZ 2026" e os motivos escritos à mão em Caveat).
Praia = Hive (pedido dele: dá pra molhar). 1080x1350 + stories 1080x1920.

    /usr/bin/python3 reveillon_onde.py     # out/reveillon_onde/NN.png + stories/
"""
import math
import os
import random
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(ROOT)
sys.path.insert(0, os.path.join(REPO, "assinatura-reels"))
import estilo as E  # noqa: E402

W, H = 1080, 1350
OUT = os.path.join(ROOT, "out", "reveillon_onde")
AC = os.path.join(REPO, "hobby-reels", "assets", "acervo")
EMOJI = "/usr/share/fonts/truetype/noto/NotoColorEmoji.ttf"
CAVEAT = os.path.join(REPO, "tikal-reels", "assets", "fonts", "Caveat.ttf")
NOITE = (14, 20, 52)
OURO = (238, 196, 92)
CREME = (252, 246, 232)
TINTA = (30, 48, 110)
CARIMBO = (196, 42, 52)

TEMAS = {  # fundo de Ano Novo (o azul-noite já foi muito usado)
    "champanhe": dict(t1=(255, 255, 255), t2=E.PETROLEO, pil=(E.PETROLEO, (255, 255, 255)), mao=E.MARROM),
    "branco": dict(t1=E.PETROLEO, t2=(226, 168, 48), pil=(OURO, E.MARROM), mao=E.MARROM),
    "estrelas": dict(t1=(255, 255, 255), t2=E.AMARELO, pil=(E.AMARELO, E.MARROM), mao=E.MARROM),
    "mesa": dict(t1=E.PETROLEO, t2=(226, 168, 48), pil=(OURO, E.MARROM), mao=E.MARROM),
    "relogio": dict(t1=(255, 255, 255), t2=OURO, pil=(OURO, E.MARROM), mao=(255, 240, 220)),
    "calendario": dict(t1=(255, 255, 255), t2=E.AMARELO, pil=(E.AMARELO, E.MARROM), mao=E.MARROM),
    "confete": dict(t1=E.PETROLEO, t2=E.LARANJA, pil=(E.AMARELO, E.MARROM), mao=E.MARROM),
}
TEMA = os.environ.get("TEMA", "estrelas")
T = TEMAS[TEMA]
CONF = [(244, 136, 37), (28, 124, 150), (255, 199, 31), (255, 255, 255), (222, 64, 120), (120, 190, 90)]

LUGARES = [  # (emoji, "NA PRAIA", cor da cena, jogo, caixa, ficha, motivos)
    ("🏖️", "NA PRAIA", (255, 171, 64), "HIVE", "hive.png", "2 jogadores · 20 min",
     ["as peças são grossas e resistentes: dá pra molhar e tirar a areia",
      "não tem tabuleiro nem carta pro vento levar",
      "cabe na bolsa de praia"]),
    ("🏡", "NA CASA DA SOGRA", (233, 98, 120), "DIXIT: DISNEY", "dixit_disney_edition.png", "3 a 6 jogadores · 30 min",
     ["todo mundo conhece os personagens, da criança à sogra",
      "a regra se explica em 1 minuto",
      "ninguém sai brigado da mesa"]),
    ("🎉", "COM A GALERA", (126, 87, 194), "SAY MY NAME", "say_my_name.png", "4 a 12 jogadores",
     ["a turma inteira joga junto",
      "é risada do começo ao fim",
      "esquenta perfeito até a contagem regressiva"]),
    ("💑", "SÓ NÓS DOIS", E.PETROLEO, "SEA SALT & PAPER", "sea_salt_paper.png", "2 a 4 jogadores · 45 min",
     ["funciona muito bem só com 2",
      "partida rápida: dá pra jogar várias até a meia-noite",
      "cartas de origami lindas de ver"]),
    ("🌳", "NO SÍTIO SEM SINAL", (46, 140, 80), "CARTÓGRAFOS", "cartographers.png", "1 a 100 jogadores · 45 min",
     ["papel e lápis: todo mundo joga junto",
      "sem internet? sem problema",
      "cada um desenha o seu próprio mapa"]),
    ("🚗", "NA ESTRADA", (244, 136, 37), "PERFIL EXPRESS", "/roleta-reels/assets/perfil_express.png",
     "2 a 99 jogadores · 20 min",
     ["não precisa de mesa: alguém lê as dicas em voz alta",
      "todo mundo do carro joga junto",
      "caixinha que cabe no porta-luvas"]),
]


def caveat(s, peso=600):
    f = ImageFont.truetype(CAVEAT, s)
    try:
        f.set_variation_by_axes([peso])
    except Exception:
        pass
    return f


def emoji(ch, size):
    f = ImageFont.truetype(EMOJI, 109)
    im = Image.new("RGBA", (220, 220), (0, 0, 0, 0))
    ImageDraw.Draw(im).text((10, 10), ch, font=f, embedded_color=True)
    im = im.crop(im.getbbox())
    return im.resize((int(size), max(2, int(im.height * size / im.width))), Image.LANCZOS)


def caixa(nome, h):
    p = REPO + nome if nome.startswith("/") else os.path.join(AC, nome)
    im = Image.open(p).convert("RGBA")
    im = im.crop(im.getbbox())
    return im.resize((int(im.width * h / im.height), h), Image.LANCZOS)


def fogo(d, cx, cy, r, cor, rnd, n=22):
    for k in range(n):
        a = 2 * math.pi * k / n + rnd.uniform(-0.08, 0.08)
        r1 = r * rnd.uniform(0.85, 1.1)
        d.line((cx + math.cos(a) * r * 0.25, cy + math.sin(a) * r * 0.25, cx + math.cos(a) * r1, cy + math.sin(a) * r1),
               fill=cor, width=3)
        x, y = cx + math.cos(a) * r1, cy + math.sin(a) * r1
        d.ellipse((x - 4, y - 4, x + 4, y + 4), fill=cor)


def confete(d, w, h, rnd, n, livre=None):
    for _ in range(n):
        x, y = rnd.uniform(0, w), rnd.uniform(0, h)
        if livre and livre[0] < x < livre[2] and livre[1] < y < livre[3]:
            continue
        cor = rnd.choice(CONF)
        a, l, e = rnd.uniform(0, math.pi), rnd.uniform(14, 26), rnd.uniform(6, 10)
        ca, sa = math.cos(a), math.sin(a)
        pts = [(x + ca * dx - sa * dy, y + sa * dx + ca * dy) for dx, dy in ((-l / 2, -e / 2), (l / 2, -e / 2), (l / 2, e / 2), (-l / 2, e / 2))]
        d.polygon(pts, fill=cor + (255,))


def serpentina(d, x0, y0, ang, comp, cor, rnd):
    pts = []
    for i in range(160):
        t = i / 159
        r = 22 * (1 - 0.4 * t)
        fase = t * 9 * math.pi
        bx, by = x0 + math.cos(ang) * comp * t, y0 + math.sin(ang) * comp * t
        pts.append((bx + math.cos(fase) * r - math.sin(ang) * r * 0.6 * math.sin(fase),
                    by + math.sin(fase) * r * 0.5 + math.cos(ang) * r * 0.6 * math.sin(fase)))
    d.line(pts, fill=cor + (255,), width=7, joint="curve")


def sombra_de(im, desl=10, blur=8, al=110):
    sh = Image.new("RGBA", (im.width + 60, im.height + 60), (0, 0, 0, 0))
    m = Image.new("RGBA", im.size, (40, 25, 10, 0))
    m.putalpha(im.getchannel("A").point(lambda v: v * al // 255))
    sh.alpha_composite(m, (30 + desl, 30 + desl))
    sh = sh.filter(ImageFilter.GaussianBlur(blur))
    sh.alpha_composite(im, (30, 30))
    return sh


def fundo_mesa(w, h, rnd):
    """Mesa da ceia de réveillon vista de cima: toalha de linho branca, taças, uvas, espumante, relógio."""
    g = np.random.default_rng(rnd.randint(0, 999))
    y, x = np.mgrid[0:h, 0:w]
    lin = 246 + 4 * np.sin(x * 0.9) * np.sin(y * 0.9) + g.normal(0, 3, (h, w))
    base = np.stack([lin, lin - 3, lin - 9], -1)
    dd = np.sqrt(((x - w / 2) / w) ** 2 + ((y - h / 2) / h) ** 2)[..., None]
    base = base * (1 - 0.07 * np.clip(dd * 1.4, 0, 1))
    img = Image.fromarray(np.clip(base, 0, 255).astype("uint8")).convert("RGBA")
    d = ImageDraw.Draw(img)
    for yy in (h * 0.06, h * 0.94):  # caminho de mesa dourado
        d.rectangle((0, yy - 26, w, yy + 26), fill=(222, 182, 96))
        d.line((0, yy - 18, w, yy - 18), fill=(250, 226, 160), width=3)
        d.line((0, yy + 18, w, yy + 18), fill=(250, 226, 160), width=3)
    objs = [("🥂", 190, 70, 190, -12), ("🍇", 170, w - 90, 300, 18), ("🍾", 210, w - 80, h - 230, 25),
            ("🕛", 150, 80, h - 300, -8), ("🍇", 130, 60, 560, 30), ("🥂", 150, w - 70, 760, 10)]
    for ch, tam, cx, cy, rot in objs:
        e = emoji(ch, tam).rotate(rot, expand=True, resample=Image.BICUBIC)
        e = sombra_de(e)
        img.alpha_composite(e, (int(cx - e.width / 2), int(cy - e.height / 2)))
    for _ in range(40):  # brilhinhos dourados espalhados na toalha
        bx, by = rnd.uniform(0, w), rnd.uniform(0, h)
        r = rnd.uniform(3, 6)
        d.polygon([(bx, by - r * 2), (bx + r * 0.5, by), (bx, by + r * 2), (bx - r * 0.5, by)], fill=(214, 164, 60))
        d.polygon([(bx - r * 2, by), (bx, by + r * 0.5), (bx + r * 2, by), (bx, by - r * 0.5)], fill=(214, 164, 60))
    return img


def fundo_relogio(w, h, rnd):
    """Bordô com um relógio dourado gigante marcando quase meia-noite."""
    y, x = np.mgrid[0:h, 0:w]
    dd = np.sqrt(((x - w / 2) / w) ** 2 + ((y - h * 0.5) / h) ** 2)
    a = np.clip(1 - dd * 1.5, 0, 1)[..., None]
    base = np.array([70, 10, 26]) * (1 - a) + np.array([140, 30, 52]) * a
    img = Image.fromarray(base.astype("uint8")).convert("RGBA")
    rel = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(rel)
    cx, cy, R = w / 2, h * 0.5, min(w, h) * 0.62
    ouro = (226, 178, 80)
    d.ellipse((cx - R, cy - R, cx + R, cy + R), outline=ouro + (150,), width=16)
    d.ellipse((cx - R + 30, cy - R + 30, cx + R - 30, cy + R - 30), outline=ouro + (70,), width=4)
    for k in range(60):
        a_ = 2 * math.pi * k / 60
        r1 = R - 50 if k % 5 else R - 95
        d.line((cx + math.sin(a_) * r1, cy - math.cos(a_) * r1, cx + math.sin(a_) * (R - 40), cy - math.cos(a_) * (R - 40)),
               fill=ouro + (110 if k % 5 == 0 else 60,), width=10 if k % 5 == 0 else 4)
    for ang, comp, lar in ((-0.5 / 60 * 2 * math.pi * 5, R * 0.55, 22), (-1 / 60 * 2 * math.pi, R * 0.8, 12)):
        d.line((cx, cy, cx + math.sin(ang) * comp, cy - math.cos(ang) * comp), fill=ouro + (140,), width=lar)
    d.ellipse((cx - 26, cy - 26, cx + 26, cy + 26), fill=ouro + (130,))
    img.alpha_composite(rel)
    d = ImageDraw.Draw(img)
    for _ in range(int(w * h / 6000)):
        bx, by, r = rnd.uniform(0, w), rnd.uniform(0, h), rnd.choice((1.5, 2, 3))
        d.ellipse((bx - r, by - r, bx + r, by + r), fill=(255, 220, 160, rnd.choice((60, 120, 180))))
    return img


def fundo_calendario(w, h, rnd):
    """Folhinhas de calendário arrancadas (31 DEZ / 1 JAN) espalhadas numa mesa de madeira clara."""
    y, x = np.mgrid[0:h, 0:w]
    g = np.random.default_rng(rnd.randint(0, 999))
    veio = np.sin(y * 0.035 + np.sin(x * 0.004) * 6) * 10 + g.normal(0, 4, (h, w))
    base = np.stack([196 + veio, 150 + veio * 0.8, 104 + veio * 0.6], -1)
    img = Image.fromarray(np.clip(base, 0, 255).astype("uint8")).convert("RGBA")
    pos = [(70, 110), (w - 90, 120), (20, 560), (w - 20, 640), (w - 100, h - 110), (80, h - 90)]
    for i, (cx, cy) in enumerate(pos):
        dia, mes, cor = (("31", "DEZ", (200, 40, 50)), ("1", "JAN", E.PETROLEO))[i % 2]
        fw, fh = 230, 260
        f = Image.new("RGBA", (fw, fh), (252, 248, 238, 255))
        df = ImageDraw.Draw(f)
        df.rectangle((0, 0, fw, 64), fill=cor)
        for k in range(0, fw, 16):  # borda picotada de cima
            df.ellipse((k + 2, -6, k + 12, 6), fill=(0, 0, 0, 0))
        df.text((fw / 2, 34), mes, font=E.lilita(44), fill=(255, 255, 255), anchor="mm")
        df.text((fw / 2, 160), dia, font=E.lilita(130), fill=cor, anchor="mm")
        f = sombra_de(f.rotate(rnd.uniform(-25, 25), expand=True, resample=Image.BICUBIC), 8, 6, 120)
        img.alpha_composite(f, (int(cx - f.width / 2), int(cy - f.height / 2)))
    return img


def fundo(w, h, semente=1):
    y, x = np.mgrid[0:h, 0:w]
    rnd = random.Random(semente)
    if TEMA == "estrelas":  # imagem que ELE mandou (listras azul/creme com estrelas douradas, 9:16)
        im = Image.open(os.path.join(ROOT, "assets", "reveillon", "fundo_estrelas.jpg")).convert("RGBA")
        im = im.resize((1080, 1920), Image.LANCZOS)
        if h == 1920:
            return im
        return im.crop((0, 285, 1080, 285 + h))  # mesmo recorte que a tela ocupa no Story: emenda sem costura
    if TEMA == "mesa":
        return fundo_mesa(w, h, rnd)
    if TEMA == "relogio":
        return fundo_relogio(w, h, rnd)
    if TEMA == "calendario":
        return fundo_calendario(w, h, rnd)
    if TEMA == "branco":  # branco com fogos dourados, sem confete
        dd = np.sqrt(((x - w / 2) / w) ** 2 + ((y - h * 0.45) / h) ** 2)
        a = np.clip(1 - dd * 1.4, 0, 1)[..., None]
        base = np.array([246, 240, 228]) * (1 - a) + np.array([255, 253, 248]) * a
        img = Image.fromarray(base.astype("uint8")).convert("RGBA")
        luz = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        d = ImageDraw.Draw(luz)
        for cx, cy, r, c in ((120, 130, 120, (214, 160, 50)), (w - 130, 190, 150, (226, 176, 70)),
                             (w - 100, h - 140, 110, (214, 160, 50)), (100, h - 190, 100, (226, 176, 70)),
                             (w / 2 + 330, 60, 70, (236, 196, 110)), (w / 2 - 340, h - 50, 70, (236, 196, 110))):
            fogo(d, cx, cy, r, c + (230,), rnd, n=26)
        for _ in range(int(w * h / 9000)):
            bx, by, r = rnd.uniform(0, w), rnd.uniform(0, h), rnd.choice((1.5, 2, 2.5))
            d.ellipse((bx - r, by - r, bx + r, by + r), fill=(214, 164, 60, rnd.choice((90, 140, 200))))
        img.alpha_composite(luz.filter(ImageFilter.GaussianBlur(6)))
        img.alpha_composite(luz)
        return img
    if TEMA == "champanhe":
        dd = np.sqrt(((x - w / 2) / w) ** 2 + ((y - h * 0.42) / h) ** 2)
        a = np.clip(1 - dd * 1.5, 0, 1)[..., None]
        base = np.array([206, 142, 52]) * (1 - a) + np.array([252, 224, 150]) * a
    else:
        a = (y / h)[..., None]
        base = np.array([250, 244, 236]) * (1 - a) + np.array([236, 226, 246]) * a
    img = Image.fromarray(base.astype("uint8")).convert("RGBA")
    luz = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(luz)
    if TEMA == "champanhe":  # bolhas subindo
        for _ in range(int(w * h / 9000)):
            bx = rnd.uniform(0, w)
            by = rnd.uniform(0, h)
            r = rnd.choice((4, 6, 8, 11, 15)) * (0.5 + by / h)
            al = rnd.choice((70, 110, 160))
            d.ellipse((bx - r, by - r, bx + r, by + r), outline=(255, 250, 230, al), width=2)
            d.ellipse((bx - r * 0.5, by - r * 0.6, bx - r * 0.1, by - r * 0.2), fill=(255, 255, 255, al))
        for _ in range(int(w * h / 5000)):  # brilho
            bx, by, r = rnd.uniform(0, w), rnd.uniform(0, h), rnd.choice((1.5, 2, 3))
            d.ellipse((bx - r, by - r, bx + r, by + r), fill=(255, 250, 220, rnd.choice((90, 150, 220))))
    img.alpha_composite(luz.filter(ImageFilter.GaussianBlur(1)))
    fx = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(fx)
    for x0, y0, ang, comp in ((-20, 90, 0.35, 330), (w + 20, 160, math.pi - 0.4, 320),
                              (-20, h - 260, -0.3, 300), (w + 20, h - 200, math.pi + 0.35, 300)):
        serpentina(d, x0, y0, ang, comp, rnd.choice(CONF[:3] + CONF[4:5]), rnd)
    confete(d, w, h, rnd, int(w * h / 6500), livre=(150, 200, w - 150, h - 160))
    sombra = Image.new("RGBA", (w, h), E.MARROM + (0,))
    sombra.putalpha(fx.getchannel("A").point(lambda v: v * 70 // 255))
    img.alpha_composite(sombra, (4, 5))
    img.alpha_composite(fx)
    return img


def quebra(txt, f, larg, d):
    linhas, atual = [], ""
    for p in txt.split():
        t = (atual + " " + p).strip()
        if d.textlength(t, font=f) <= larg:
            atual = t
        else:
            linhas.append(atual)
            atual = p
    linhas.append(atual)
    return linhas


def marca_correio(d, cx, cy, r=78):
    cor = CARIMBO + (150,)
    d.ellipse((cx - r, cy - r, cx + r, cy + r), outline=cor, width=5)
    d.ellipse((cx - r + 14, cy - r + 14, cx + r - 14, cy + r - 14), outline=cor, width=3)
    d.text((cx, cy - 22), "31 DEZ", font=E.lilita(34), fill=cor, anchor="mm")
    d.text((cx, cy + 18), "2026", font=E.lilita(34), fill=cor, anchor="mm")
    for k in range(4):  # ondinhas do carimbo
        yy = cy - 30 + k * 20
        d.line([(cx + r + 6 + i * 6, yy + 5 * math.sin(i)) for i in range(18)], fill=cor, width=4)


def postal(lugar, w=900, h=1140):
    em, onde, cor, jogo, arq, ficha, motivos = lugar
    card = E.bloco(w, h, CREME, raio=28)
    d = ImageDraw.Draw(card)
    # cena colorida no alto
    ch = 400
    cena = Image.new("RGBA", (w - 56, ch), cor + (255,))
    dc = ImageDraw.Draw(cena)
    for k in range(0, w + ch, 46):  # listras suaves
        dc.line((k, 0, k - ch, ch), fill=tuple(min(255, v + 18) for v in cor) + (255,), width=18)
    e = emoji(em, 210)
    cena.alpha_composite(e, (60, (ch - e.height) // 2 - 10))
    m = Image.new("L", cena.size, 0)
    ImageDraw.Draw(m).rounded_rectangle((0, 0, cena.width - 1, ch - 1), 20, fill=255)
    card.paste(cena, (28, 28), m)
    d.rounded_rectangle((28, 28, w - 28, 28 + ch), 20, outline=E.MARROM, width=6)
    # "lembrança de..." + lugar
    d.text((310, 120), "réveillon...", font=caveat(58, 700), fill=(255, 255, 255), anchor="lm")
    t = E.titulo(onde, 64 if len(onde) < 14 else 50, (255, 255, 255), larg_max=w - 360)
    card.alpha_composite(t, (300, 160))
    # selo com a caixa (canto, saindo da cena)
    sw, sh = 340, 380
    selo = Image.new("RGBA", (sw, sh), (0, 0, 0, 0))
    ds = ImageDraw.Draw(selo)
    ds.rectangle((8, 8, sw - 8, sh - 8), fill=(255, 255, 255))
    for x in range(8, sw - 4, 22):  # picote
        for y in (8, sh - 8):
            ds.ellipse((x - 7, y - 7, x + 7, y + 7), fill=(0, 0, 0, 0))
    for y in range(8, sh - 4, 22):
        for x in (8, sw - 8):
            ds.ellipse((x - 7, y - 7, x + 7, y + 7), fill=(0, 0, 0, 0))
    cx = caixa(arq, 290)
    if cx.width > sw - 50:
        cx = cx.resize((sw - 50, int(cx.height * (sw - 50) / cx.width)), Image.LANCZOS)
    selo.alpha_composite(cx, ((sw - cx.width) // 2, (sh - cx.height) // 2))
    sombra = Image.new("RGBA", selo.size, E.MARROM + (255,))
    sombra.putalpha(selo.getchannel("A"))
    selo_s = Image.new("RGBA", (sw + 12, sh + 12), (0, 0, 0, 0))
    selo_s.alpha_composite(sombra, (12, 12))
    selo_s.alpha_composite(selo)
    selo_s = selo_s.rotate(5, expand=True, resample=Image.BICUBIC)
    card.alpha_composite(selo_s, (w - selo_s.width - 30, ch - 150))
    # nome do jogo e ficha
    y = ch + 70
    d.text((50, y), "eu levaria:", font=caveat(58, 700), fill=TINTA, anchor="lm")
    t = E.titulo(jogo, 76 if len(jogo) < 12 else 60, E.LARANJA, larg_max=w - 440)
    card.alpha_composite(t, (44, y + 30))
    p = E.pilula(ficha, 32, E.AMARELO)
    card.alpha_composite(p, (50, y + 40 + t.height))
    # motivos à mão: texto SENTADO na pauta, linhas no mesmo passo até o pé do postal
    PASSO = 57
    y1 = y + 40 + t.height + p.height + 85          # 1ª linha da pauta
    f = caveat(50, 600)
    linhas = [("porque:", 50, caveat(54, 700))]
    for mtv in motivos:
        for i, ln in enumerate(quebra(mtv, f, w - 190, d)):
            linhas.append((("• " if not i else "") + ln, 70 if not i else 96, f))
    n_pauta = int((h - 40 - y1) // PASSO) + 1
    for k in range(n_pauta):
        yl = y1 + k * PASSO
        d.line((44, yl, w - 44, yl), fill=(200, 190, 170), width=2)
    for k, (txt, x, fo) in enumerate(linhas):
        d.text((x, y1 + k * PASSO - 2), txt, font=fo, fill=TINTA, anchor="ls")
    assert len(linhas) <= n_pauta, (onde, len(linhas), n_pauta)
    marca_correio(ImageDraw.Draw(card), w - 345, ch - 95, r=70)
    return card


def tela_lugar(k):
    img = fundo(W, H, semente=k + 3)
    pc = postal(LUGARES[k])
    E.cola(img, pc, W / 2, H / 2 + 20, rot=(-1.6, 1.4)[k % 2])
    lg = E.logo(150)
    img.alpha_composite(lg, (W - lg.width - 26, 22))
    return img


def capa():
    img = fundo(W, H, semente=1)
    lg = E.logo(220)
    img.alpha_composite(lg, ((W - lg.width) // 2, 70))
    E.cola(img, E.pilula("RÉVEILLON 2027", 40, *T["pil"]), W / 2, 315, rot=-2)
    E.cola(img, E.titulo("QUE JOGO EU", 104, T["t1"]), W / 2, 445, rot=-2)
    E.cola(img, E.titulo("ALUGARIA PRA", 104, T["t1"]), W / 2, 560, rot=-2)
    E.cola(img, E.titulo("A VIRADA?", 120, T["t2"]), W / 2, 685, rot=-2)
    # leque de postaizinhos com os lugares
    for i, lugar in enumerate(LUGARES):
        mini = Image.new("RGBA", (210, 150), CREME + (255,))
        dm = ImageDraw.Draw(mini)
        dm.rectangle((10, 10, 200, 140), fill=lugar[2])
        e = emoji(lugar[0], 90)
        mini.alpha_composite(e, ((210 - e.width) // 2, (150 - e.height) // 2))
        dm.rectangle((0, 0, 209, 149), outline=E.MARROM, width=5)
        ang = -20 + i * 8
        x = W / 2 + (i - 2.5) * 150
        y = 940 + abs(i - 2.5) * 30
        E.cola(img, mini, x, y, rot=-ang)
    t = ImageDraw.Draw(img)
    t.text((W / 2, 1175), "depende de onde você vai passar...", font=caveat(64, 700), fill=T["mao"], anchor="mm",
           stroke_width=7, stroke_fill=CREME)
    E.cola(img, E.pilula("ARRASTA PRO LADO!", 38, *T["pil"]), W / 2, 1265, rot=-1)
    return img


def final():
    img = fundo(W, H, semente=9)
    lg = E.logo(220)
    img.alpha_composite(lg, ((W - lg.width) // 2, 70))
    E.cola(img, E.titulo("E A SUA VIRADA,", 92, T["t1"]), W / 2, 380, rot=-2)
    E.cola(img, E.titulo("VAI SER ONDE?", 108, T["t2"]), W / 2, 495, rot=-2)
    E.cola(img, E.pilula("COMENTA AQUI!", 44, E.AMARELO), W / 2, 615, rot=2)
    # fileira das 6 caixas
    cs = [caixa(l[4], 190) for l in LUGARES]
    x = 60
    larg = sum(c.width for c in cs)
    passo = (W - 120 - larg) / (len(cs) - 1)
    for i, c in enumerate(cs):
        E.cola(img, c, x + c.width / 2, 820 + (i % 2) * 30, rot=(-4, 3)[i % 2])
        x += c.width + passo
    E.cola(img, E.pilula("ALUGA PELO LINK NA BIO", 44, *T["pil"]), W / 2, 1080, rot=-1)
    return img


PRAZOS = [("30/12", "QUARTA", "Entregas", "último dia!", E.LARANJA),
          ("31/12", "QUINTA", "Retiradas", "até as 12h", E.PETROLEO),
          ("02/01", "SEXTA", "Tudo volta", "ao normal", (24, 120, 70))]


def linha_prazo(data, dia, tit, sub, cor, w=820, h=200):
    im = Image.new("RGBA", (w + 14, h + 14), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((14, 14, w + 13, h + 13), 26, fill=E.MARROM)
    d.rounded_rectangle((0, 0, w, h), 26, fill=(255, 255, 255), outline=E.MARROM, width=7)
    d.rounded_rectangle((0, 0, 270, h), 26, fill=cor, outline=E.MARROM, width=7)
    d.rectangle((240, 7, 270, h - 7), fill=cor)
    d.line((270, 3, 270, h - 3), fill=E.MARROM, width=7)
    d.text((135, 88), data, font=E.lilita(78), fill=(255, 255, 255), anchor="mm")
    d.text((135, 152), dia, font=E.fig(30, 900), fill=(255, 255, 255), anchor="mm")
    d.text((310, 72), tit, font=E.lilita(66), fill=E.MARROM, anchor="lm")
    d.text((310, 138), sub, font=E.lilita(54), fill=cor, anchor="lm")
    return im


def prazos():
    img = fundo(W, H, semente=5)
    lg = E.logo(200)
    img.alpha_composite(lg, ((W - lg.width) // 2, 60))
    E.cola(img, E.pilula("ANTES DA VIRADA", 40, *T["pil"]), W / 2, 315, rot=-2)
    E.cola(img, E.titulo("FIQUE DE OLHO", 100, T["t1"]), W / 2, 425, rot=-1)
    E.cola(img, E.titulo("NOS PRAZOS!", 100, T["t2"]), W / 2, 535, rot=-1)
    for i, pr in enumerate(PRAZOS):
        E.cola(img, linha_prazo(*pr), W / 2, 720 + i * 218, rot=(-1.2, 1, -0.8)[i])
    return img


def story_de(tela, ultimo=False):
    s = fundo(1080, 1920, semente=7)
    s.alpha_composite(tela, (0, 285))
    if ultimo:
        d = ImageDraw.Draw(s)
        d.text((540, 1700), "aluga aqui:", font=caveat(64, 700), fill=T["mao"], anchor="mm",
           stroke_width=7, stroke_fill=CREME)
    return s


if __name__ == "__main__":
    os.makedirs(os.path.join(OUT, "stories"), exist_ok=True)
    telas = [capa()] + [tela_lugar(k) for k in range(len(LUGARES))] + [prazos(), final()]
    for i, t in enumerate(telas, 1):
        t.convert("RGB").save(os.path.join(OUT, f"{i:02d}.png"))
        story_de(t, i == len(telas)).convert("RGB").save(os.path.join(OUT, "stories", f"{i:02d}.png"))
    fol = Image.new("RGB", (4 * 360 + 30, 2 * 450 + 10), "white")
    for i, t in enumerate(telas):
        fol.paste(t.convert("RGB").resize((360, 450)), ((i % 4) * 370, (i // 4) * 460))
    fol.save(os.path.join(OUT, "folha.jpg"), quality=88)
    print(OUT)
