#!/usr/bin/env python3
"""Carrossel "FRASES QUE SERVEM NA CEIA E NO JOGO" (22/dez/2026).

Conceito: BALÃO DE FALA gigante com a frase + dois cartões embaixo dizendo o que ela quer dizer NA CEIA (vermelho)
e NO JOGO (petróleo). Fundo verde-pinheiro com flocos e pisca-pisca no alto. Identidade da Jéssica (Lilita + Figtree,
contorno marrom, sombra sólida). Final com "TÁ NA SUA VEZ!" e a promoção (só até 23/12).

    /usr/bin/python3 feed-sua-vez/frases_natal.py → feed-sua-vez/out/frases_natal/ (01..10 1080x1080 + stories/)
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

OUT = os.path.join(ROOT, "out", "frases_natal")
EMOJI = "/usr/share/fonts/truetype/noto/NotoColorEmoji.ttf"
S = 1080
PINHO = (16, 82, 54)
VERMELHO = (196, 32, 42)
CREME = (255, 248, 234)
DOURADO = (255, 199, 31)
BR = (255, 255, 255)
AC = os.path.join(REPO, "hobby-reels", "assets", "acervo")

FRASES = [  # (frase com \n, na ceia, no jogo)
    ("NINGUÉM COMEÇA\nANTES DE TODO\nMUNDO SENTAR!", "O pernil esfriando enquanto a tia procura o celular.",
     "O jogo montado há 20 minutos e alguém foi no banheiro."),
    ("PODE EXPLICAR\nDE NOVO?", "A receita da farofa da vó (pela quinta vez).",
     "A regra que você já explicou três vezes."),
    ("ISSO FOI\nROUBO!", "O amigo secreto que trocou o presente na última hora.",
     "Aquela carta que saiu do nada e virou o jogo."),
    ("NÃO VALE\nOLHAR!", "Os presentes debaixo da árvore antes da meia-noite.",
     "As cartas na mão do vizinho."),
    ("AINDA CABE\nMAIS UM.", "Mais um pratinho de pavê.", "Mais um jogador na mesa."),
    ("QUEM VAI\nCORTAR?", "O pernil, o chester ou o panetone.", "O baralho, antes de distribuir."),
    ("SÓ MAIS UMA,\nEU JURO.", "Mais uma rabanada.", "Mais uma partida (já são 2 da manhã)."),
    ("CALMA, AINDA\nNÃO ACABOU!", "Ainda tem a sobremesa.", "Ainda falta a contagem final dos pontos."),
]

MONTE = [os.path.join(AC, n) for n in ("hitster.png", "dixit_disney_edition.png", "passaporte_mundo.png",
                                        "spyfall.png", "wingspan.png", "flamecraft.png")]


def emoji(ch, size):
    from PIL import ImageFont
    f = ImageFont.truetype(EMOJI, 109)
    im = Image.new("RGBA", (180, 180), (0, 0, 0, 0))
    ImageDraw.Draw(im).text((10, 10), ch, font=f, embedded_color=True)
    im = im.crop(im.getbbox())
    return im.resize((int(size), max(2, int(im.height * size / im.width))), Image.LANCZOS)


def floco(d, x, y, r, cor):
    for k in range(6):
        a = k * math.pi / 3
        d.line((x, y, x + r * math.cos(a), y + r * math.sin(a)), fill=cor, width=max(2, r // 7))


def fundo(W, H, semente=1):
    rnd = random.Random(semente)
    img = Image.new("RGBA", (W, H), PINHO + (255,))
    # vinheta leve
    v = Image.new("L", (W, H), 0)
    ImageDraw.Draw(v).ellipse((-W * 0.2, -H * 0.15, W * 1.2, H * 1.15), fill=255)
    v = v.filter(ImageFilter.GaussianBlur(160))
    esc = Image.new("RGBA", (W, H), (8, 46, 30, 255))
    img = Image.composite(img, esc, v)
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    for _ in range(int(W * H / 26000)):
        x, y = rnd.uniform(0, W), rnd.uniform(90, H)
        floco(d, x, y, rnd.choice((8, 12, 16, 22)), (255, 255, 255, rnd.choice((40, 60, 85))))
    img.alpha_composite(lay)
    luzes(img)
    return img


def luzes(img):
    """pisca-pisca em duas barrigas no alto."""
    W = img.width
    d = ImageDraw.Draw(img)
    cores = [(255, 70, 70), DOURADO, (90, 210, 255), (120, 230, 120), (255, 150, 220)]
    pts = []
    for k in range(2):
        x0, x1 = k * W / 2 - 20, (k + 1) * W / 2 + 20
        for i in range(41):
            t = i / 40
            pts.append((x0 + (x1 - x0) * t, 18 + 46 * math.sin(math.pi * t)))
    d.line(pts, fill=(30, 40, 30), width=4)
    gl = Image.new("RGBA", img.size, (0, 0, 0, 0))
    g = ImageDraw.Draw(gl)
    for n, i in enumerate(range(3, len(pts), 7)):
        x, y = pts[i]
        c = cores[n % len(cores)]
        g.ellipse((x - 26, y - 10, x + 26, y + 42), fill=c + (110,))
    img.alpha_composite(gl.filter(ImageFilter.GaussianBlur(14)))
    for n, i in enumerate(range(3, len(pts), 7)):
        x, y = pts[i]
        c = cores[n % len(cores)]
        d.rectangle((x - 5, y, x + 5, y + 9), fill=(60, 60, 60))
        d.ellipse((x - 10, y + 7, x + 10, y + 33), fill=c, outline=(40, 30, 20), width=2)
        d.ellipse((x - 5, y + 11, x - 1, y + 17), fill=(255, 255, 255))


def centro(img, im, cy):
    img.alpha_composite(im, ((img.width - im.width) // 2, int(cy - im.height / 2)))


def topo(img):
    lg = E.logo(170)
    img.alpha_composite(lg, (img.width - lg.width - 30, 92))


def balao(txt, w=920, h=360):
    """balão de fala creme com rabicho e a frase dentro."""
    sh = 12
    im = Image.new("RGBA", (w + sh + 4, h + 90 + sh), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    rabo = [(150, h - 10), (110, h + 80), (270, h - 10)]
    for dx, fill in ((sh, E.MARROM), (0, CREME)):
        d.rounded_rectangle((dx, dx, w + dx, h + dx), 60, fill=fill, outline=E.MARROM, width=7)
        d.polygon([(x + dx, y + dx) for x, y in rabo], fill=fill)
    d.line([rabo[0], rabo[1], rabo[2]], fill=E.MARROM, width=7, joint="curve")
    d.line((158, h - 10, 262, h - 10), fill=CREME, width=10)
    # aspas
    f = E.lilita(150)
    d.text((30, 0), "“", font=f, fill=VERMELHO)
    d.text((w - 30, h + 10), "”", font=f, fill=VERMELHO, anchor="rb")
    t = E.titulo(txt, 82, E.MARROM, contorno=E.MARROM, sw=0, sombra=0, larg_max=w - 230)
    im.alpha_composite(t, ((w - t.width) // 2, (h - t.height) // 2 + 6))
    return im


def cartao(rotulo, icone, txt, cor):
    w, h = 450, 330
    b = E.bloco(w, h, BR, raio=30)
    d = ImageDraw.Draw(b)
    d.rounded_rectangle((4, 4, w - 4, 92), 28, fill=cor)
    d.rectangle((4, 60, w - 4, 92), fill=cor)
    d.line((4, 92, w - 4, 92), fill=E.MARROM, width=6)
    d.rounded_rectangle((0, 0, w, h), 30, outline=E.MARROM, width=7)
    ic = emoji(icone, 54)
    tt = E.titulo(rotulo, 46, BR, sw=4, sombra=4)
    tot = ic.width + 14 + tt.width
    x = (w - tot) // 2
    b.alpha_composite(ic, (x, 48 - ic.height // 2))
    b.alpha_composite(tt, (x + ic.width + 14, 50 - tt.height // 2))
    t = E.texto(txt, 40, E.MARROM, 700, larg_max=w - 56)
    b.alpha_composite(t, ((w - t.width) // 2, 92 + (h - 92 - t.height) // 2))
    return b


def tela_frase(k):
    frase, ceia, jogo = FRASES[k]
    img = fundo(S, S, 10 + k)
    topo(img)
    p = E.pilula("SERVE NA CEIA E NO JOGO", 30, DOURADO)
    img.alpha_composite(p.rotate(2, expand=True, resample=Image.BICUBIC), (34, 112))
    b = balao(frase)
    img.alpha_composite(b, ((S - b.width) // 2, 210))
    c1 = cartao("NA CEIA", "🎄", ceia, VERMELHO).rotate(1.5, expand=True, resample=Image.BICUBIC)
    c2 = cartao("NO JOGO", "🎲", jogo, E.PETROLEO).rotate(-1.5, expand=True, resample=Image.BICUBIC)
    img.alpha_composite(c1, (50, 680))
    img.alpha_composite(c2, (S - c2.width - 42, 680))
    return img


def capa():
    img = fundo(S, S, 3)
    topo(img)
    y = 215
    for txt, s, cor in (("FRASES QUE", 100, BR), ("SERVEM NA CEIA", 100, DOURADO), ("E NO JOGO", 100, BR)):
        t = E.titulo(txt, s, cor, larg_max=980)
        centro(img, t, y)
        y += t.height - 18
    ic1, ic2 = emoji("🎄", 120), emoji("🎲", 110)
    img.alpha_composite(ic1.rotate(-10, expand=True, resample=Image.BICUBIC), (80, 660))
    img.alpha_composite(ic2.rotate(12, expand=True, resample=Image.BICUBIC), (S - 210, 675))
    b = balao("NÃO VALE\nOLHAR!", 560, 230)
    img.alpha_composite(b.rotate(-2, expand=True, resample=Image.BICUBIC), ((S - b.width) // 2 - 10, 600))
    centro(img, E.pilula("(e você vai usar todas no fim de ano)", 32, BR), 985)
    return img


def final():
    img = fundo(S, S, 30)
    topo(img)
    centro(img, E.texto("E a frase mais importante de todas:", 40, BR, 800, larg_max=900), 250)
    b = balao("TÁ NA\nSUA VEZ!", 700, 250)
    img.alpha_composite(b, ((S - b.width) // 2, 300))
    # fileira de caixas
    cx = [E.jogo(p, 170, larg=165) for p in MONTE]
    gap = 10
    larg = sum(c.width for c in cx) + gap * (len(cx) - 1)
    x = (S - larg) // 2
    rnd = random.Random(4)
    for c in cx:
        r = c.rotate(rnd.uniform(-6, 6), expand=True, resample=Image.BICUBIC)
        img.alpha_composite(r, (x - (r.width - c.width) // 2, 660 + rnd.randint(-8, 8)))
        x += c.width + gap
    centro(img, E.pilula("QUAL DESSAS VOCÊ MAIS FALA? COMENTA!", 32, DOURADO), 885)
    centro(img, E.pilula("ALUGA NA SUA VEZ · LINK NA BIO", 32, BR), 975)
    return img


def story_de(tela, k):
    st = fundo(1080, 1920, 50 + k)
    st.alpha_composite(tela.convert("RGBA"), (0, 420))
    return st


def main():
    os.makedirs(os.path.join(OUT, "stories"), exist_ok=True)
    telas = [capa()] + [tela_frase(k) for k in range(len(FRASES))] + [final()]
    sh = Image.new("RGB", (5 * 330 + 10, 2 * 330 + 10), (240, 236, 228))
    for k, t in enumerate(telas, 1):
        t.convert("RGB").save(os.path.join(OUT, f"{k:02d}.png"))
        story_de(t, k).convert("RGB").save(os.path.join(OUT, "stories", f"story_{k:02d}.png"))
        sh.paste(t.convert("RGB").resize((320, 320)), (10 + ((k - 1) % 5) * 330, 10 + ((k - 1) // 5) * 330))
    sh.save(os.path.join(OUT, "conferencia.jpg"), quality=88)
    print("ok", OUT)


if __name__ == "__main__":
    main()
