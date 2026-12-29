"""Story de aviso (29/dez/2026): entregas até amanhã, 30/12, retiradas até 31/12 às 12h e volta ao normal em 02/01.
A 1ª versão (fundo da promoção Natal × Ano Novo com 2 cartões de calendário) foi REJEITADA ("muda esse visual").
Opções novas:
  A = noite de Réveillon elegante: azul-noite com fogos dourados, DM Serif, linha do tempo vertical com 3 datas.
  B = trilha de tabuleiro (identidade da Jéssica): azul-claro, 3 casas grandes ligadas por trilha tracejada.

    /usr/bin/python3 aviso_fim_de_ano.py     # out/fim_de_ano/story_aviso_{A,B}.png + opções lado a lado
"""
import math
import os
import random
import sys

from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(ROOT)
sys.path.insert(0, ROOT)
import fim_de_ano as F  # noqa: E402

E = F.E
W, H = 1080, 1920
FONTES = os.path.join(REPO, "comum", "fontes")
NOITE = (14, 20, 52)
OURO = (238, 196, 92)
OURO_CLARO = (255, 228, 160)
CREME = (250, 244, 228)
ITENS = [("30/12", "QUARTA", "Entregas", "até amanhã"),
         ("31/12", "QUINTA", "Retiradas", "até as 12h"),
         ("02/01", "SEXTA", "Tudo volta", "ao normal")]


def serif(s):
    return ImageFont.truetype(os.path.join(FONTES, "DMSerifDisplay-Regular.ttf"), s)


# ------------------------------------------------------------------ A
def fogo(d, cx, cy, r, cor, n=22, rnd=None):
    for k in range(n):
        a = 2 * math.pi * k / n + (rnd.uniform(-0.08, 0.08) if rnd else 0)
        r0, r1 = r * 0.25, r * (0.85 + (rnd.uniform(0, 0.25) if rnd else 0))
        d.line((cx + math.cos(a) * r0, cy + math.sin(a) * r0, cx + math.cos(a) * r1, cy + math.sin(a) * r1),
               fill=cor, width=3)
        x, y = cx + math.cos(a) * r1, cy + math.sin(a) * r1
        d.ellipse((x - 4, y - 4, x + 4, y + 4), fill=cor)


def fundo_noite():
    yy = [[0]]
    img = Image.new("RGBA", (W, H), NOITE + (255,))
    # leve degradê radial azul no meio
    import numpy as np
    y, x = np.mgrid[0:H, 0:W]
    dd = np.sqrt(((x - W / 2) / W) ** 2 + ((y - H * 0.42) / H) ** 2)
    a = np.clip(1 - dd * 1.7, 0, 1)[..., None]
    arr = (np.array(NOITE) * (1 - a) + np.array([34, 48, 104]) * a).astype("uint8")
    img = Image.fromarray(arr).convert("RGBA")
    del yy
    rnd = random.Random(2027)
    luz = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(luz)
    for cx, cy, r in ((150, 210, 120), (930, 300, 150), (880, 1700, 110), (130, 1640, 90), (560, 120, 70)):
        fogo(d, cx, cy, r, OURO + (150,), rnd=rnd)
    for _ in range(170):
        x, y, r = rnd.uniform(0, W), rnd.uniform(0, H), rnd.choice((1.5, 2, 3))
        d.ellipse((x - r, y - r, x + r, y + r), fill=(255, 240, 200, rnd.choice((90, 140, 200))))
    brilho = luz.filter(ImageFilter.GaussianBlur(6))
    img.alpha_composite(brilho)
    img.alpha_composite(luz)
    return img


def centro_txt(d, y, txt, f, cor, esp=0):
    if esp:
        larg = sum(d.textlength(c, font=f) for c in txt) + esp * (len(txt) - 1)
        x = (W - larg) / 2
        for c in txt:
            d.text((x, y), c, font=f, fill=cor, anchor="lm")
            x += d.textlength(c, font=f) + esp
    else:
        d.text((W / 2, y), txt, font=f, fill=cor, anchor="mm")


