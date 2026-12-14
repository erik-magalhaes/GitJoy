"""Carrossel "COISAS QUE CUSTAM MAIS DO QUE ALUGAR UM JOGO" (dez/2026) — versão SÓ TIPOGRAFIA.

Conceito ENCARTE DE SUPERMERCADO: amarelo com raios, faixa vermelha, letras gigantes condensadas (Anton), estrela
de oferta vermelha "CUSTA MAIS QUE R$ 24,99". Preços do site novo (Rejoy, 14/dez): Pocket R$ 12,99 / 5 dias,
Família R$ 24,99 / 5 dias. As coisas da noite NÃO têm preço escrito (varia; só "custa mais que").

    python3 mais_caro.py      # out/mais_caro/01..08.png + stories/
"""
import math
import os
import random
import sys

from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(ROOT)
sys.path.insert(0, os.path.join(REPO, "assinatura-reels"))
import estilo as E  # noqa: E402

OUT = os.path.join(ROOT, "out", "mais_caro")
W, H = 1080, 1350
MARROM, BRANCO, AMARELO, PETROLEO, LARANJA = E.MARROM, E.BRANCO, E.AMARELO, E.PETROLEO, E.LARANJA
AMAR2 = (250, 184, 10)
VERM = (214, 38, 38)
ANTON = os.path.join(REPO, "comum", "fontes", "Anton-Regular.ttf")
_R = lambda *p: os.path.join(REPO, *p)  # noqa: E731
FAMILIA = "R$ 24,99"
POCKET = "R$ 12,99"

ITENS = [
    ("UMA PIZZA GRANDE\nNO DELIVERY", "E some em 15 minutos."),
    ("PIPOCA + REFRI\nNO CINEMA", "E isso sem contar o ingresso."),
    ("UM LANCHE COM\nBATATA NO APP", "Mais a taxa de entrega…"),
    ("UMA PORÇÃO DE\nBATATA NO BAR", "E ainda divide com a mesa toda."),
    ("DUAS RODADAS\nDE CHOPP", "Pra duas pessoas, olhe lá."),
]


def anton(s):
    return ImageFont.truetype(ANTON, int(s))


def grande(txt, larg, s=200, cor=MARROM, contorno=BRANCO, sw=10, sombra=10, entre=1.0):
    """Letras condensadas gigantes, centralizadas, que encolhem até caber em `larg`."""
    linhas = txt.split("\n")
    d0 = ImageDraw.Draw(Image.new("L", (1, 1)))
    while max(d0.textlength(l, font=anton(s)) for l in linhas) > larg - 2 * sw and s > 30:
        s -= 4
    f = anton(s)
    lh = s * 1.13 * entre
    w = int(max(d0.textlength(l, font=f) for l in linhas) + 2 * sw + sombra + 10)
    h = int(lh * len(linhas) + 2 * sw + sombra + s * 0.15)
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    for k, l in enumerate(linhas):
        y = sw + lh * k + lh / 2
        d.text((w / 2 + sombra, y + sombra), l, font=f, fill=MARROM, anchor="mm", stroke_width=sw, stroke_fill=MARROM)
        d.text((w / 2, y), l, font=f, fill=cor, anchor="mm", stroke_width=sw, stroke_fill=contorno)
    return im


def fundo(semente=1):
    """Amarelo de encarte com raios saindo do meio e pontinhos de meio-tom nos cantos."""
    img = Image.new("RGBA", (W, H), AMARELO + (255,))
    d = ImageDraw.Draw(img)
    cx, cy = W / 2, H * 0.48
    n = 28
    for k in range(n):
        if k % 2:
            continue
        a0, a1 = 2 * math.pi * k / n, 2 * math.pi * (k + 1) / n
        d.polygon([(cx, cy), (cx + 2000 * math.cos(a0), cy + 2000 * math.sin(a0)),
                   (cx + 2000 * math.cos(a1), cy + 2000 * math.sin(a1))], fill=AMAR2)
    for y in range(0, H, 26):
        for x in range(0, W, 26):
            r = max(0.0, 1 - math.hypot(x - cx, y - cy) / 900)
            rr = (1 - r) * 5.5 - 2.2
            if rr > 0.6:
                d.ellipse((x - rr, y - rr, x + rr, y + rr), fill=(238, 160, 8))
    return img


