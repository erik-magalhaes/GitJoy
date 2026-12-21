#!/usr/bin/env python3
"""Promoção de fim de ano (19/dez/2026): "ALUGA NO NATAL, DEVOLVE NO ANO NOVO".
Quem alugar na opção de 7 DIAS até 23/12 fica com os jogos até 02/01 (marcado na Rejoy).

Conceito: céu dividido na diagonal — Natal (vermelho com flocos de neve) × Ano Novo (azul-noite com faíscas
douradas) — e uma FOLHINHA de 23/12 a 02/01 (12 casas) com ALUGA (23), NATAL (25), RÉVEILLON (31) e DEVOLVE (02).
Identidade da Jéssica (Lilita One + Figtree, contorno marrom, sombra sólida). Sem preço e sem taxa.

    /usr/bin/python3 promo/fim_de_ano.py   → promo/out/fim_de_ano/ (carrossel 01..03 + stories/)
"""
import math
import os
import random
import sys

from PIL import Image, ImageDraw, ImageFilter

ROOT = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(ROOT)
sys.path.insert(0, os.path.join(REPO, "assinatura-reels"))
import estilo as E  # noqa: E402

OUT = os.path.join(ROOT, "out", "fim_de_ano")
VERMELHO = (196, 32, 42)
VERDE = (24, 120, 70)
NOITE = (22, 28, 74)
DOURADO = (255, 199, 31)
CREME = (255, 248, 234)
AC = os.path.join(REPO, "hobby-reels", "assets", "acervo")
JOGOS = [os.path.join(AC, "hitster.png"), os.path.join(AC, "dixit_disney_edition.png"),
         os.path.join(REPO, "gravados-reels", "assets", "top10", "flip_7_a_vinganca.png"),
         os.path.join(AC, "telma.png")]


