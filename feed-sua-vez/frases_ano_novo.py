#!/usr/bin/env python3
"""Carrossel "FRASES QUE SERVEM NA VIRADA E NO JOGO" (26/dez/2026): o frases_natal.py adaptado pro Ano Novo.

Mesmo conceito (balão de fala + cartões "na virada" × "no jogo"), fundo AZUL-NOITE com fogos e brilhos dourados no
lugar do verde-pinheiro com flocos; cartão da virada em magenta com 🥂.

    /usr/bin/python3 feed-sua-vez/frases_ano_novo.py → feed-sua-vez/out/frases_ano_novo/
"""
import math
import os
import random

from PIL import Image, ImageDraw, ImageFilter

import frases_natal as F

NOITE = (16, 22, 58)
MAGENTA = (176, 40, 128)
F.OUT = os.path.join(F.ROOT, "out", "frases_ano_novo")
F.VERMELHO = MAGENTA  # aspas do balão e cartão "NA VIRADA"

F.FRASES = [
    ("NINGUÉM COMEÇA\nANTES DE TODO\nMUNDO SENTAR!", "A ceia pronta às 11 da noite e o primo ainda no banho.",
     "O jogo montado há 20 minutos e alguém foi no banheiro."),
    ("PODE EXPLICAR\nDE NOVO?", "A simpatia das sete ondas (e por que tem que ser sete).",
     "A regra que você já explicou três vezes."),
    ("ISSO FOI\nROUBO!", "Alguém começou a contagem regressiva 10 segundos antes.",
     "Aquela carta que saiu do nada e virou o jogo."),
    ("NÃO VALE\nOLHAR!", "A lista de metas de 2027 do seu irmão.", "As cartas na mão do vizinho."),
    ("AINDA CABE\nMAIS UM.", "Mais um pratinho de lentilha (pra dar sorte).", "Mais um jogador na mesa."),
    ("QUEM VAI\nCOMEÇAR?", "O primeiro abraço da meia-noite.", "A primeira jogada da partida."),
    ("SÓ MAIS UMA,\nEU JURO.", "Mais uma uva (são doze!).", "Mais uma partida (já são 3 da manhã)."),
    ("CALMA, AINDA\nNÃO ACABOU!", "Ainda faltam 10 segundos pra 2027.", "Ainda falta a contagem final dos pontos."),
    ("ANO QUE VEM\nEU GANHO!", "A promessa de academia que volta todo ano.",
     "O que todo mundo que perdeu fala depois da partida."),
]

OURO = [(255, 199, 31), (255, 226, 130), (255, 255, 255), (255, 150, 220), (120, 220, 255)]


def fogos(d, x, y, r, cor, n, larg):
    for k in range(n):
        a = k * 2 * math.pi / n
        d.line((x + r * 0.35 * math.cos(a), y + r * 0.35 * math.sin(a), x + r * math.cos(a), y + r * math.sin(a)),
               fill=cor, width=larg)
        d.ellipse((x + r * math.cos(a) - larg, y + r * math.sin(a) - larg,
                   x + r * math.cos(a) + larg, y + r * math.sin(a) + larg), fill=cor)


def fundo(W, H, semente=1):
    rnd = random.Random(semente)
    img = Image.new("RGBA", (W, H), (40, 34, 96, 255))
    v = Image.new("L", (W, H), 0)
    ImageDraw.Draw(v).ellipse((-W * 0.2, -H * 0.15, W * 1.2, H * 1.15), fill=255)
    v = v.filter(ImageFilter.GaussianBlur(170))
    img = Image.composite(img, Image.new("RGBA", (W, H), NOITE + (255,)), v)
    # fogos borrados (brilho) + nítidos, só nas bordas
    for blur, alfa in ((18, 120), (0, 150)):
        lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(lay)
        r2 = random.Random(semente * 7)
        for _ in range(max(4, int(W * H / 260000))):
            lado = r2.random()
            x = r2.uniform(-40, 150) if lado < 0.5 else r2.uniform(W - 150, W + 40)
            y = r2.uniform(60, H - 60)
            fogos(d, x, y, r2.uniform(70, 130), r2.choice(OURO) + (alfa,), r2.choice((12, 14, 16)), 4)
        img.alpha_composite(lay.filter(ImageFilter.GaussianBlur(blur)) if blur else lay)
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    for _ in range(int(W * H / 9000)):
        x, y = rnd.uniform(0, W), rnd.uniform(0, H)
        r = rnd.choice((1.5, 2, 3, 4))
        d.ellipse((x - r, y - r, x + r, y + r), fill=rnd.choice(OURO) + (rnd.choice((70, 110, 160)),))
    img.alpha_composite(lay)
    serpentina(img, rnd)
    return img


def serpentina(img, rnd):
    """confete dourado caindo no alto (no lugar do pisca-pisca)."""
    d = ImageDraw.Draw(img)
    W = img.width
    for _ in range(int(W / 14)):
        x, y = rnd.uniform(0, W), rnd.uniform(0, 80)
        a = rnd.uniform(0, math.pi)
        c = rnd.choice(OURO)
        dx, dy = 11 * math.cos(a), 11 * math.sin(a)
        d.line((x - dx, y - dy, x + dx, y + dy), fill=c, width=6)


F.fundo = fundo

_tela = F.tela_frase


def tela_frase(k):
    # mesma tela, com "NA VIRADA" 🥂 no cartão da esquerda
    frase, ceia, jogo = F.FRASES[k]
    img = fundo(F.S, F.S, 10 + k)
    F.topo(img)
    p = F.E.pilula("SERVE NA VIRADA E NO JOGO", 30, F.DOURADO)
    img.alpha_composite(p.rotate(2, expand=True, resample=Image.BICUBIC), (34, 112))
    b = F.balao(frase)
    img.alpha_composite(b, ((F.S - b.width) // 2, 210))
    c1 = F.cartao("NA VIRADA", "🥂", ceia, MAGENTA).rotate(1.5, expand=True, resample=Image.BICUBIC)
    c2 = F.cartao("NO JOGO", "🎲", jogo, F.E.PETROLEO).rotate(-1.5, expand=True, resample=Image.BICUBIC)
    img.alpha_composite(c1, (50, 680))
    img.alpha_composite(c2, (F.S - c2.width - 42, 680))
    return img


def capa():
    S, E = F.S, F.E
    img = fundo(S, S, 3)
    F.topo(img)
    y = 215
    for txt, cor in (("FRASES QUE", F.BR), ("SERVEM NA VIRADA", F.DOURADO), ("E NO JOGO", F.BR)):
        t = E.titulo(txt, 100, cor, larg_max=980)
        F.centro(img, t, y)
        y += t.height - 18
    ic1, ic2 = F.emoji("🥂", 120), F.emoji("🎲", 110)
    img.alpha_composite(ic1.rotate(-10, expand=True, resample=Image.BICUBIC), (80, 660))
    img.alpha_composite(ic2.rotate(12, expand=True, resample=Image.BICUBIC), (S - 210, 675))
    b = F.balao("SÓ MAIS UMA,\nEU JURO.", 600, 250)
    img.alpha_composite(b.rotate(-2, expand=True, resample=Image.BICUBIC), ((S - b.width) // 2 - 10, 590))
    F.centro(img, E.pilula("(e você vai usar todas no Réveillon)", 32, F.BR), 985)
    return img


F.tela_frase = tela_frase
F.capa = capa

if __name__ == "__main__":
    F.main()
