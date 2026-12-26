#!/usr/bin/env python3
"""Carrossel "MINHAS METAS PRA 2027" (26/dez/2026, pedido dele).

Metas escritas À MÃO numa folha de caderno de verdade (o papel/tinta realistas do diário do Tikal: `tikal-reels/papel.py`),
uma meta por tela com caixinha desenhada a caneta e um post-it "como cumprir"; no final todas as caixinhas marcadas e a
resposta: alugando jogos na Sua Vez.

    /usr/bin/python3 feed-sua-vez/metas_2027.py → feed-sua-vez/out/metas_2027/ (01..08 1080x1350 + stories/ 1080x1920)
"""
import math
import os
import random
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

ROOT = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(ROOT)
sys.path.insert(0, os.path.join(REPO, "tikal-reels"))
sys.path.insert(1, os.path.join(REPO, "assinatura-reels"))
import papel as P  # noqa: E402
import estilo as E  # noqa: E402

OUT = os.path.join(ROOT, "out", "metas_2027")
AC = os.path.join(REPO, "hobby-reels", "assets", "acervo")
W = 1080
AZUL, VERM, GRAF = P.TINTA_AZUL, P.TINTA_VERM, (58, 58, 64)

METAS = [  # (meta, post-it)
    ("Diminuir o tempo\nde tela", "Noite de jogo =\ncelular na caixa.\n2 horas sem rolar\no feed!"),
    ("Tempo de qualidade\ncom quem eu amo", "Todo mundo na\nmesma mesa,\nolhando um pro\noutro (de verdade)."),
    ("Rir mais\n(e reclamar menos)", "Tem jogo que é\nrisada garantida\ndo começo\nao fim."),
    ("Ver mais\nos amigos", "\"Bora jogar lá\nem casa?\" é o\nconvite mais fácil\ndo ano."),
    ("Aprender\ncoisas novas", "Cada jogo novo é\num desafio\ndiferente pra\ncabeça."),
    ("Gastar menos", "Alugar sai bem\nmais barato que\ncomprar todo jogo\nque dá vontade."),
]
CURTAS = ["menos tela", "tempo com quem amo", "rir mais", "ver os amigos", "aprender coisas novas", "gastar menos"]
CAIXAS = ["dixit.png", "the_mind.png", "throw_throw_burrito.png", "harmonies.png", "camel_up_second_edition.png"]


def linha(n, y0):
    """y da n-ésima linha da pauta (a folha já tem a pauta a partir de P.LINHA0)."""
    return y0 + P.LINHA0 + n * P.PASSO


def escreve(img, txt, s, x, y_base, cor=AZUL, sem=1, alpha=1.0, centro=False, entrelinha=None):
    """Escreve à mão com a base da 1ª linha em y_base (as linhas seguintes descem de entrelinha)."""
    sp, larg, alt = P.tinta(txt, s, cor, semente=sem)
    if entrelinha is not None and entrelinha != alt:
        # reescreve linha a linha para encaixar na pauta
        for i, li in enumerate(txt.split("\n")):
            escreve(img, li, s, x, y_base + i * entrelinha, cor, sem + 31 * i, alpha, centro)
        return
    xx = x - max(larg) / 2 if centro else x
    P.multiplica(img, sp, xx - 10, y_base - 18 - int(s * 0.80), alpha)
    return max(larg)


def traco(img, pts, cor=AZUL, w=5, sem=1, alpha=0.95):
    """Traço de caneta tremido (duas passadas) aplicado em multiplicar."""
    rnd = random.Random(sem)
    lay = Image.new("RGBA", img.size, (255, 255, 255, 0))
    d = ImageDraw.Draw(lay)
    for p in range(2):
        q = [(x + rnd.uniform(-1.6, 1.6), y + rnd.uniform(-1.6, 1.6)) for x, y in pts]
        d.line(q, fill=cor + (235 if p == 0 else 140,), width=w - p, joint="curve")
    lay = lay.filter(ImageFilter.GaussianBlur(0.6))
    P.multiplica(img, lay, 0, 0, alpha)


def caixinha(img, x, y, t=70, sem=1, marcada=False):
    rnd = random.Random(sem)
    c = [(x + rnd.uniform(-3, 3), y + rnd.uniform(-3, 3)), (x + t + rnd.uniform(-3, 3), y + rnd.uniform(-3, 3)),
         (x + t + rnd.uniform(-3, 3), y + t + rnd.uniform(-3, 3)), (x + rnd.uniform(-3, 3), y + t + rnd.uniform(-3, 3))]
    traco(img, c + [(c[0][0] + 6, c[0][1] + 2)], AZUL, 6, sem)
    if marcada:
        traco(img, [(x + 8, y + t * 0.50), (x + t * 0.40, y + t * 0.88), (x + t * 1.25, y - t * 0.35)], VERM, 11, sem + 5)


def estrela(img, cx, cy, r, cor=VERM, sem=1):
    pts = []
    for k in range(6):
        a = -math.pi / 2 + k * 4 * math.pi / 5
        pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    traco(img, pts, cor, 5, sem)


