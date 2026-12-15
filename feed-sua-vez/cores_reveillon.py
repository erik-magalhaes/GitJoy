"""Carrossel "QUAL COR VOCÊ VAI USAR NO RÉVEILLON?" (dez/2026).

Cada cor do Réveillon (o que ela "atrai" em 2027) + o jogo do acervo com a caixa MAIS daquela cor (medido por
pixels). Conceito FOGOS: cada tela toda na cor, com fogos de artifício em tons da própria cor, brilho atrás da caixa
OFICIAL, cor gigante + pílula do significado + frase "Quer ___ em 2027?". Capa noite com fogos das 8 cores.

    python3 cores_reveillon.py     # out/cores_reveillon/01..10.png + stories/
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

OUT = os.path.join(ROOT, "out", "cores_reveillon")
W, H = 1080, 1350
MARROM, BRANCO, AMARELO = E.MARROM, E.BRANCO, E.AMARELO
NOITE = (18, 22, 52)
ACV = os.path.join(ROOT, "assets", "reveillon")  # recortes das fotos do site novo (Rejoy, 1024–2048 px)

# cor, rgb, significado, jogo, caixa, fichas, frase
CORES = [
    ("BRANCO", (246, 244, 236), "PAZ", "COUP", "coup", ["2 a 6 pessoas", "15 min"],
     "Quer paz em 2027? Passa a virada blefando no Coup… a paz volta no dia 1º."),
    ("AMARELO", (255, 200, 30), "DINHEIRO", "BOHNANZA", "bohnanza", ["2 a 5 pessoas", "45 min"],
     "Quer dinheiro em 2027? Começa negociando feijão: no Bohnanza, feijão vira moeda!"),
    ("VERMELHO", (214, 36, 40), "PAIXÃO", "DOBRO", "dobro", ["2 a 6 pessoas", "20 min"],
     "Quer paixão em 2027? Aluga o Dobro: rapidinho, e é paixão à primeira partida."),
    ("ROSA", (244, 140, 184), "AMOR", "DANÇA DOS TRONOS", "flip-it-danca-dos-tronos", ["1 a 4 pessoas", "30 min"],
     "Quer amor em 2027? Começa o ano dançando: Dança dos Tronos pra jogar com quem você ama."),
    ("VERDE", (40, 150, 72), "SAÚDE", "1, 2, 3, LUCHA!", "1-2-3-lucha", ["2 pessoas", "15 min"],
     "Quer saúde em 2027? Começa o ano no ringue: 1, 2, 3, Lucha! (exercício garantido pros dedos)."),
    ("AZUL", (34, 112, 204), "TRANQUILIDADE", "SEGUE O FLUXO", "segue-o-fluxo", ["4 a 8 pessoas", "30 min"],
     "Quer tranquilidade em 2027? É simples: Segue o Fluxo."),
    ("LARANJA", (244, 128, 30), "SUCESSO", "FLASH 10", "flash-10", ["2 a 5 pessoas", "20 min"],
     "Quer sucesso em 2027? Começa o ano rapidinho e cheio de energia com o Flash 10."),
    ("ROXO", (118, 56, 170), "TRANSFORMAÇÃO", "REF!", "ref-o-jogo-das-referencias", ["2 a 10 pessoas", "25 min"],
     "Quer transformação em 2027? Começa pegando TODAS as referências da galera no Ref!"),
]
CLARAS = {"BRANCO", "AMARELO", "ROSA"}


def mistura(c, alvo, t):
    return tuple(int(a + (b - a) * t) for a, b in zip(c, alvo))


def fogo(d, cx, cy, r, cor, raios=18, rnd=None):
    """Fogo de artifício: raios finos com bolinha na ponta."""
    rnd = rnd or random
    for k in range(raios):
        a = 2 * math.pi * k / raios + rnd.uniform(-0.05, 0.05)
        r0, r1 = r * 0.28, r * rnd.uniform(0.8, 1.0)
        for s in range(6):
            t0, t1 = r0 + (r1 - r0) * s / 6, r0 + (r1 - r0) * (s + 0.55) / 6
            d.line((cx + t0 * math.cos(a), cy + t0 * math.sin(a), cx + t1 * math.cos(a), cy + t1 * math.sin(a)),
                   fill=cor, width=max(2, int(r / 40)))
        x, y = cx + (r1 + r * 0.08) * math.cos(a), cy + (r1 + r * 0.08) * math.sin(a)
        e = max(3, r / 22)
        d.ellipse((x - e, y - e, x + e, y + e), fill=cor)


def brilhos(d, rnd, n, cor, area):
    x0, y0, x1, y1 = area
    for _ in range(n):
        x, y, s = rnd.uniform(x0, x1), rnd.uniform(y0, y1), rnd.uniform(5, 13)
        d.polygon([(x, y - s), (x + s * 0.25, y - s * 0.25), (x + s, y), (x + s * 0.25, y + s * 0.25), (x, y + s),
                   (x - s * 0.25, y + s * 0.25), (x - s, y), (x - s * 0.25, y - s * 0.25)], fill=cor)


def fundo_cor(rgb, semente):
    rnd = random.Random(semente)
    img = Image.new("RGBA", (W, H), rgb + (255,))
    # degradê suave: mais escuro embaixo
    g = Image.new("L", (1, H))
    for y in range(H):
        g.putpixel((0, y), int(70 * (y / H) ** 1.6))
    esc = Image.new("RGBA", (W, H), mistura(rgb, (0, 0, 0), 0.5) + (255,))
    esc.putalpha(g.resize((W, H)))
    img.alpha_composite(esc)
    camada = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(camada)
    claro = rgb in [c[1] for c in CORES if c[0] in CLARAS]
    tom = mistura(rgb, (0, 0, 0), 0.16) if claro else mistura(rgb, (255, 255, 255), 0.28)
    for cx, cy, r in ((120, 160, 150), (970, 260, 120), (90, 1180, 130), (990, 1120, 170), (540, 60, 90)):
        fogo(d, cx + rnd.uniform(-20, 20), cy + rnd.uniform(-20, 20), r, tom + (255,), rnd=rnd)
    brilhos(d, rnd, 26, (mistura(rgb, (255, 255, 255), 0.7) if not claro else mistura(rgb, (0, 0, 0), 0.1)) + (255,),
            (0, 0, W, H))
    img.alpha_composite(camada)
    return img


def halo(r, cor):
    im = Image.new("RGBA", (2 * r, 2 * r), (0, 0, 0, 0))
    ImageDraw.Draw(im).ellipse((r * 0.15, r * 0.15, r * 1.85, r * 1.85), fill=cor + (170,))
    return im.filter(ImageFilter.GaussianBlur(r * 0.18))


def tela_cor(k, c):
    nome, rgb, sig, jogo, caixa, fichas, frase = c
    claro = nome in CLARAS
    txt, cont = (MARROM, BRANCO) if claro else (BRANCO, MARROM)
    img = fundo_cor(rgb, k + 3)
    p = E.pilula(f"PRA ATRAIR {sig}", 40, BRANCO if not claro else MARROM, MARROM if not claro else BRANCO,
                 fonte_titulo=True)
    t = E.titulo(nome, 190, BRANCO if not claro else MARROM, MARROM if not claro else BRANCO, larg_max=980)
    img.alpha_composite(t, (int(W / 2 - t.width / 2), 70))
    # caixa com brilho
    cy = 672
    E.cola(img, halo(360, (255, 255, 255) if not claro else (255, 255, 240)), W / 2, cy)
    j = E.jogo(os.path.join(ACV, caixa + ".png"), 430, larg=500)
    E.cola(img, j, W / 2, cy, rot=(-4, 4)[k % 2])
    E.cola(img, p, W / 2, 70 + t.height + 20, rot=-2)
    # cartão com nome, fichas e frase
    cw, ch = 960, 400
    cart = E.bloco(cw, ch, BRANCO, raio=36)
    nt = E.titulo(jogo, 66, mistura(rgb, (0, 0, 0), 0.05) if nome != "BRANCO" else E.PETROLEO, MARROM,
                  larg_max=cw - 80)
    if nome in ("AMARELO",):
        nt = E.titulo(jogo, 66, AMARELO, MARROM, larg_max=cw - 80)
    cart.alpha_composite(nt, (int(cw / 2 - nt.width / 2), 22))
    ps = [E.pilula(f, 30, (E.PETROLEO, E.LARANJA)[i % 2], BRANCO) for i, f in enumerate(fichas)]
    tw = sum(q.width for q in ps) + 18 * (len(ps) - 1)
    x = cw / 2 - tw / 2
    for q in ps:
        cart.alpha_composite(q, (int(x), 22 + nt.height))
        x += q.width + 18
    y0 = 22 + nt.height + ps[0].height + 14
    fr = E.texto(frase, 40, MARROM, 800, larg_max=cw - 90)
    cart.alpha_composite(fr, (int(cw / 2 - fr.width / 2), int(y0 + (ch - 24 - y0 - fr.height) / 2)))
    img.alpha_composite(cart, (int(W / 2 - cw / 2), H - ch - 40))
    return img


def fundo_noite(semente=1):
    rnd = random.Random(semente)
    img = Image.new("RGBA", (W, H), NOITE + (255,))
    g = Image.new("L", (1, H))
    for y in range(H):
        g.putpixel((0, y), int(120 * (y / H)))
    roxo = Image.new("RGBA", (W, H), (70, 40, 110, 255))
    roxo.putalpha(g.resize((W, H)))
    img.alpha_composite(roxo)
    cam = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(cam)
    brilhos(d, rnd, 50, (255, 255, 255, 200), (0, 0, W, H))
    pos = [(150, 170, 130), (520, 110, 100), (900, 190, 150), (110, 600, 110), (980, 640, 120), (160, 1120, 140),
           (560, 1230, 100), (940, 1110, 140)]
    for (cx, cy, r), c in zip(pos, CORES):
        fogo(d, cx, cy, r, mistura(c[1], (255, 255, 255), 0.15) + (255,), raios=20, rnd=rnd)
    img.alpha_composite(cam.filter(ImageFilter.GaussianBlur(0.6)))
    return img


def capa():
    img = fundo_noite(1)
    E.cola(img, E.logo(240), W / 2, 330)
    t = E.titulo("QUAL COR\nVOCÊ VAI USAR\nNO RÉVEILLON?", 130, AMARELO, MARROM, larg_max=980)
    img.alpha_composite(t, (int(W / 2 - t.width / 2), 470))
    y = 470 + t.height + 30
    s = E.texto("Cada cor atrai uma coisa pra 2027…\ne cada uma tem um jogo que combina!", 44, BRANCO, 800,
                larg_max=960)
    img.alpha_composite(s, (int(W / 2 - s.width / 2), y))
    y += s.height + 40
    # bolinhas das 8 cores
    d = ImageDraw.Draw(img)
    for i, c in enumerate(CORES):
        x = W / 2 + (i - 3.5) * 92
        d.ellipse((x - 34 + 5, y + 5, x + 34 + 5, y + 73), fill=MARROM)
        d.ellipse((x - 34, y, x + 34, y + 68), fill=c[1], outline=MARROM, width=5)
    y += 110
    p = E.pilula("ARRASTA PRA VER A SUA", 44, BRANCO, MARROM, fonte_titulo=True)
    img.alpha_composite(p, (int(W / 2 - p.width / 2), int(y)))
    return img


def final():
    img = fundo_noite(7)
    E.cola(img, E.logo(260), W / 2, 270)
    t = E.titulo("E VOCÊ,\nVAI DE QUAL COR\nEM 2027?", 124, AMARELO, MARROM, larg_max=980)
    img.alpha_composite(t, (int(W / 2 - t.width / 2), 420))
    y = 420 + t.height + 20
    p = E.pilula("COMENTA AQUI!", 46, BRANCO, MARROM, fonte_titulo=True)
    img.alpha_composite(p, (int(W / 2 - p.width / 2), int(y)))
    y += p.height + 40
    b = E.bloco(900, 250, BRANCO, raio=36)
    b1 = E.titulo("ALUGA O JOGO DA SUA COR\nPRO RÉVEILLON!", 54, AMARELO, MARROM, larg_max=820)
    b.alpha_composite(b1, (int(450 - b1.width / 2), 25))
    b2 = E.texto("Retire em Mauá ou receba em casa · link na bio", 34, MARROM, 800, larg_max=840)
    b.alpha_composite(b2, (int(450 - b2.width / 2), 40 + b1.height))
    img.alpha_composite(b, (int(W / 2 - 450), int(y)))
    return img


def story_de(tela, ultimo=False):
    if not ultimo:
        st = Image.new("RGBA", (W, 1920), NOITE + (255,))
        f = tela.resize((int(W * 1920 / H), 1920), Image.LANCZOS).filter(ImageFilter.GaussianBlur(30))
        st.alpha_composite(f, (int(W / 2 - f.width / 2), 0))
        st.alpha_composite(tela, (0, 285))
        return st
    st = fundo_noite(11).resize((int(W * 1920 / H), 1920), Image.LANCZOS)
    st = st.crop((int(st.width / 2 - W / 2), 0, int(st.width / 2 + W / 2), 1920))
    t = tela.resize((int(W * 0.84), int(H * 0.84)), Image.LANCZOS)
    st.alpha_composite(t, (int(W / 2 - t.width / 2), 90))
    p = E.pilula("ALUGA AQUI:", 50, AMARELO, MARROM, fonte_titulo=True)
    y = 90 + t.height + 40
    st.alpha_composite(p, (int(W / 2 - p.width / 2), y))
    d = ImageDraw.Draw(st)
    cx, yy = W / 2, y + p.height + 20
    d.polygon([(cx - 22, yy), (cx + 22, yy), (cx + 22, yy + 40), (cx + 48, yy + 40), (cx, yy + 90),
               (cx - 48, yy + 40), (cx - 22, yy + 40)], fill=AMARELO)
    return st


def main():
    os.makedirs(os.path.join(OUT, "stories"), exist_ok=True)
    telas = [capa()] + [tela_cor(k, c) for k, c in enumerate(CORES)] + [final()]
    for k, im in enumerate(telas, 1):
        im.convert("RGB").save(os.path.join(OUT, f"{k:02d}.png"))
        story_de(im, k == len(telas)).convert("RGB").save(os.path.join(OUT, "stories", f"story_{k:02d}.png"))
    fl = Image.new("RGB", (5 * 432, 2 * 540), BRANCO)
    for k, im in enumerate(telas):
        fl.paste(im.convert("RGB").resize((432, 540), Image.LANCZOS), ((k % 5) * 432, (k // 5) * 540))
    fl.save(os.path.join(OUT, "folha.jpg"), quality=88)
    print("ok", OUT)


if __name__ == "__main__":
    main()