def opcao_a():
    img = fundo_noite()
    lg = E.logo(230)
    img.alpha_composite(lg, ((W - lg.width) // 2, 300))
    d = ImageDraw.Draw(img)
    centro_txt(d, 610, "AVISO DE FIM DE ANO", E.fig(34, 800), OURO, esp=7)
    centro_txt(d, 700, "Últimos dias", serif(118), CREME)
    centro_txt(d, 815, "pra garantir o seu jogo", serif(64), OURO_CLARO)
    d.line((W / 2 - 160, 900, W / 2 + 160, 900), fill=OURO, width=3)
    # linha do tempo
    x0, y0, passo = 250, 1020, 215
    d.line((x0, y0, x0, y0 + passo * 2), fill=OURO, width=4)
    for i, (data, sem, l1, l2) in enumerate(ITENS):
        y = y0 + passo * i
        r = 22
        d.ellipse((x0 - r - 8, y - r - 8, x0 + r + 8, y + r + 8), fill=NOITE + (255,))
        d.ellipse((x0 - r, y - r, x0 + r, y + r), fill=OURO if i < 2 else CREME, outline=OURO, width=4)
        d.text((x0 - 60, y - 22), data, font=serif(62), fill=CREME, anchor="rm")
        d.text((x0 - 60, y + 30), sem, font=E.fig(24, 800), fill=OURO, anchor="rm")
        d.text((x0 + 62, y - 22), l1, font=serif(64), fill=CREME, anchor="lm")
        d.text((x0 + 62, y + 36), l2, font=serif(52), fill=OURO_CLARO, anchor="lm")
    d.line((W / 2 - 160, 1545, W / 2 + 160, 1545), fill=OURO, width=3)
    centro_txt(d, 1610, "Reserve pelo link na bio", serif(54), CREME)
    centro_txt(d, 1675, "FELIZ 2027!", E.fig(30, 800), OURO, esp=6)
    return img


# ------------------------------------------------------------------ B
def casa(data, sem, l1, l2, cor, w=820, h=270):
    c = E.bloco(w, h, (255, 255, 255), raio=40)
    d = ImageDraw.Draw(c)
    d.rounded_rectangle((0, 0, 300, h), 40, fill=cor, outline=E.MARROM, width=7)
    d.rectangle((260, 4, 300, h - 4), fill=cor)
    d.line((300, 4, 300, h - 4), fill=E.MARROM, width=7)
    d.text((150, h / 2 - 22), data, font=E.lilita(92), fill=(255, 255, 255), anchor="mm")
    d.text((150, h / 2 + 62), sem, font=E.fig(30, 900), fill=(255, 255, 255), anchor="mm")
    d.text((340, h / 2 - 36), l1, font=E.lilita(70), fill=E.MARROM, anchor="lm")
    d.text((340, h / 2 + 44), l2, font=E.lilita(60), fill=cor, anchor="lm")
    return c


DY = -140  # sobe tudo (ele achou o texto muito pra baixo)


def opcao_b():
    img = E.fundo(W, H, semente=3)
    lg = E.logo(240)
    img.alpha_composite(lg, ((W - lg.width) // 2, 300 + DY))
    E.cola(img, E.pilula("AVISO DE FIM DE ANO", 40, E.AMARELO), W / 2, 590 + DY, rot=-2)
    E.cola(img, E.titulo("FIQUE DE OLHO", 112, E.LARANJA), W / 2, 715 + DY, rot=-2)
    E.cola(img, E.titulo("NOS PRAZOS!", 112, E.PETROLEO), W / 2, 840 + DY, rot=-2)
    cores = [E.LARANJA, E.PETROLEO, (24, 120, 70)]
    ys = [1060 + DY, 1320 + DY, 1580 + DY]
    d = ImageDraw.Draw(img)
    for a, b in zip(ys, ys[1:]):  # trilha tracejada ligando as casas
        for y in range(a + 120, b - 120, 26):
            d.line((W / 2, y, W / 2, y + 12), fill=E.MARROM, width=8)
    for i, (it, y) in enumerate(zip(ITENS, ys)):
        E.cola(img, casa(*it, cores[i]), W / 2, y, rot=(-1.5, 1.5, -1.5)[i])
    E.cola(img, E.pilula("RESERVE PELO LINK NA BIO", 38, E.AMARELO), W / 2, 1780 + DY, rot=1)
    return img


if __name__ == "__main__":
    os.makedirs(F.OUT, exist_ok=True)
    ims = {"A": opcao_a(), "B": opcao_b()}
    for k, im in ims.items():
        im.convert("RGB").save(os.path.join(F.OUT, f"story_aviso_{k}.png"))
    o = Image.new("RGB", (1090, 960), "white")
    for i, im in enumerate(ims.values()):
        o.paste(im.convert("RGB").resize((540, 960)), (i * 550, 0))
    o.save(os.path.join(F.OUT, "story_aviso_opcoes.jpg"), quality=90)
    print("ok")