def sublinha(img, x0, x1, y, cor=VERM, sem=1, dupla=False):
    n = 12
    pts = [(x0 + (x1 - x0) * i / n, y + 4 * math.sin(i * 1.3 + sem)) for i in range(n + 1)]
    traco(img, pts, cor, 6, sem)
    if dupla:
        traco(img, [(x + 8, yy + 14) for x, yy in pts], cor, 5, sem + 3)


def circulo(img, cx, cy, rx, ry, cor=VERM, sem=1):
    rnd = random.Random(sem)
    pts = []
    for i in range(70):
        a = -0.3 + i / 60 * 2 * math.pi
        k = 1 + rnd.uniform(-0.03, 0.03) + 0.04 * i / 70
        pts.append((cx + rx * k * math.cos(a), cy + ry * k * math.sin(a)))
    traco(img, pts, cor, 6, sem)


def seta(img, x0, y0, x1, y1, cor=VERM, sem=1):
    mx, my = (x0 + x1) / 2 + (y1 - y0) * 0.18, (y0 + y1) / 2 - (x1 - x0) * 0.18
    pts = [((1 - t) ** 2 * x0 + 2 * (1 - t) * t * mx + t * t * x1, (1 - t) ** 2 * y0 + 2 * (1 - t) * t * my + t * t * y1)
           for t in np.linspace(0, 1, 18)]
    traco(img, pts, cor, 6, sem)
    a = math.atan2(y1 - pts[-3][1], x1 - pts[-3][0])
    for da in (2.6, -2.6):
        traco(img, [(x1 + 34 * math.cos(a + da), y1 + 34 * math.sin(a + da)), (x1, y1)], cor, 6, sem + 7)


