#!/usr/bin/env python3
"""Carrossel "TÁ PENSANDO EM COMPRAR? PROVA ANTES!" (29/nov/2026, ideia dele: comparativo loja × aluguel).

Conceito PROVADOR DE LOJA: cada jogo numa cabine de provador (cortina petróleo puxada, varão com argolas, placa
"PROVADOR N"), etiquetas de roupa penduradas: preço da loja riscado e "PROVA ANTES" com o aluguel. Identidade da Jéssica.
Preço de loja = preço da loja OFICIAL da Galápagos (ccstore/v1/search) em 29/11/2026; aluguel = "a partir de" do site.

    /usr/bin/python3 provador.py        # out/provador/01..08.png + stories/
"""
import math
import os
import random
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

ROOT = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(ROOT)
sys.path.insert(0, os.path.join(REPO, "assinatura-reels"))
import estilo as E  # noqa: E402

W, H = 1080, 1350
OUT = os.path.join(ROOT, "out", "provador")
A = os.path.join(ROOT, "assets", "provador")
MAR, PET, LAR, AMA, BR = E.MARROM, E.PETROLEO, E.LARANJA, E.AMARELO, E.BRANCO
VERM = (214, 48, 49)
CREME = (255, 248, 232)
DATA = "29/11/2026"

JOGOS = [  # arquivo, nome, loja, aluguel, jogadores, tempo, frase
    ("wonderland_s_war.png", "WONDERLAND'S WAR", 599.99, 54.99, "2 a 5", "125 min",
     "Guerra no País das Maravilhas: chá maluco, aliados e um saco de fichas que pode te enlouquecer."),
    ("clank_catacombs.png", "CLANK! CATACOMBS", 499.99, 39.99, "2 a 4", "90 min",
     "Entra na masmorra, pega o tesouro e foge antes do dragão. Cada partida é um mapa novo."),
    ("hot_streak.png", "HOT STREAK", 399.99, 24.99, "2 a 9", "20 min",
     "Corrida de mascotes malucos: você aposta, torce e sabota. Ninguém sabe quem vai cair."),
    ("coffee_rush.png", "COFFEE RUSH", 299.99, 24.99, "2 a 4", "30 min",
     "Você é barista numa cafeteria lotada: monta os pedidos antes do cliente desistir."),
    ("harmonies.png", "HARMONIES", 299.99, 24.99, "1 a 4", "45 min",
     "Monta paisagens com fichas coloridas e cria um lar pros animais. Lindo e relaxante."),
]


def brl(v):
    s = f"{v:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
    return "R$ " + (s[:-3] if s.endswith(",00") else s)


# ---------------------------------------------------------------- cenário
def fundo(h=H, piso=880):
    img = Image.new("RGBA", (W, h), (246, 232, 208, 255))
    d = ImageDraw.Draw(img)
    for x in range(0, W, 54):  # papel de parede listrado
        d.rectangle((x, 0, x + 26, h), fill=(240, 223, 196))
    for x in range(27, W, 54):
        for y in range(30, h, 70):
            d.ellipse((x - 3, y - 3, x + 3, y + 3), fill=(232, 210, 178))
    d.rectangle((0, piso, W, h), fill=(176, 118, 72))
    rnd = random.Random(3)
    y = piso
    while y < h:
        hh = 46
        d.line((0, y, W, y), fill=(140, 90, 52), width=3)
        x = rnd.randint(-200, 0)
        while x < W:
            d.line((x, y, x, y + hh), fill=(150, 98, 58), width=3)
            x += rnd.randint(220, 380)
        y += hh
    d.rectangle((0, piso - 22, W, piso), fill=(250, 244, 232), outline=MAR, width=4)  # rodapé
    return img


def cortina(w, h, seed=1):
    """Tecido petróleo com pregas verticais (sombra senoidal) e barra ondulada."""
    x = np.arange(w)
    rnd = np.random.default_rng(seed)
    fase = rnd.uniform(0, 6)
    dobra = 0.5 + 0.5 * np.sin(x / w * math.pi * 2 * max(2, w / 70) + fase)
    luz = 0.72 + 0.4 * dobra
    base = np.array(PET, float)
    col = np.clip(base[None, :] * luz[:, None], 0, 255).astype(np.uint8)
    arr = np.repeat(col[None, :, :], h, 0)
    a = np.full((h, w), 255, np.uint8)
    yb = (h - 14 + 10 * np.sin(x / w * math.pi * 2 * max(2, w / 70) + fase)).astype(int)
    for i in range(w):
        a[yb[i]:, i] = 0
    im = Image.fromarray(np.dstack([arr, a]), "RGBA")
    d = ImageDraw.Draw(im)
    d.line((0, 0, 0, h), fill=MAR, width=6)
    d.line((w - 1, 0, w - 1, h), fill=MAR, width=6)
    return im