def faixa(img, txt):
    d = ImageDraw.Draw(img)
    d.rectangle((0, 0, W, 150), fill=VERM)
    d.rectangle((0, 150, W, 162), fill=MARROM)
    t = grande(txt, W - 300, 70, BRANCO, MARROM, sw=5, sombra=5)
    img.alpha_composite(t, (int(70), int(78 - t.height / 2)))
    E.cola(img, E.logo(170), W - 120, 80, rot=4)


def estrela(l1, preco, l2, r=245, cor=VERM, rot=-9):
    pts = 24
    S = int(r * 2 + 60)
    im = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    c = S / 2 - 8

    def poli(dx, dy, rr):
        return [(c + dx + (rr if k % 2 == 0 else rr * 0.84) * math.cos(math.pi * k / pts),
                 c + dy + (rr if k % 2 == 0 else rr * 0.84) * math.sin(math.pi * k / pts)) for k in range(2 * pts)]
    d.polygon(poli(14, 14, r), fill=MARROM)
    d.polygon(poli(0, 0, r), fill=cor, outline=MARROM, width=8)
    d.text((c, c - r * 0.42), l1, font=E.fig(int(r * 0.15), 900), fill=BRANCO, anchor="mm")
    d.text((c, c + r * 0.02), preco, font=anton(r * 0.46), fill=AMARELO, anchor="mm", stroke_width=6,
           stroke_fill=MARROM)
    d.text((c, c + r * 0.44), l2, font=E.fig(int(r * 0.12), 900), fill=BRANCO, anchor="mm")
    return im.rotate(rot, expand=True, resample=Image.BICUBIC)


def rodape(img, txt):
    p = E.pilula(txt, 34, BRANCO, MARROM)
    img.alpha_composite(p, (int(W / 2 - p.width / 2), H - 60 - p.height))


def seta(img, x, y, s=60, cor=MARROM):
    d = ImageDraw.Draw(img)
    d.polygon([(x, y - s * 0.22), (x + s * 0.55, y - s * 0.22), (x + s * 0.55, y - s * 0.5), (x + s, y),
               (x + s * 0.55, y + s * 0.5), (x + s * 0.55, y + s * 0.22), (x, y + s * 0.22)], fill=cor)


def capa():
    img = fundo(1)
    E.cola(img, E.logo(250), W / 2, 110)
    t = grande("COISAS QUE\nCUSTAM MAIS\nDO QUE ALUGAR\nUM JOGO", 900, 165)
    img.alpha_composite(t, (int(W / 2 - t.width / 2), 210))
    y = 210 + t.height + 4
    s = E.texto("(e duram bem menos)", 54, MARROM, 900)
    img.alpha_composite(s, (int(W / 2 - s.width / 2), y))
    E.cola(img, estrela("JOGO A PARTIR DE", POCKET, "POR 5 DIAS", r=150), 840, 1185)
    p = E.pilula("ARRASTA", 46, VERM, BRANCO, fonte_titulo=True)
    img.alpha_composite(p, (90, 1160))
    seta(img, 90 + p.width + 26, 1160 + p.height / 2 - 4, 70)
    return img


def tela_item(k, nome, piada):
    img = fundo(k + 2)
    faixa(img, "MAIS CARO QUE ALUGAR UM JOGO")
    n = E.pilula(f"Nº {k + 1}", 44, MARROM, AMARELO, fonte_titulo=True)
    t = grande(nome, 980, 210)
    s = E.texto(piada, 54, MARROM, 900, larg_max=900)
    r = 230
    total = n.height + 20 + t.height + 10 + s.height + 40 + 2 * r
    y = 162 + (H - 162 - total) / 2
    img.alpha_composite(n, (int(W / 2 - n.width / 2), int(y)))
    y += n.height + 20
    img.alpha_composite(t, (int(W / 2 - t.width / 2), int(y)))
    y += t.height + 10
    img.alpha_composite(s, (int(W / 2 - s.width / 2), int(y)))
    y += s.height + 40
    E.cola(img, estrela("CUSTA MAIS QUE", FAMILIA, "O ALUGUEL DE UM JOGO", r=r), W / 2, y + r - 10,
           rot=(-8, 7)[k % 2])
    return img


def etiqueta(preco, sub):
    w, h = 330, 150
    im = E.bloco(w, h, BRANCO, raio=22, ow=6, sombra=8)
    d = ImageDraw.Draw(im)
    d.ellipse((20, h / 2 - 12, 44, h / 2 + 12), fill=AMARELO, outline=MARROM, width=4)
    d.text((w / 2 + 18, h * 0.40), preco, font=anton(70), fill=VERM, anchor="mm")
    d.text((w / 2 + 18, h * 0.80), sub, font=E.fig(28, 900), fill=MARROM, anchor="mm")
    return im