def postit(txt, w=560, h=500, cor=(255, 226, 92), sem=1):
    """Post-it com leve degradê, ponta levantada e texto em caneta preta; devolve RGBA (com sombra)."""
    pad = 40
    im = Image.new("RGBA", (w + 2 * pad, h + 2 * pad), (0, 0, 0, 0))
    som = Image.new("L", im.size, 0)
    ImageDraw.Draw(som).polygon([(pad + 6, pad + 12), (pad + w + 6, pad + 10), (pad + w - 4, pad + h + 18),
                                 (pad + 12, pad + h + 10)], fill=120)
    im.paste((40, 30, 20, 255), (0, 0), som.filter(ImageFilter.GaussianBlur(14)))
    yy = np.linspace(0, 1, h)[:, None]
    base = np.array(cor, np.float32)[None, None] * (1.02 - 0.08 * yy[..., None]) * np.ones((h, w, 1), np.float32)
    base += np.random.default_rng(sem).normal(0, 2.0, (h, w, 1))
    nota = Image.fromarray(np.clip(np.broadcast_to(base, (h, w, 3)), 0, 255).astype(np.uint8)).convert("RGBA")
    ImageDraw.Draw(nota).rectangle((0, 0, w, 46), fill=tuple(int(c * 0.93) for c in cor) + (255,))
    sp, larg, alt = P.tinta(txt, 70, GRAF, semente=sem + 40)
    P.multiplica(nota, sp, (w - max(larg)) // 2, 58)
    im.alpha_composite(nota, (pad, pad))
    return im


def fita(w=200, h=58, ang=0):
    t = Image.new("RGBA", (w, h), (236, 224, 190, 190))
    d = ImageDraw.Draw(t)
    for x in range(0, w, 9):
        d.line((x, 0, x + 4, h), fill=(255, 255, 255, 25), width=3)
    return t.rotate(ang, expand=True, resample=Image.BICUBIC)


def folha(k, H, y0):
    """folha de caderno 1080xH; y0 = deslocamento do conteúdo (stories) mantendo a pauta alinhada."""
    f = P.folha(k)
    if H <= 1920:
        return f.crop((0, 0, W, H)).copy()
    return f


def logo(img, y0):
    lg = E.logo(150)
    img.alpha_composite(lg.rotate(-3, expand=True, resample=Image.BICUBIC), (W - lg.width - 40, y0 + 34))


def cabecalho(img, y0, k):
    escreve(img, "Metas 2027", 64, 190, linha(0, y0) - 4, VERM, sem=500 + k)
    sublinha(img, 192, 470, linha(0, y0) + 12, VERM, sem=k)
    logo(img, y0)


def capa(H=1350, y0=0):
    img = folha(1, H, y0)
    logo(img, y0)
    escreve(img, "Minhas metas", 150, 200, linha(2, y0), AZUL, sem=3)
    escreve(img, "pra 2027", 150, 300, linha(4, y0), AZUL, sem=4)
    sublinha(img, 300, 820, linha(4, y0) + 22, VERM, sem=2, dupla=True)
    estrela(img, 900, linha(3, y0) - 10, 46, VERM, 5)
    estrela(img, 205, linha(5, y0) + 40, 30, VERM, 6)
    for i, c in enumerate(CURTAS):
        y = linha(7 + i, y0)
        caixinha(img, 215, y - 52, 52, sem=20 + i)
        escreve(img, c, 80, 295, y - 2, AZUL, sem=40 + i, alpha=0.9)
    escreve(img, "(dessa vez eu cumpro!)", 70, 420, linha(13, y0) + 4, GRAF, sem=61, centro=False)
    escreve(img, "Psiu... eu sei como você", 80, 200, linha(15, y0) - 10, VERM, sem=62)
    escreve(img, "pode cumprir TODAS!", 80, 200, linha(16, y0) + 6, VERM, sem=63)
    seta(img, 840, linha(16, y0) - 30, 1010, linha(16, y0) - 10, VERM, sem=64)
    return img


def tela_meta(k, H=1350, y0=0):
    meta, dica = METAS[k]
    img = folha(10 + k, H, y0)
    cabecalho(img, y0, k)
    escreve(img, f"meta nº {k + 1}", 60, 190, linha(2, y0) - 4, GRAF, sem=70 + k)
    n_lin = meta.count("\n") + 1
    caixinha(img, 190, linha(3, y0) + 10, 80, sem=80 + k)
    tam = 118 if max(len(s) for s in meta.split("\n")) <= 16 else 92
    for i, li in enumerate(meta.split("\n")):
        escreve(img, li, tam, 300, linha(4 + 2 * i, y0), AZUL, sem=90 + 7 * k + i)
    yb = linha(4 + 2 * (n_lin - 1), y0) + 22
    # post-it com a dica, girado, colado embaixo à direita
    p = postit(dica, sem=100 + k).rotate((-4, 3, -2, 4, -3, 2)[k], expand=True, resample=Image.BICUBIC)
    px, py = W - p.width - 20, min(max(yb + 110, linha(9, y0)), y0 + 1340 - p.height)
    escreve(img, "como cumprir:", 66, 190, py - 6, VERM, sem=110 + k)
    seta(img, 260, py + 30, px + 50, py + 200, VERM, sem=120 + k)
    img.alpha_composite(p, (px, py))
    f = fita(170, 50, 8)
    img.alpha_composite(f, (px + p.width // 2 - f.width // 2, py + 18))
    return img


def final(H=1350, y0=0):
    img = folha(30, H, y0)
    cabecalho(img, y0, 9)
    escreve(img, "Spoiler: dá pra cumprir", 84, 190, linha(2, y0), AZUL, sem=200)
    escreve(img, "TODAS de uma vez...", 84, 190, linha(3, y0) + 18, AZUL, sem=201)
    sublinha(img, 190, 400, linha(3, y0) + 36, VERM, sem=7)
    for i, c in enumerate(CURTAS):
        col, row = i % 2, i // 2
        x, y = 190 + col * 450, linha(5 + row, y0) + 4
        caixinha(img, x, y - 44, 40, sem=210 + i, marcada=True)
        escreve(img, c, 48 if len(c) < 15 else 42, x + 62, y - 4, AZUL, sem=220 + i, alpha=0.9)
    escreve(img, "...alugando jogos de", 92, 230, linha(9, y0) + 8, VERM, sem=230)
    escreve(img, "tabuleiro na Sua Vez!", 92, 230, linha(10, y0) + 36, VERM, sem=231)
    circulo(img, 600, linha(10, y0) - 30, 420, 150, VERM, sem=8)
    # caixas "coladas" com fita no pé da página
    rnd = random.Random(3)
    x = 170
    for nome in CAIXAS:
        c = E.jogo(os.path.join(AC, nome), 150, larg=150)
        r = c.rotate(rnd.uniform(-7, 7), expand=True, resample=Image.BICUBIC)
        img.alpha_composite(r, (x, linha(12, y0) - 14 + rnd.randint(-8, 8)))
        x += 172
    escreve(img, "retire em Mauá ou receba em casa · link na bio", 50, 190, linha(15, y0) + 2, GRAF, sem=240)
    escreve(img, "Comenta: qual é a sua meta nº 1?", 66, 190, linha(16, y0) + 14, AZUL, sem=241)
    return img


def story(fn, k):
    # conteúdo deslocado 5 linhas da pauta (320 px) pra ficar no meio do story
    return fn(H=1920, y0=5 * P.PASSO)


def main():
    os.makedirs(os.path.join(OUT, "stories"), exist_ok=True)
    fns = [capa] + [(lambda k: (lambda H=1350, y0=0: tela_meta(k, H, y0)))(k) for k in range(len(METAS))] + [final]
    sh = Image.new("RGB", (4 * 270 + 10, 2 * 340 + 10), (240, 236, 228))
    for k, fn in enumerate(fns, 1):
        t = fn()
        t.convert("RGB").save(os.path.join(OUT, f"{k:02d}.png"))
        story(fn, k).convert("RGB").save(os.path.join(OUT, "stories", f"story_{k:02d}.png"))
        sh.paste(t.convert("RGB").resize((260, 325)), (10 + ((k - 1) % 4) * 270, 10 + ((k - 1) // 4) * 340))
    sh.save(os.path.join(OUT, "conferencia.jpg"), quality=88)
    print("ok", OUT)


if __name__ == "__main__":
    main()