def cabine(img, x0, x1, ytop, ychao, aberta=0.75, num=None, cor_placa=MAR):
    """Provador: fundo claro com luz de cima, varão com argolas, cortina puxada (aberta = fração livre)."""
    d = ImageDraw.Draw(img)
    d.rectangle((x0, ytop, x1, ychao), fill=(214, 236, 240), outline=MAR, width=7)
    luz = Image.new("L", (W, H), 0)
    ImageDraw.Draw(luz).ellipse(((x0 + x1) / 2 - 300, ytop - 120, (x0 + x1) / 2 + 300, ychao - 80), fill=150)
    luz = luz.filter(ImageFilter.GaussianBlur(70))
    clip = Image.new("L", (W, H), 0)
    ImageDraw.Draw(clip).rectangle((x0 + 4, ytop + 4, x1 - 4, ychao - 4), fill=255)
    luz = Image.fromarray((np.array(luz).astype(int) * np.array(clip) // 255).astype(np.uint8))
    img.alpha_composite(Image.composite(Image.new("RGBA", (W, H), (255, 255, 246, 255)), Image.new("RGBA", (W, H), (0, 0, 0, 0)), luz))
    d.rectangle((x0, ytop, x1, ychao), outline=MAR, width=7)
    d.rectangle((x0 - 30, ytop - 16, x1 + 30, ytop + 4), fill=(186, 192, 198), outline=MAR, width=5)  # varão
    wc = int((x1 - x0) * (1 - aberta)) + 30
    c = cortina(wc, ychao - ytop - 10, seed=x0)
    img.alpha_composite(c, (x0 - 18, ytop + 4))
    for k in range(6):
        ax = x0 - 10 + k * (wc - 20) / 5
        d.ellipse((ax - 13, ytop - 22, ax + 13, ytop + 8), outline=MAR, width=5)
    if num is not None:
        pl = E.pilula(num, 40, cor_placa, CREME, fonte_titulo=True)
        E.cola(img, pl, (x0 + x1) / 2, ytop - 64, 0, 1, 1)


def sombra_chao(img, cx, y, w):
    s = Image.new("L", (W, H), 0)
    ImageDraw.Draw(s).ellipse((cx - w / 2, y - 22, cx + w / 2, y + 22), fill=120)
    s = s.filter(ImageFilter.GaussianBlur(14))
    img.alpha_composite(Image.composite(Image.new("RGBA", (W, H), MAR + (255,)), Image.new("RGBA", (W, H), (0, 0, 0, 0)), s))


def caixa_no_chao(img, path, cx, ychao, h, larg):
    cx_img = E.jogo(path, h, larg)
    sombra_chao(img, cx, ychao - 6, cx_img.width * 0.95)
    img.alpha_composite(cx_img, (int(cx - cx_img.width / 2), int(ychao - cx_img.height)))


# ---------------------------------------------------------------- etiquetas
def etiqueta(w, h, cor, linhas, risca=None):
    """Etiqueta de roupa: cantos de cima cortados, furo, contorno marrom e sombra sólida.
    linhas = [(texto, tamanho, cor, titulo?)]; risca = índice da linha riscada em vermelho."""
    sh = 12
    im = Image.new("RGBA", (w + sh + 4, h + sh + 4), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    c = 46
    pts = [(c, 0), (w - c, 0), (w, c), (w, h), (0, h), (0, c)]
    d.polygon([(x + sh, y + sh) for x, y in pts], fill=MAR)
    d.polygon(pts, fill=cor, outline=MAR, width=7)
    d.ellipse((w / 2 - 15, 26, w / 2 + 15, 56), fill=(246, 232, 208), outline=MAR, width=5)
    y = 82
    for k, (t, s, cl, tit) in enumerate(linhas):
        if tit:
            f = E.lilita(s)
        else:
            f = E.fig(s, 800)
        while d.textlength(t, font=f) > w - 40 and s > 16:
            s -= 2
            f = E.lilita(s) if tit else E.fig(s, 800)
        d.text((w / 2, y + s * 0.55), t, font=f, fill=cl, anchor="mm")
        if risca == k:
            tw = d.textlength(t, font=f)
            d.line((w / 2 - tw / 2 - 8, y + s * 0.75, w / 2 + tw / 2 + 8, y + s * 0.3), fill=VERM, width=9)
        y += s * 1.22
    return im


def pendura(img, tag, cx, ytopo, yfio, rot):
    d = ImageDraw.Draw(img)
    d.line((cx, yfio, cx, ytopo + 40), fill=MAR, width=4)
    d.ellipse((cx - 9, yfio - 9, cx + 9, yfio + 9), fill=(186, 192, 198), outline=MAR, width=4)
    t = tag.rotate(rot, expand=True, resample=Image.BICUBIC)
    img.alpha_composite(t, (int(cx - t.width / 2), int(ytopo)))


def tag_loja(loja):
    return etiqueta(330, 250, BR, [("NA LOJA", 34, MAR, True), (brl(loja), 66, MAR, True),
                                   ("pra levar pra casa", 26, (120, 96, 80), False)], risca=1)


def tag_prova(alug):
    return etiqueta(330, 300, AMA, [("PROVA ANTES!", 40, MAR, True), ("aluga 5 dias por", 26, MAR, False),
                                    (brl(alug), 84, MAR, True)])


# ---------------------------------------------------------------- telas
def rodape(img, txt=f"Preço de loja: loja oficial da Galápagos em {DATA}. Aluguel: 5 dias, no nosso site."):
    t = E.texto(txt, 21, MAR, 600, larg_max=1000)
    fx = Image.new("RGBA", (t.width + 40, t.height + 8), (0, 0, 0, 0))
    ImageDraw.Draw(fx).rounded_rectangle((0, 0, fx.width - 1, fx.height - 1), 14, fill=CREME + (235,))
    fx.alpha_composite(t, (20, 4))
    E.cola(img, fx, W / 2, 1318, 0, 1, 1)


def tela_jogo(k):
    arq, nome, loja, alug, jog, tempo, frase = JOGOS[k]
    img = fundo()
    cabine(img, 50, 650, 190, 870, aberta=0.78, num=f"PROVADOR {k + 1}")
    largo = Image.open(os.path.join(A, arq)).width > Image.open(os.path.join(A, arq)).height * 1.4
    caixa_no_chao(img, os.path.join(A, arq), 370, 866, 330 if largo else 560, 560 if largo else 440)
    pendura(img, tag_loja(loja), 860, 150, 70, 4)
    pendura(img, tag_prova(alug), 860, 470, 425, -3)
    d = ImageDraw.Draw(img)
    d.line((700, 70, 1040, 70), fill=(186, 192, 198), width=10)  # cabideiro
    d.line((700, 70, 1040, 70), fill=MAR, width=3)
    card = E.bloco(980, 330, CREME, raio=34, ow=7, sombra=12)
    img.alpha_composite(card, (44, 930))
    E.cola(img, E.titulo(nome, 64, LAR, larg_max=900), W / 2, 1000, 0, 1, 1)
    E.cola(img, E.texto(frase, 33, MAR, 700, larg_max=880, entre=1.2), W / 2, 1105, 0, 1, 1)
    pl = Image.new("RGBA", (900, 90), (0, 0, 0, 0))
    p1 = E.pilula(f"{jog} jogadores", 30, PET, BR)
    p2 = E.pilula(tempo, 30, PET, BR)
    eco = E.pilula(f"economia: {brl(loja - alug)}", 30, (24, 140, 76), BR)
    x = (900 - p1.width - p2.width - eco.width - 40) // 2
    for p in (p1, p2, eco):
        pl.alpha_composite(p, (x, 10))
        x += p.width + 20
    E.cola(img, pl, W / 2, 1210, 0, 1, 1)
    rodape(img)
    return img.convert("RGB")


def tela_capa():
    img = fundo()
    E.cola(img, E.titulo("TÁ PENSANDO EM\nCOMPRAR UM JOGO?", 92, AMA, larg_max=1000), W / 2, 150, -1, 1, 1)
    cabine(img, 150, 930, 400, 870, aberta=0.62, num="PROVADOR")
    for arq, cx, h, rot in (("clank_catacombs.png", 470, 330, -4), ("wonderland_s_war.png", 640, 360, 3),
                            ("coffee_rush.png", 790, 380, -2)):
        c = E.jogo(os.path.join(A, arq), h).rotate(rot, expand=True, resample=Image.BICUBIC)
        sombra_chao(img, cx, 860, c.width)
        img.alpha_composite(c, (int(cx - c.width / 2), int(866 - c.height)))
    card = E.bloco(900, 250, CREME, raio=34, ow=7, sombra=12)
    img.alpha_composite(card, (90, 950))
    E.cola(img, E.texto("Você não compra roupa sem provar, né?", 40, MAR, 800, larg_max=820), W / 2, 1010, 0, 1, 1)
    E.cola(img, E.titulo("COM JOGO É IGUAL!", 64, LAR), W / 2, 1090, 0, 1, 1)
    E.cola(img, E.pilula("ARRASTA PRO LADO →", 34, AMA, MAR, fonte_titulo=True), W / 2, 1268, 2, 1, 1)
    E.cola(img, E.logo(170), 975, 1268, 0, 1, 1)
    return img.convert("RGB")


def tela_naocurtiu():
    img = fundo()
    E.cola(img, E.titulo("E SE NÃO\nCURTIR O JOGO?", 96, AMA), W / 2, 160, 1, 1, 1)
    cabine(img, 60, 1020, 400, 870, aberta=0.9)
    t1 = etiqueta(400, 330, BR, [("COMPROU:", 40, MAR, True), ("R$ 599,99", 70, VERM, True),
                                 ("parado na", 28, MAR, False), ("estante", 28, MAR, False)])
    t2 = etiqueta(400, 330, AMA, [("ALUGOU:", 40, MAR, True), ("R$ 54,99", 76, (24, 120, 66), True),
                                  ("e devolveu.", 28, MAR, False), ("Sem drama!", 28, MAR, False)])
    pendura(img, t1, 300, 470, 405, -4)
    pendura(img, t2, 780, 470, 405, 4)
    card = E.bloco(960, 270, CREME, raio=34, ow=7, sombra=12)
    img.alpha_composite(card, (54, 940))
    E.cola(img, E.texto("Alugando, você descobre se o jogo é a cara da sua mesa ANTES de gastar. Gostou muito? "
                        "Aí sim, compra sabendo que vale a pena.", 36, MAR, 700, larg_max=880, entre=1.22),
           W / 2, 1075, 0, 1, 1)
    rodape(img, f"Exemplo com o Wonderland's War: loja oficial da Galápagos em {DATA}; aluguel a partir de R$ 54,99 (5 dias).")
    return img.convert("RGB")


def tela_final():
    img = fundo()
    E.cola(img, E.titulo("PROVA ANTES\nDE COMPRAR!", 110, AMA), W / 2, 175, -1, 1, 1)
    cabine(img, 120, 960, 420, 870, aberta=0.55, num="PROVADOR LIVRE", cor_placa=(24, 120, 66))
    E.cola(img, E.logo(380), 640, 640, 2, 1, 1)
    y = 960
    for txt, cor, ct in (("ALUGA PELO LINK NA BIO", LAR, BR), ("5 OU 7 DIAS: VOCÊ ESCOLHE", PET, BR),
                         ("RETIRE EM MAUÁ OU RECEBA EM CASA", AMA, MAR)):
        E.cola(img, E.pilula(txt, 44, cor, ct, fonte_titulo=True), W / 2, y, 0, 1, 1)
        y += 105
    E.cola(img, E.pilula("Marca aqui quem tá querendo comprar um jogo!", 32, CREME, MAR), W / 2, 1278, 0, 1, 1)
    return img.convert("RGB")


def story_de(tela, ultima=False):
    y = 285 if not ultima else 160
    st = fundo(1920, y + 880)
    st.alpha_composite(tela.convert("RGBA"), (0, y))
    if ultima:
        E.cola(st, E.pilula("aluga aqui:", 44, BR, MAR, fonte_titulo=True), W / 2, 1580, 0, 1, 1)
        d = ImageDraw.Draw(st)
        d.polygon([(W / 2 - 40, 1650), (W / 2 + 40, 1650), (W / 2, 1710)], fill=MAR)
    return st.convert("RGB")


def main():
    os.makedirs(os.path.join(OUT, "stories"), exist_ok=True)
    telas = [tela_capa()] + [tela_jogo(k) for k in range(len(JOGOS))] + [tela_naocurtiu(), tela_final()]
    for k, t in enumerate(telas):
        t.save(os.path.join(OUT, f"{k + 1:02d}.png"))
        story_de(t, k == len(telas) - 1).save(os.path.join(OUT, "stories", f"story_{k + 1:02d}.png"))
    sh = Image.new("RGB", (4 * 360, 2 * 450), "white")
    for k, t in enumerate(telas):
        sh.paste(t.resize((360, 450)), ((k % 4) * 360, (k // 4) * 450))
    sh.save(os.path.join(OUT, "previa.jpg"), quality=88)
    print("ok", len(telas))


if __name__ == "__main__":
    main()
