#!/usr/bin/env python3
"""Stories "qual jogo levar pra CEIA de Natal" (12/dez, pedido da Jéssica): 3 telas 1080x1920, acolhedor e natalino
sem exagero (creme quente, pisca-pisca, 2 bolinhas penduradas, estrelinhas discretas), texto GRANDE e espaço LIVRE
embaixo (y ≈ 1330–1760) para enquete/caixinha. Sem citar evento.

    /usr/bin/python3 story_ceia.py   # out/story_ceia/0{1,2,3}.png
"""
import os
import random
import sys

from PIL import Image, ImageDraw, ImageFilter

ROOT = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(ROOT)
sys.path.insert(0, os.path.join(REPO, "assinatura-reels"))
sys.path.insert(0, os.path.join(REPO, "comum"))
import estilo as E  # noqa: E402
import natal_familia as NF  # noqa: E402
from motor import emoji  # noqa: E402

OUT = os.path.join(ROOT, "out", "story_ceia")
W, H = 1080, 1920
MAR, BR = E.MARROM, E.BRANCO
VERM, VERDE, DOURADO = (196, 40, 46), (30, 110, 64), (226, 172, 52)
LIVRE = (1480, 1760)          # espaço do adesivo (enquete / caixinha)
CX = os.path.join(REPO, "gravados-reels", "assets", "lista")


def fundo(seed):
    y = Image.linear_gradient("L").resize((W, H))
    a = Image.new("RGB", (W, H), (255, 247, 233))
    b = Image.new("RGB", (W, H), (246, 230, 208))
    img = Image.composite(b, a, y).convert("RGBA")
    d = ImageDraw.Draw(img)
    r = random.Random(seed)
    for _ in range(70):                                   # estrelinhas/pontinhos discretos
        x, yy = r.uniform(0, W), r.uniform(180, H)
        if LIVRE[0] - 40 < yy < LIVRE[1] + 40 and 120 < x < W - 120:
            continue
        c = r.choice([(232, 196, 120), (220, 170, 150), (180, 205, 170)])
        s = r.uniform(3, 7)
        if r.random() < 0.35:
            d.line([(x - s * 1.6, yy), (x + s * 1.6, yy)], fill=c, width=3)
            d.line([(x, yy - s * 1.6), (x, yy + s * 1.6)], fill=c, width=3)
        else:
            d.ellipse((x - s / 2, yy - s / 2, x + s / 2, yy + s / 2), fill=c)
    NF.luzes(img)
    for x, comp, cor, raio in ((95, 330, VERM, 46), (W - 95, 250, VERDE, 40)):   # bolinhas penduradas
        d = ImageDraw.Draw(img)
        d.line([(x, 60), (x, comp)], fill=DOURADO, width=4)
        bo = NF.bola(raio, cor)
        img.alpha_composite(bo, (int(x - bo.width / 2), int(comp - (bo.height - raio * 2 - 40) - 22)))
    E.cola(img, E.logo(230), W / 2, 300, 0, 1, 1)
    return img


def titulo(txt, s, cor=VERM, larg=980):
    return E.titulo(txt, s, cor, larg_max=larg)


def apoio(img, txt, y, s=58, emo=None, cor=MAR):
    t = E.texto(txt, s, cor, 800, larg_max=None if "\n" in txt else 900, entre=1.22)
    E.cola(img, t, W / 2, y, 0, 1, 1)
    if emo:
        e = emoji(emo, s * 1.25)
        img.alpha_composite(e, (int(W / 2 - e.width / 2), int(y + t.height / 2 + 14)))


def tela1():
    img = fundo(1)
    E.cola(img, titulo("SUA FAMÍLIA\nNA CEIA É\nQUAL TIPO?", 150), W / 2, 700, -1.5, 1, 1)
    apoio(img, "Responde aqui embaixo que eu\nte indico o jogo certo", 1090, emo="👇")
    return img


def cartao(pergunta, jogo, arq, cor, h, s_perg, s_jogo, w=960):
    """Cartão deitado: caixa à esquerda, pergunta + nome do jogo à direita."""
    c = E.bloco(w, h, (255, 252, 245), raio=36, ow=6, sombra=12)
    cw = int(h * 0.82)
    E.cola(c, NF.caixa(arq, h - 70, wmax=cw), 40 + cw / 2, h / 2, -3, 1, 1)
    xt = 40 + cw + (w - 40 - cw) / 2
    t = E.titulo(pergunta, s_perg, MAR, contorno=MAR, sw=0, sombra=0, larg_max=w - cw - 120)
    p = E.pilula(jogo, s_jogo, cor, BR, fonte_titulo=True)
    tot = t.height + 24 + p.height
    E.cola(c, t, xt, h / 2 - tot / 2 + t.height / 2, 0, 1, 1)
    E.cola(c, p, xt, h / 2 + tot / 2 - p.height / 2, 0, 1, 1)
    return c


def tela2():
    img = fundo(2)
    E.cola(img, cartao("FAMÍLIA\nCOMPETITIVA\nE MUSICAL?", "HITSTER", os.path.join(CX, "hitster.png"), VERM,
                       500, 74, 76), W / 2, 700, -1.5, 1, 1)
    E.cola(img, cartao("FAMÍLIA\nCRIATIVA?", "DIXIT", os.path.join(CX, "dixit.png"), E.PETROLEO,
                       340, 60, 58, w=860), W / 2, 1150, 1.5, 1, 1)
    apoio(img, "Para alugar e testar em casa,\ncom retirada em Mauá ou entrega", 1395, s=44)
    return img


def tela3():
    img = fundo(3)
    E.cola(img, titulo("QUANTAS\nPESSOAS VÃO\nESTAR NA SUA\nCEIA?", 132), W / 2, 720, -1.5, 1, 1)
    apoio(img, "Me conta aqui que eu indico um jogo\npara o tamanho da sua turma", 1140, emo="🎲")
    return img


def main():
    os.makedirs(OUT, exist_ok=True)
    for k, f in enumerate((tela1, tela2, tela3), 1):
        f().convert("RGB").save(os.path.join(OUT, f"0{k}.png"))
    print("ok", OUT)


if __name__ == "__main__":
    main()