def tela_jogo():
    img = fundo(9)
    faixa(img, "E O ALUGUEL DO JOGO?")
    t = grande("FICA 5 DIAS\nCOM VOCÊ!", 900, 170, BRANCO, MARROM)
    img.alpha_composite(t, (int(W / 2 - t.width / 2), 200))
    y = 200 + t.height
    for cx, rot, path in ((300, -6, "hobby-reels/assets/caixas/santorini.png"),
                          (780, 6, "hobby-reels/assets/caixas/dixit.png")):
        j = E.jogo(_R(path), 330, larg=360)
        E.cola(img, j, cx, y + 200, rot=rot)
        E.cola(img, etiqueta(FAMILIA, "5 DIAS DE JOGO"), cx, y + 400, rot=-rot / 2)
    s = E.texto(f"Várias noites de jogo com o mesmo aluguel.\nE tem jogo a partir de {POCKET}.",
                44, MARROM, 900, larg_max=960)
    img.alpha_composite(s, (int(W / 2 - s.width / 2), H - 70 - s.height))
    return img


def final():
    img = fundo(11)
    E.cola(img, E.logo(300), W / 2, 140)
    t = grande("PEDE A PIZZA\nE ALUGA O JOGO", 960, 190)
    img.alpha_composite(t, (int(W / 2 - t.width / 2), 270))
    y = 270 + t.height + 20
    b = E.bloco(900, 250, BRANCO, raio=36)
    b1 = E.texto("Retire em Mauá ou receba em casa.", 44, MARROM, 900, larg_max=820)
    b.alpha_composite(b1, (int(450 - b1.width / 2), 40))
    b2 = E.titulo("LINK NA BIO · @SUAVEZ_BG", 62, AMARELO, MARROM, larg_max=820)
    b.alpha_composite(b2, (int(450 - b2.width / 2), 120))
    img.alpha_composite(b, (int(W / 2 - 450), int(y)))
    y += 290
    p = E.pilula("COMENTA AQUI:", 44, VERM, BRANCO, fonte_titulo=True)
    img.alpha_composite(p, (int(W / 2 - p.width / 2), int(y)))
    s = E.texto("O que você troca por uma noite de jogos?", 50, MARROM, 900, larg_max=900)
    img.alpha_composite(s, (int(W / 2 - s.width / 2), int(y + p.height + 14)))
    return img


def story_de(tela, ultimo=False):
    st = Image.new("RGBA", (W, 1920), AMARELO + (255,))
    f = fundo(5).resize((int(W * 1920 / H), 1920), Image.LANCZOS)
    st.alpha_composite(f, (int(W / 2 - f.width / 2), 0))
    if not ultimo:
        st.alpha_composite(tela, (0, 285))
        return st
    t = tela.resize((int(W * 0.86), int(H * 0.86)), Image.LANCZOS)
    st.alpha_composite(t, (int(W / 2 - t.width / 2), 90))
    p = E.pilula("ALUGA AQUI:", 50, VERM, BRANCO, fonte_titulo=True)
    y = 90 + t.height + 40
    st.alpha_composite(p, (int(W / 2 - p.width / 2), y))
    d = ImageDraw.Draw(st)
    cx, yy = W / 2, y + p.height + 20
    d.polygon([(cx - 22, yy), (cx + 22, yy), (cx + 22, yy + 40), (cx + 48, yy + 40), (cx, yy + 90),
               (cx - 48, yy + 40), (cx - 22, yy + 40)], fill=MARROM)
    return st


def main():
    os.makedirs(os.path.join(OUT, "stories"), exist_ok=True)
    telas = [capa()] + [tela_item(k, n, p) for k, (n, p) in enumerate(ITENS)] + [tela_jogo(), final()]
    for k, im in enumerate(telas, 1):
        im.convert("RGB").save(os.path.join(OUT, f"{k:02d}.png"))
        story_de(im, k == len(telas)).convert("RGB").save(os.path.join(OUT, "stories", f"story_{k:02d}.png"))
    fl = Image.new("RGB", (4 * 540, 2 * 675), BRANCO)
    for k, im in enumerate(telas):
        fl.paste(im.convert("RGB").resize((540, 675), Image.LANCZOS), ((k % 4) * 540, (k // 4) * 675))
    fl.save(os.path.join(OUT, "folha.jpg"), quality=88)
    print("ok", OUT)


if __name__ == "__main__":
    main()