# ---------------------------------------------------------------- fundo
def floco(d, x, y, r, cor):
    for k in range(6):
        a = k * math.pi / 3
        x2, y2 = x + r * math.cos(a), y + r * math.sin(a)
        d.line((x, y, x2, y2), fill=cor, width=max(2, r // 7))
        for s in (0.55,):
            xm, ym = x + r * s * math.cos(a), y + r * s * math.sin(a)
            for da in (0.6, -0.6):
                d.line((xm, ym, xm + r * 0.3 * math.cos(a + da), ym + r * 0.3 * math.sin(a + da)), fill=cor,
                       width=max(2, r // 8))


def faisca(d, x, y, r, cor):
    for k in range(12):
        a = k * math.pi / 6
        r0 = r * 0.25
        d.line((x + r0 * math.cos(a), y + r0 * math.sin(a), x + r * math.cos(a), y + r * math.sin(a)), fill=cor,
               width=max(2, r // 14))
        d.ellipse((x + r * math.cos(a) - 3, y + r * math.sin(a) - 3, x + r * math.cos(a) + 3, y + r * math.sin(a) + 3),
                  fill=cor)


def fundo(W, H, semente=5):
    """diagonal: Natal (vermelho) em cima à esquerda × Ano Novo (azul-noite) embaixo à direita."""
    rnd = random.Random(semente)
    img = Image.new("RGBA", (W, H), NOITE + (255,))
    m = Image.new("L", (W, H), 0)
    # a divisa vai de (0, 0.78H) a (W, 0.30H)
    ImageDraw.Draw(m).polygon([(0, 0), (W, 0), (W, int(0.30 * H)), (0, int(0.78 * H))], fill=255)
    img.paste(Image.new("RGBA", (W, H), VERMELHO + (255,)), (0, 0), m)
    d = ImageDraw.Draw(img)
    a = (0, 0.78 * H)
    b = (W, 0.30 * H)

    def lado(x, y):  # >0 = lado do Natal
        return (b[0] - a[0]) * (y - a[1]) - (b[1] - a[1]) * (x - a[0]) < 0

    for _ in range(int(W * H / 26000)):
        x, y = rnd.uniform(0, W), rnd.uniform(0, H)
        if lado(x, y):
            floco(d, x, y, rnd.choice((10, 14, 18, 24)), (255, 255, 255, rnd.choice((70, 100, 130))))
        else:
            if rnd.random() < 0.25:
                faisca(d, x, y, rnd.choice((26, 36, 48)), DOURADO + (rnd.choice((90, 130)),))
            else:
                r = rnd.choice((3, 4, 6))
                d.ellipse((x - r, y - r, x + r, y + r), fill=rnd.choice((DOURADO, (255, 255, 255))) + (150,))
    # faixa dourada na divisa (fita)
    d.line((a[0], a[1], b[0], b[1]), fill=DOURADO + (255,), width=16)
    d.line((a[0], a[1] + 12, b[0], b[1] + 12), fill=E.MARROM + (255,), width=5)
    return img


# ---------------------------------------------------------------- peças
def folhinha(w):
    """12 casas: 23..31 DEZ + 01, 02 JAN e a casa final. Retorna RGBA."""
    cols, gap = 6, 14
    c = (w - 40 - gap * (cols - 1)) // cols
    ch = int(c * 1.12)
    h = 2 * ch + gap + 40
    card = E.bloco(w, h + 70, CREME, raio=34)
    d = ImageDraw.Draw(card)
    d.text((w / 2, 38), "DEZEMBRO  ·  JANEIRO", font=E.lilita(36), fill=E.MARROM, anchor="mm")
    dias = [("23", "DEZ"), ("24", "DEZ"), ("25", "DEZ"), ("26", "DEZ"), ("27", "DEZ"), ("28", "DEZ"),
            ("29", "DEZ"), ("30", "DEZ"), ("31", "DEZ"), ("01", "JAN"), ("02", "JAN")]
    esp = {"23": (VERDE, "ALUGA"), "25": (VERMELHO, "NATAL"), "31": (NOITE, "RÉVEILLON"), "02": (E.PETROLEO, "DEVOLVE")}
    for k, (n, mes) in enumerate(dias):
        x = 20 + (k % cols) * (c + gap)
        y = 70 + (k // cols) * (ch + gap)
        cor, rot = esp.get(n, (None, None))
        fundo_c = cor if cor else (255, 255, 255)
        txt = (255, 255, 255) if cor else E.MARROM
        d.rounded_rectangle((x + 5, y + 5, x + c + 5, y + ch + 5), 16, fill=E.MARROM)
        d.rounded_rectangle((x, y, x + c, y + ch), 16, fill=fundo_c, outline=E.MARROM, width=5)
        d.rectangle((x + 5, y + 5, x + c - 5, y + int(ch * 0.22)), fill=(235, 225, 205) if not cor else
                    tuple(max(0, v - 35) for v in cor))
        d.text((x + c / 2, y + ch * 0.13), mes, font=E.fig(int(c * 0.17), 900), fill=txt, anchor="mm")
        d.text((x + c / 2, y + ch * 0.52), n, font=E.lilita(int(c * 0.46)), fill=txt, anchor="mm")
        if rot:
            f = E.fig(int(c * 0.15) if len(rot) < 7 else int(c * 0.12), 900)
            d.text((x + c / 2, y + ch * 0.83), rot, font=f, fill=DOURADO if cor == NOITE else (255, 255, 255),
                   anchor="mm")
        else:  # dia "a mais" de presente: risquinho de check
            d.text((x + c / 2, y + ch * 0.83), "JOGO!", font=E.fig(int(c * 0.14), 900), fill=E.PETROLEO, anchor="mm")
    # última casa: presente
    k = 11
    x = 20 + (k % cols) * (c + gap)
    y = 70 + (k // cols) * (ch + gap)
    d.rounded_rectangle((x, y, x + c, y + ch), 16, fill=DOURADO, outline=E.MARROM, width=5)
    d.text((x + c / 2, y + ch * 0.36), "+ DIAS", font=E.lilita(int(c * 0.22)), fill=E.MARROM, anchor="mm")
    d.text((x + c / 2, y + ch * 0.66), "DE", font=E.lilita(int(c * 0.18)), fill=E.MARROM, anchor="mm")
    d.text((x + c / 2, y + ch * 0.86), "PRESENTE", font=E.fig(int(c * 0.13), 900), fill=E.MARROM, anchor="mm")
    return card


def riscado(s=60):
    """'7 DIAS' riscado em vermelho → 'ATÉ 02/01!'"""
    a = E.titulo("7 DIAS", s, (255, 255, 255))
    d = ImageDraw.Draw(a)
    d.line((10, a.height * 0.62, a.width - 14, a.height * 0.40), fill=E.MARROM, width=int(s * 0.16))
    b = E.titulo("ATÉ 02/01!", int(s * 1.25), DOURADO)
    seta = Image.new("RGBA", (int(s * 1.3), int(s * 1.1)), (0, 0, 0, 0))
    ds = ImageDraw.Draw(seta)
    sw_, sh_ = seta.size
    pts = [(sw_ * .12, sh_ * .40), (sw_ * .55, sh_ * .40), (sw_ * .55, sh_ * .20), (sw_ * .90, sh_ * .5),
           (sw_ * .55, sh_ * .80), (sw_ * .55, sh_ * .60), (sw_ * .12, sh_ * .60)]
    ds.polygon(pts, fill=(255, 255, 255), outline=E.MARROM, width=5)
    w = a.width + seta.width + b.width
    im = Image.new("RGBA", (w, max(a.height, b.height)), (0, 0, 0, 0))
    im.alpha_composite(a, (0, (im.height - a.height) // 2))
    im.alpha_composite(seta, (a.width, (im.height - seta.height) // 2))
    im.alpha_composite(b, (a.width + seta.width, 0))
    return im


def selo(d=230, txt=("SÓ", "3 DIAS!")):
    """carimbo redondo vermelho com borda dourada."""
    im = Image.new("RGBA", (d + 14, d + 14), (0, 0, 0, 0))
    dr = ImageDraw.Draw(im)
    dr.ellipse((10, 10, d + 10, d + 10), fill=E.MARROM)
    dr.ellipse((0, 0, d, d), fill=VERMELHO, outline=E.MARROM, width=7)
    dr.ellipse((16, 16, d - 16, d - 16), outline=DOURADO, width=6)
    dr.text((d / 2, d * 0.36), txt[0], font=E.lilita(int(d * 0.24)), fill=(255, 255, 255), anchor="mm")
    dr.text((d / 2, d * 0.62), txt[1], font=E.lilita(int(d * 0.22)), fill=DOURADO, anchor="mm")
    return im.rotate(12, expand=True, resample=Image.BICUBIC)


def centro(img, im, cy):
    img.alpha_composite(im, ((img.width - im.width) // 2, int(cy - im.height / 2)))


def topo(img, y=40):
    lg = E.logo(200)
    img.alpha_composite(lg, (img.width - lg.width - 36, y))
    p = E.pilula("PROMOÇÃO DE FIM DE ANO", 34, DOURADO)
    p = p.rotate(3, expand=True, resample=Image.BICUBIC)
    img.alpha_composite(p, (40, y + 30))


def titulo_promo(img, cy, s=104):
    t1 = E.titulo("ALUGA NO NATAL,", s, (255, 255, 255))
    t2 = E.titulo("DEVOLVE NO\nANO NOVO!", int(s * 1.05), DOURADO)
    centro(img, t1, cy)
    centro(img, t2, cy + t1.height * 0.5 + t2.height * 0.5 - 10)
    return cy + t1.height * 0.5 + t2.height - 10


def caixas(paths, h):
    cx = [E.jogo(p, h) for p in paths]
    gap = 26
    w = sum(c.width for c in cx) + gap * (len(cx) - 1) + 40
    lay = Image.new("RGBA", (w, h + 60), (0, 0, 0, 0))
    x = 20
    for k, c in enumerate(cx):
        r = c.rotate((-5, 3, -3, 5)[k % 4], expand=True, resample=Image.BICUBIC)
        lay.alpha_composite(r, (x, 20 + (k % 2) * 14))
        x += c.width + gap
    return lay


# ---------------------------------------------------------------- telas (1080x1350)
def pilha(img, y, itens):
    """empilha (imagem, espaço antes) centralizado a partir de y; devolve o y final."""
    for im, esp in itens:
        y += esp
        img.alpha_composite(im, ((img.width - im.width) // 2, int(y)))
        y += im.height
    return y


def tela1():
    img = fundo(1080, 1350, 5)
    topo(img)
    pilha(img, 175, [(E.titulo("ALUGA NO NATAL,", 92, (255, 255, 255)), 0),
                     (E.titulo("DEVOLVE NO ANO NOVO!", 92, DOURADO, larg_max=1000), -18),
                     (riscado(58), 24),
                     (folhinha(960), 26),
                     (E.texto("Alugue na opção de 7 dias até quarta, 23/12, e fique com os jogos até 2 de janeiro!", 36,
                              (255, 255, 255), 800, larg_max=900), 34)])
    sl = selo(200)
    img.alpha_composite(sl, (img.width - sl.width - 2, 520))
    return img


def tela2():
    img = fundo(1080, 1350, 8)
    topo(img)
    centro(img, E.titulo("COMO FUNCIONA?", 96, (255, 255, 255)), 270)
    passos = [("1", "ESCOLHA OS JOGOS", "no site, pelo link na bio"),
              ("2", "ALUGUE NA OPÇÃO DE 7 DIAS", "só até quarta, 23 de dezembro"),
              ("3", "JOGUE NO NATAL E NO RÉVEILLON", "retire em Mauá ou receba em casa"),
              ("4", "DEVOLVA SÓ EM 2 DE JANEIRO", "os dias a mais são presente nosso!")]
    y = 420
    for k, (n, t, s) in enumerate(passos):
        b = E.bloco(900, 170, CREME if k < 3 else DOURADO, raio=30)
        d = ImageDraw.Draw(b)
        d.ellipse((24, 30, 134, 140), fill=(VERDE, VERMELHO, NOITE, E.PETROLEO)[k], outline=E.MARROM, width=6)
        d.text((79, 87), n, font=E.lilita(70), fill=(255, 255, 255), anchor="mm")
        d.text((165, 68), t, font=E.lilita(44 if len(t) < 26 else 39), fill=E.MARROM, anchor="lm")
        d.text((165, 122), s, font=E.fig(34, 700), fill=E.MARROM, anchor="lm")
        b = b.rotate((1.2, -1.0, 0.8, -1.2)[k], expand=True, resample=Image.BICUBIC)
        centro(img, b, y + 85)
        y += 205
    return img


def tela_antes():
    img = fundo(1080, 1350, 9)
    topo(img)
    pilha(img, 190, [(E.titulo("QUANTO ANTES", 100, (255, 255, 255)), 0),
                     (E.titulo("VOCÊ ALUGAR,", 100, (255, 255, 255)), -18),
                     (E.titulo("MAIS DIAS DE JOGO!", 100, DOURADO, larg_max=1000), -18),
                     (dias3(-1), 50),
                     (E.titulo("todo mundo devolve só em 2 de janeiro!", 50, (255, 255, 255), larg_max=980), 50),
                     (E.texto("Vale para o aluguel na opção de 7 dias,\nfeito até quarta, 23/12.", 38,
                              (255, 255, 255), 700, larg_max=900), 22)])
    return img


def tela3():
    img = fundo(1080, 1350, 11)
    topo(img)
    centro(img, E.titulo("A CEIA E O RÉVEILLON\nCOM JOGO NA MESA!", 86, (255, 255, 255)), 330)
    centro(img, caixas(JOGOS, 300), 690)
    centro(img, E.pilula("RETIRE EM MAUÁ OU RECEBA EM CASA", 36, (255, 255, 255)), 960)
    centro(img, E.titulo("SÓ ATÉ QUARTA, 23/12", 70, DOURADO), 1075)
    centro(img, E.pilula("LINK NA BIO · @SUAVEZ_BG", 38, DOURADO), 1200)
    return img


# ---------------------------------------------------------------- stories (1080x1920)
def story_de(tela, ultimo=False):
    """tela 1080x1350 no meio do story (y 285–1635) sobre o mesmo fundo estendido."""
    img = fundo(1080, 1920, 21)
    img.alpha_composite(tela, (0, 285))
    return img


def story_link():
    """story próprio com o espaço do adesivo de link no MEIO (y≈1350–1580)."""
    img = fundo(1080, 1920, 13)
    topo(img, 150)
    pilha(img, 300, [(E.titulo("ALUGA NO NATAL,", 96, (255, 255, 255)), 0),
                     (E.titulo("DEVOLVE NO\nANO NOVO!", 100, DOURADO), -18),
                     (riscado(54), 6),
                     (folhinha(940), 10)])
    sl = selo(210)
    img.alpha_composite(sl, (img.width - sl.width - 2, 800))
    centro(img, E.titulo("garanta seus jogos aqui:", 54, DOURADO), 1395)
    d = ImageDraw.Draw(img)
    d.polygon([(500, 1440), (580, 1440), (580, 1480), (620, 1480), (540, 1540), (460, 1480), (500, 1480)],
              fill=(255, 255, 255), outline=E.MARROM, width=6)
    # y≈1560–1700 livre para o adesivo de link
    centro(img, E.texto("Alugue na opção de 7 dias até quarta, 23/12,\ne fique com os jogos até 2 de janeiro!", 36,
                        (255, 255, 255), 800, larg_max=960), 1770)
    return img


CONTAGEM = {  # nome: (título, subtítulo, índice do dia de hoje)
    "1_segunda": ("COMEÇOU!", "alugando hoje: 12 dias de jogo!", 0),
    "2_terca": ("FALTAM 2 DIAS!", "alugando hoje: 11 dias de jogo!", 1),
    "3_quarta": ("ÚLTIMO DIA!", "alugando hoje: 10 dias de jogo!", 2),
}


DIAS_JOGO = ("12", "11", "10")  # alugou em 21, 22 ou 23/12 → devolve 02/01


def dias3(hoje, w=900):
    """SEG 21 · TER 22 · QUA 23: os que passaram riscados, o de hoje aceso."""
    dias = [("SEG", "21"), ("TER", "22"), ("QUA", "23")]
    c, gap = 250, 40
    im = Image.new("RGBA", (3 * c + 2 * gap + 20, int(c * 1.15) + 20), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    for k, (sem, n) in enumerate(dias):
        x, y = k * (c + gap), 0
        h = int(c * 1.15)
        aceso = k == hoje
        cor = DOURADO if aceso else (CREME if k > hoje else (200, 190, 175))
        d.rounded_rectangle((x + 9, y + 9, x + c + 9, y + h + 9), 26, fill=E.MARROM)
        d.rounded_rectangle((x, y, x + c, y + h), 26, fill=cor, outline=E.MARROM, width=7)
        d.rectangle((x + 7, y + 7, x + c - 7, y + int(h * 0.25)), fill=VERMELHO if aceso else (150, 60, 60))
        d.text((x + c / 2, y + h * 0.14), sem, font=E.lilita(52), fill=(255, 255, 255), anchor="mm")
        d.text((x + c / 2, y + h * 0.56), n, font=E.lilita(130), fill=E.MARROM, anchor="mm")
        d.text((x + c / 2, y + h * 0.86), f"= {DIAS_JOGO[k]} DIAS", font=E.fig(38, 900), fill=E.MARROM, anchor="mm")
        if k < hoje:
            d.line((x + 25, y + 25, x + c - 25, y + h - 25), fill=VERMELHO, width=16)
            d.line((x + c - 25, y + 25, x + 25, y + h - 25), fill=VERMELHO, width=16)
    return im


def story_contagem(nome):
    tit, sub, hoje = CONTAGEM[nome]
    img = fundo(1080, 1920, 30 + hoje)
    topo(img, 150)
    pilha(img, 300, [(E.titulo(tit, 120 if len(tit) < 12 else 104, DOURADO), 0),
                     (E.titulo(sub, 52, (255, 255, 255), larg_max=980), 0),
                     (dias3(hoje), 40)])
    jogos_dia = [MONTE[:5], MONTE[4:9], MONTE[7:12]][hoje]
    monte(img, [(jogos_dia, 205)], 900, 0, semente=20 + hoje)
    centro(img, E.titulo("ALUGA NO NATAL, DEVOLVE NO ANO NOVO!", 50, DOURADO, larg_max=1000), 1170)
    centro(img, E.texto("Alugue na opção de 7 dias e fique com os jogos até 2 de janeiro!", 34,
                        (255, 255, 255), 800, larg_max=900), 1260)
    centro(img, E.titulo("garanta seus jogos aqui:", 54, DOURADO), 1395)
    d = ImageDraw.Draw(img)
    d.polygon([(500, 1440), (580, 1440), (580, 1480), (620, 1480), (540, 1540), (460, 1480), (500, 1480)],
              fill=(255, 255, 255), outline=E.MARROM, width=6)
    # y≈1560–1700 livre para o adesivo de link
    centro(img, E.pilula("RETIRE EM MAUÁ OU RECEBA EM CASA", 34, (255, 255, 255)), 1770)
    return img


MAIS = [os.path.join(AC, "passaporte_mundo.png"), os.path.join(AC, "spyfall.png"),
        os.path.join(REPO, "roleta-reels", "assets", "happy_salmon.png"), os.path.join(AC, "uga_buga.png"),
        os.path.join(REPO, "feed-sua-vez", "assets", "seu_perde", "sushi_go.png")]


def story_jogos():
    """story com os JOGOS em destaque: pilha de 9 caixas brilhando no meio + link."""
    img = fundo(1080, 1920, 17)
    topo(img, 150)
    pilha(img, 290, [(E.titulo("ALUGA NO NATAL,", 92, (255, 255, 255)), 0),
                     (E.titulo("DEVOLVE NO ANO NOVO!", 92, DOURADO, larg_max=1000), -16)])
    # brilho dourado atrás da pilha
    gl = Image.new("RGBA", img.size, (0, 0, 0, 0))
    ImageDraw.Draw(gl).ellipse((90, 560, 990, 1320), fill=(255, 210, 90, 120))
    img.alpha_composite(gl.filter(ImageFilter.GaussianBlur(90)))
    fileiras = [(JOGOS[:3], 560, 250), (JOGOS[3:] + MAIS[:2], 780, 265), (MAIS[2:], 1010, 280)]
    rnd = random.Random(4)
    for paths, y, h in fileiras:
        cx = [E.jogo(p, h) for p in paths]
        larg = sum(c.width for c in cx)
        gap = min(10, (1000 - larg) // max(1, len(cx) - 1))
        x = (1080 - (larg + gap * (len(cx) - 1))) // 2
        for c in cx:
            r = c.rotate(rnd.uniform(-6, 6), expand=True, resample=Image.BICUBIC)
            img.alpha_composite(r, (int(x - (r.width - c.width) / 2), int(y + rnd.uniform(-12, 12))))
            x += c.width + gap
    centro(img, E.pilula("QUANTO ANTES ALUGAR, MAIS DIAS DE JOGO!", 36, DOURADO), 1355)
    centro(img, E.titulo("garanta seus jogos aqui:", 54, (255, 255, 255)), 1450)
    d = ImageDraw.Draw(img)
    d.polygon([(500, 1495), (580, 1495), (580, 1535), (620, 1535), (540, 1595), (460, 1535), (500, 1535)],
              fill=DOURADO, outline=E.MARROM, width=6)
    # y≈1610–1740 livre para o adesivo de link
    centro(img, E.texto("Alugue na opção de 7 dias até quarta, 23/12,\ne fique com os jogos até 2 de janeiro!", 34,
                        (255, 255, 255), 800, larg_max=960), 1810)
    return img


BOOP = os.path.join(ROOT, "assets", "fim_de_ano", "boop_pt.png")   # caixa DELES (edição Grok), tirada do vídeo
SKY = os.path.join(REPO, "gravados-reels", "assets", "sky", "sky_team.png")
INDICA = [
    ("NA CEIA COM", "A FAMÍLIA TODA", [
        ("DIXIT: DISNEY", "3 a 6 · 30 min", "Cada um conta uma história com as cartas da Disney.", os.path.join(AC, "dixit_disney_edition.png")),
        ("PASSAPORTE MUNDO", "1 a 6 · 45 min", "Todo mundo junto contra o jogo, viajando pelos países.", os.path.join(AC, "passaporte_mundo.png")),
        ("HAPPY SALMON", "3 a 8 · 2 min", "Partidas de 2 minutos e muita risada.", os.path.join(REPO, "roleta-reels", "assets", "happy_salmon.png"))]),
    ("NA VIRADA", "COM A GALERA", [
        ("HITSTER", "2 a 10 · 30 min", "Adivinhe o ano da música e monte sua linha do tempo.", os.path.join(AC, "hitster.png")),
        ("TELMA", "4 a 8 · 20 min", "Jogo de festa rápido pra rir com todo mundo.", os.path.join(AC, "telma.png")),
        ("SPYFALL", "3 a 8 · 15 min", "Tem um espião na mesa: descubra quem é antes que ele descubra onde vocês estão.", os.path.join(AC, "spyfall.png"))]),
    ("A DOIS, NOS", "DIAS DE FOLGA", [
        ("SKY TEAM", "2 jogadores · 20 min", "Pousem o avião juntos, sem combinar os dados.", SKY),
        ("7 WONDERS DUEL", "2 jogadores · 30 min", "Construam suas civilizações: três jeitos de vencer.", os.path.join(AC, "7_wonders_duel.png")),
        ("BOOP.", "2 jogadores · 30 min", "Gatinhos fofos se empurrando na cama. Estratégia pura!", BOOP)]),
    ("UM JOGÃO PRA", "APRENDER COM CALMA", [
        ("WINGSPAN", "1 a 5 · 70 min", "Monte a sua reserva de pássaros. Lindo e tranquilo.", os.path.join(AC, "wingspan.png")),
        ("FLAMECRAFT", "1 a 5 · 60 min", "Dragõezinhos ajudando as lojinhas da vila.", os.path.join(AC, "flamecraft.png")),
        ("CLANK! CATACOMBS", "2 a 4 · 90 min", "Pegue o tesouro na masmorra e fuja antes do dragão.", os.path.join(AC, "clank_catacombs.png"))]),
]
MONTE = [JOGOS[0], JOGOS[1], JOGOS[2], JOGOS[3], os.path.join(AC, "passaporte_mundo.png"), os.path.join(AC, "spyfall.png"),
         SKY, BOOP, os.path.join(AC, "wingspan.png"), os.path.join(AC, "flamecraft.png"),
         os.path.join(REPO, "roleta-reels", "assets", "happy_salmon.png"), os.path.join(AC, "clank_catacombs.png")]


def monte(img, fileiras, y0, gap_y, semente=4, brilho=True):
    """fileiras = [(paths, altura)]: caixas lado a lado, giradas, a partir de y0."""
    rnd = random.Random(semente)
    if brilho:
        tot = sum(h for _, h in fileiras) + gap_y * (len(fileiras) - 1)
        gl = Image.new("RGBA", img.size, (0, 0, 0, 0))
        ImageDraw.Draw(gl).ellipse((90, y0 - 40, 990, y0 + tot + 60), fill=(255, 210, 90, 120))
        img.alpha_composite(gl.filter(ImageFilter.GaussianBlur(90)))
    y = y0
    for paths, h in fileiras:
        cx = [E.jogo(q, h, larg=int(h * 0.95)) for q in paths]
        larg = sum(c.width for c in cx)
        gap = min(14, (1010 - larg) // max(1, len(cx) - 1))
        x = (img.width - (larg + gap * (len(cx) - 1))) // 2
        for c in cx:
            r = c.rotate(rnd.uniform(-6, 6), expand=True, resample=Image.BICUBIC)
            img.alpha_composite(r, (int(x - (r.width - c.width) / 2), int(y + rnd.uniform(-10, 10))))
            x += c.width + gap
        y += h + gap_y
    return y


def capa():
    img = fundo(1080, 1350, 5)
    topo(img)
    y = pilha(img, 165, [(E.titulo("ALUGA NO NATAL,", 92, (255, 255, 255)), 0),
                         (E.titulo("DEVOLVE NO ANO NOVO!", 92, DOURADO, larg_max=1000), -18),
                         (riscado(54), 14)])
    monte(img, [(MONTE[:4], 230), (MONTE[4:8], 240)], y + 30, 6)
    centro(img, E.pilula("+ 12 INDICAÇÕES PRA CEIA E PRO RÉVEILLON", 34, (255, 255, 255)), 1150)
    centro(img, E.titulo("SÓ ATÉ QUARTA, 23/12!", 66, DOURADO), 1250)
    sl = selo(190, ("SÓ", "3 DIAS!"))
    img.alpha_composite(sl.rotate(-8, expand=True, resample=Image.BICUBIC), (img.width - sl.width - 10, 440))
    return img


def antes():
    img = tela_antes()
    monte(img, [([MONTE[6], MONTE[7], MONTE[9], MONTE[11]], 190)], 1110, 0, semente=8, brilho=False)
    return img


def cartao_jogo(nome, ficha, frase, path, k):
    w, h = 940, 250
    b = E.bloco(w, h, CREME, raio=30)
    c = E.jogo(path, 205, larg=230)
    b.alpha_composite(c, (24 + (230 - c.width) // 2, (h - c.height) // 2))
    d = ImageDraw.Draw(b)
    x0 = 290
    d.text((x0, 30), nome, font=E.lilita(52 if len(nome) < 15 else 44), fill=E.MARROM)
    fp = E.pilula(ficha, 26, (VERMELHO, VERDE, E.PETROLEO)[k], cor_txt=(255, 255, 255), pad=(18, 8), ow=4, sombra=5)
    b.alpha_composite(fp, (x0, 96))
    t = E.texto(frase, 30, E.MARROM, 700, larg_max=620, alinha="lm")
    b.alpha_composite(t, (x0, 150))
    return b.rotate((0.8, -0.8, 0.6)[k], expand=True, resample=Image.BICUBIC)


def tela_indica(n):
    l1, l2, jogos = INDICA[n]
    img = fundo(1080, 1350, 40 + n)
    topo(img)
    pilha(img, 165, [(E.pilula("INDICAÇÃO DA SUA VEZ", 32, (255, 255, 255)), 0),
                     (E.titulo(l1, 78, (255, 255, 255)), 14),
                     (E.titulo(l2, 86, DOURADO, larg_max=1000), -14)])
    y = 505
    for k, (nome, ficha, frase, path) in enumerate(jogos):
        centro(img, cartao_jogo(nome, ficha, frase, path, k), y + 130)
        y += 275
    return img


def final():
    img = fundo(1080, 1350, 12)
    topo(img)
    y = pilha(img, 180, [(E.titulo("ESCOLHEU O SEU?", 96, (255, 255, 255)), 0),
                         (E.titulo("CORRE QUE É SÓ ATÉ", 66, (255, 255, 255)), 22),
                         (E.titulo("QUARTA, 23/12!", 96, DOURADO), -8)])
    monte(img, [(MONTE[:6], 190), (MONTE[6:], 190)], y + 30, 4, semente=9)
    centro(img, E.pilula("ALUGUE NA OPÇÃO DE 7 DIAS E DEVOLVA SÓ EM 2/01", 30, (255, 255, 255)), 1080)
    centro(img, E.pilula("RETIRE EM MAUÁ OU RECEBA EM CASA", 34, (255, 255, 255)), 1165)
    centro(img, E.pilula("LINK NA BIO · @SUAVEZ_BG", 38, DOURADO), 1260)
    return img


def main():
    os.makedirs(os.path.join(OUT, "stories"), exist_ok=True)
    telas = [capa(), antes(), tela2()] + [tela_indica(n) for n in range(4)] + [final()]
    for f in os.listdir(OUT):
        if f.endswith(".png"):
            os.remove(os.path.join(OUT, f))
    for k, t in enumerate(telas, 1):
        t.convert("RGB").save(os.path.join(OUT, f"{k:02d}.png"))
        story_de(t).convert("RGB").save(os.path.join(OUT, "stories", f"story_{k:02d}.png"))
    story_jogos().convert("RGB").save(os.path.join(OUT, "stories", "story_jogos.png"))
    for nome in CONTAGEM:
        story_contagem(nome).convert("RGB").save(os.path.join(OUT, "stories", f"contagem_{nome}.png"))
    # folha de conferência
    extra = [story_jogos()] + [story_contagem(n) for n in CONTAGEM]
    sh = Image.new("RGB", (5 * 370 + 10, 1600), (240, 236, 228))
    for k, t in enumerate(telas):
        sh.paste(t.convert("RGB").resize((360, 450)), (10 + (k % 4) * 370, 10 + (k // 4) * 465))
    for k, t in enumerate(extra):
        sh.paste(t.convert("RGB").resize((360, 640)), (10 + k * 370, 950))
    sh.save(os.path.join(OUT, "conferencia.jpg"), quality=88)
    print("ok", OUT)


if __name__ == "__main__":
    main()
