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


def fundo(w, h, semente=1):
    y, x = np.mgrid[0:h, 0:w]
    dd = np.sqrt(((x - w / 2) / w) ** 2 + ((y - h * 0.45) / h) ** 2)
    a = np.clip(1 - dd * 1.6, 0, 1)[..., None]
    img = Image.fromarray((np.array(NOITE) * (1 - a) + np.array([36, 52, 110]) * a).astype("uint8")).convert("RGBA")
    rnd = random.Random(semente)
    luz = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(luz)
    for cx, cy, r in ((110, 120, 100), (w - 120, 170, 130), (w - 90, h - 130, 90), (90, h - 170, 80)):
        fogo(d, cx, cy, r, OURO + (140,), rnd)
    for _ in range(int(w * h / 7000)):
        x, y, r = rnd.uniform(0, w), rnd.uniform(0, h), rnd.choice((1.5, 2, 3))
        d.ellipse((x - r, y - r, x + r, y + r), fill=(255, 240, 200, rnd.choice((80, 130, 190))))
    img.alpha_composite(luz.filter(ImageFilter.GaussianBlur(5)))
    img.alpha_composite(luz)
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


def postal(lugar, w=900, h=1080):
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
    # motivos à mão em linhas pautadas
    y0 = y + 120 + t.height
    d.text((50, y0), "porque:", font=caveat(56, 700), fill=TINTA, anchor="lm")
    f = caveat(54, 600)
    yy = y0 + 66
    for mtv in motivos:
        for i, ln in enumerate(quebra(mtv, f, w - 150, d)):
            d.line((50, yy + 26, w - 50, yy + 26), fill=(205, 196, 178), width=2)
            d.text((100 if i else 62, yy), ("• " if not i else "") + ln, font=f, fill=TINTA, anchor="ls")
            yy += 62
        yy += 8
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
    E.cola(img, E.pilula("RÉVEILLON 2027", 40, OURO), W / 2, 315, rot=-2)
    E.cola(img, E.titulo("QUE JOGO EU", 104, (255, 255, 255)), W / 2, 445, rot=-2)
    E.cola(img, E.titulo("ALUGARIA PRA", 104, (255, 255, 255)), W / 2, 560, rot=-2)
    E.cola(img, E.titulo("A VIRADA?", 120, OURO), W / 2, 685, rot=-2)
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
    t.text((W / 2, 1175), "depende de onde você vai passar...", font=caveat(64, 700), fill=(255, 255, 255), anchor="mm")
    E.cola(img, E.pilula("ARRASTA PRO LADO!", 38, OURO), W / 2, 1265, rot=-1)
    return img


def final():
    img = fundo(W, H, semente=9)
    lg = E.logo(220)
    img.alpha_composite(lg, ((W - lg.width) // 2, 70))
    E.cola(img, E.titulo("E A SUA VIRADA,", 92, (255, 255, 255)), W / 2, 380, rot=-2)
    E.cola(img, E.titulo("VAI SER ONDE?", 108, OURO), W / 2, 495, rot=-2)
    E.cola(img, E.pilula("COMENTA AQUI!", 44, E.AMARELO), W / 2, 615, rot=2)
    # fileira das 6 caixas
    cs = [caixa(l[4], 190) for l in LUGARES]
    x = 60
    larg = sum(c.width for c in cs)
    passo = (W - 120 - larg) / (len(cs) - 1)
    for i, c in enumerate(cs):
        E.cola(img, c, x + c.width / 2, 820 + (i % 2) * 30, rot=(-4, 3)[i % 2])
        x += c.width + passo
    E.cola(img, E.pilula("ALUGA PELO LINK NA BIO", 44, OURO), W / 2, 1080, rot=-1)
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
    E.cola(img, E.pilula("ANTES DA VIRADA", 40, OURO), W / 2, 315, rot=-2)
    E.cola(img, E.titulo("FIQUE DE OLHO", 100, (255, 255, 255)), W / 2, 425, rot=-1)
    E.cola(img, E.titulo("NOS PRAZOS!", 100, OURO), W / 2, 535, rot=-1)
    for i, pr in enumerate(PRAZOS):
        E.cola(img, linha_prazo(*pr), W / 2, 720 + i * 218, rot=(-1.2, 1, -0.8)[i])
    return img


def story_de(tela, ultimo=False):
    s = fundo(1080, 1920, semente=7)
    s.alpha_composite(tela, (0, 285))
    if ultimo:
        d = ImageDraw.Draw(s)
        d.text((540, 1700), "aluga aqui:", font=caveat(64, 700), fill=(255, 255, 255), anchor="mm")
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
