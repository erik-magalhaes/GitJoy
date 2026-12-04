#!/usr/bin/env python3
"""Carrossel "QUEM VOCÊ TIROU NO AMIGO SECRETO?" (4/dez/2026, pedido dele: "se o seu amigo secreto é assim, dá esse jogo").
Conceito ETIQUETA DE PRESENTE: fundo VERDE natalino (o vermelho é do evento), pisca-pisca no alto, etiqueta kraft
pendurada por barbante com "PARA: <perfil>", caixa de presente aberta com a caixa OFICIAL do jogo saindo. Jogos que não
estavam no amigo secreto de out/2026 nem nos posts recentes. Final = VALE-PRESENTE do site (R$ 100/200/300, 12 meses).

    /usr/bin/python3 amigo_secreto2.py [--quadrado]     # out/amigo_secreto2[_1x1]/01..08.png + stories/
"""
import math
import os
import random
import sys

from PIL import Image, ImageDraw, ImageFilter

ROOT = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(ROOT)
sys.path.insert(0, os.path.join(REPO, "becas-reels"))
sys.path.insert(0, os.path.join(REPO, "assinatura-reels"))
import estilo as E  # noqa: E402
import domingo as D  # noqa: E402
import domingo_carrossel as DC  # noqa: E402

W = 1080
H = 1080 if "--quadrado" in sys.argv else 1350
OUT = os.path.join(ROOT, "out", "amigo_secreto2" + ("_1x1" if H == 1080 else ""))
A = os.path.join(ROOT, "assets", "amigo2")
MAR, PET, LAR, AMA, BR = E.MARROM, E.PETROLEO, E.LARANJA, E.AMARELO, E.BRANCO
VERM, VERDE = (206, 38, 44), (24, 110, 66)
KRAFT, KRAFT2 = (214, 176, 126), (196, 156, 104)

# arquivo, perfil (PARA:), nome, ficha do site novo, frase
JOGOS = [
    ("mlem.png", "o amigo que posta\nfoto do gato todo dia", "MLEM: SPACE AGENCY", "2 a 5 jogadores · 60 min · 8+",
     "Gatos astronautas, um foguete e muita sorte nos dados. Miau!"),
    ("micromacro.png", "a amiga que maratona\nsérie de crime", "MICROMACRO: FULL HOUSE", "1 a 4 jogadores · 45 min · 10+",
     "Desvende crimes procurando pistas num mapa gigante da cidade."),
    ("sheriff.png", "o amigo que mente\nna cara dura", "SHERIFF OF NOTTINGHAM", "3 a 6 jogadores · 60 min · 14+",
     "Contrabandeia na sacola e convence o xerife de que é só maçã."),
    ("critter.png", "quem vive postando\nfoto de comida", "CRITTER KITCHEN", "1 a 5 jogadores · 60 min · 12+",
     "Bichinhos chefs pegando ingredientes e montando os melhores pratos."),
    ("survive.png", "quem ama ver o\ncaos acontecer", "SURVIVE: THE ISLAND", "2 a 5 jogadores · 45 min · 8+",
     "Fuja da ilha que tá afundando... e solte tubarões nos barcos dos amigos."),
    ("wingspan.png", "quem ama plantinha\ne passarinho", "WINGSPAN", "1 a 5 jogadores · 70 min · 10+",
     "Atraia pássaros pro seu santuário: cada carta é uma ave de verdade."),
]


def Y(y):
    """Posições foram pensadas em 1350; no quadrado o miolo (150–1320) é encaixado em 150–1060."""
    return y if H == 1350 else 150 + (y - 150) * (1060 - 150) / (1320 - 150)


def S(s):
    return s if H == 1350 else s * (1060 - 150) / (1320 - 150)


def fundo():
    img = DC.fundo_natal("verde").crop((0, 0, W, H))
    img.alpha_composite(D._luzes(0).crop((0, 0, W, min(H, D._luzes(0).height))), (0, 0))
    return img


def etiqueta(perfil, w=820, h=360):
    """Etiqueta kraft de presente com furo, cordão e "PARA:"."""
    sh = 14
    im = Image.new("RGBA", (w + sh + 6, h + sh + 6), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    c = 70
    pts = [(c, 0), (w, 0), (w, h), (c, h), (0, h / 2)]
    d.polygon([(x + sh, y + sh) for x, y in pts], fill=MAR)
    d.polygon(pts, fill=KRAFT, outline=MAR, width=7)
    rnd = random.Random(len(perfil))
    for _ in range(900):  # fibra do papel
        x, y = rnd.uniform(c, w - 8), rnd.uniform(8, h - 8)
        d.point((x, y), fill=KRAFT2)
    d.ellipse((38, h / 2 - 20, 78, h / 2 + 20), fill=(30, 90, 56), outline=MAR, width=6)
    d.text((c + 50, h * 0.19), "PARA:", font=E.lilita(int(h * 0.16)), fill=VERM, anchor="lm")
    s = int(h * 0.2)
    f = E.lilita(s)
    while max(d.textlength(l, font=f) for l in perfil.split("\n")) > w - c - 100:
        s -= 2
        f = E.lilita(s)
    for k, l in enumerate(perfil.split("\n")):
        d.text((c + 50, h * 0.47 + k * s * 1.12), l, font=f, fill=MAR, anchor="lm")
    return im


def pendura(img, tag, cx, ytopo, rot):
    if H != 1350:
        tag = tag.resize((int(tag.width * S(1)), int(tag.height * S(1))), Image.LANCZOS)
    t = tag.rotate(rot, expand=True, resample=Image.BICUBIC)
    furo_x = cx - t.width / 2 + 75
    d = ImageDraw.Draw(img)
    d.line((furo_x - 60, 0, furo_x, ytopo + t.height / 2), fill=(236, 226, 200), width=5)
    img.alpha_composite(t, (int(cx - t.width / 2), int(ytopo)))


def _rabisco(pts, rnd, passo=18, amp=2.6, fechado=True):
    """Subdivide a linha e treme cada ponto: traço de lápis/caneta feito à mão."""
    if fechado:
        pts = pts + [pts[0]]
    out = []
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        n = max(1, int(math.hypot(x1 - x0, y1 - y0) / passo))
        for k in range(n):
            u = k / n
            out.append((x0 + (x1 - x0) * u + rnd.gauss(0, amp), y0 + (y1 - y0) * u + rnd.gauss(0, amp)))
    out.append((pts[-1][0] + rnd.gauss(0, amp), pts[-1][1] + rnd.gauss(0, amp)))
    return out


def _contorno(d, pts, rnd, cor=MAR, w=5, fechado=True):
    for k in range(2):  # duas passadas tremidas, como sketch
        d.line(_rabisco(pts, rnd, amp=2.2 + k), fill=cor, width=w - k * 2, joint="curve")


def _hachura(im, mask, cor, esp=13, ang=1.0, larg=4, rnd=None):
    """Riscos diagonais de lápis de cor dentro da máscara (o fundo da cor aparece entre eles)."""
    rnd = rnd or random.Random(1)
    h = Image.new("RGBA", im.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(h)
    W_, H_ = im.size
    for c in range(-H_, W_ + H_, esp):
        x0 = c + rnd.gauss(0, 2)
        d.line((x0, H_ + 5, x0 + (H_ + 10) * ang, -5), fill=cor, width=larg)
    im.alpha_composite(Image.composite(h, Image.new("RGBA", im.size, (0, 0, 0, 0)), mask))


def _elipse(cx, cy, rx, ry, n=36, rot=0.0):
    return [(cx + rx * math.cos(2 * math.pi * k / n) * math.cos(rot) - ry * math.sin(2 * math.pi * k / n) *
             math.sin(rot), cy + rx * math.cos(2 * math.pi * k / n) * math.sin(rot) + ry *
             math.sin(2 * math.pi * k / n) * math.cos(rot)) for k in range(n)]


def caixa_presente(w, h, cor=VERM, fita=AMA, seed=0):
    """Caixa de presente em SKETCH: cor chapada com hachura de lápis, contorno de caneta tremido em 2 passadas,
    fita e laço rabiscados por cima."""
    rnd = random.Random(seed + w)
    pad = 30
    lh = int(w * 0.12)                     # o laço fica na FRENTE da caixa (só as alças passam um pouco)
    im = Image.new("RGBA", (w + 2 * pad, h + lh + 2 * pad), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    x0, y0, x1, y1 = pad, pad + lh, pad + w, pad + lh + h
    corpo = [(x0, y0), (x1, y0 + 3), (x1 - 2, y1), (x0 + 3, y1 - 2)]
    m = Image.new("L", im.size, 0)
    ImageDraw.Draw(m).polygon(corpo, fill=255)
    im.paste(Image.new("RGBA", im.size, cor + (255,)), (0, 0), m)
    escura = tuple(int(c * 0.72) for c in cor)
    clara = tuple(min(255, int(c + (255 - c) * 0.35)) for c in cor)
    _hachura(im, m, escura + (150,), esp=15, ang=0.9, larg=3, rnd=rnd)
    _hachura(im, m, clara + (120,), esp=23, ang=-0.7, larg=3, rnd=rnd)
    # fita vertical
    fw = w // 7
    fx0, fx1 = (x0 + x1) / 2 - fw / 2, (x0 + x1) / 2 + fw / 2
    mf = Image.new("L", im.size, 0)
    ImageDraw.Draw(mf).polygon([(fx0, y0), (fx1, y0 + 2), (fx1 + 2, y1), (fx0 - 1, y1)], fill=255)
    im.paste(Image.new("RGBA", im.size, fita + (255,)), (0, 0), mf)
    _hachura(im, mf, (220, 150, 10, 170), esp=11, ang=0.8, larg=3, rnd=rnd)
    d = ImageDraw.Draw(im)
    _contorno(d, corpo, rnd)
    _contorno(d, [(fx0, y0), (fx0 - 1, y1)], rnd, w=4, fechado=False)
    _contorno(d, [(fx1, y0 + 2), (fx1 + 2, y1)], rnd, w=4, fechado=False)
    cx, cy = (x0 + x1) / 2, y0 + h * 0.42
    lh = h * 0.55
    d = ImageDraw.Draw(im)  # sem laço (pedido dele: ficou feio)
    # risquinhos de brilho (doodle)
    for ang, dist in ((-2.4, 0.55), (-0.75, 0.55)):
        bx, by = cx + math.cos(ang) * w * dist, cy - lh * 0.1 + math.sin(ang) * lh * 1.2
        for k in (-1, 0, 1):
            a2 = ang + k * 0.35
            d.line((bx, by, bx + math.cos(a2) * 34, by + math.sin(a2) * 34), fill=(255, 245, 210), width=5)
    return im, y0  # y0 = onde começa o corpo da caixa


def presente_aberto(img, jogo, cx, ybase, alt_jogo, larg_cx=520, seed=0):
    """Jogo GRANDE saindo de dentro do presente; a caixa (sketch) fica na frente da parte de baixo do jogo."""
    hc = int(larg_cx * 0.40)
    jg = E.jogo(jogo, alt_jogo, int(larg_cx * 1.1))
    brilho = Image.new("L", img.size, 0)
    ImageDraw.Draw(brilho).ellipse((cx - larg_cx * 0.75, ybase - hc - jg.height * 0.95, cx + larg_cx * 0.75,
                                    ybase - hc * 0.3), fill=150)
    brilho = brilho.filter(ImageFilter.GaussianBlur(70))
    img.alpha_composite(Image.composite(Image.new("RGBA", img.size, (255, 236, 160, 255)),
                                        Image.new("RGBA", img.size, (0, 0, 0, 0)), brilho))
    img.alpha_composite(jg, (int(cx - jg.width / 2), int(ybase - hc + 45 - jg.height)))
    cp, y0 = caixa_presente(larg_cx, hc, seed=seed)
    img.alpha_composite(cp, (int(cx - cp.width / 2), int(ybase - hc - y0)))


OURO = (214, 170, 60)
CREME = (255, 250, 238)


def brilho(img, cx, cy, r):
    m = Image.new("L", img.size, 0)
    ImageDraw.Draw(m).ellipse((cx - r, cy - r, cx + r, cy + r), fill=170)
    m = m.filter(ImageFilter.GaussianBlur(r * 0.35))
    img.alpha_composite(Image.composite(Image.new("RGBA", img.size, (255, 236, 160, 255)),
                                        Image.new("RGBA", img.size, (0, 0, 0, 0)), m))


def enfeite(img, arq, cx, top, alt, rot=-4, fio_de=90, larg=None):
    """Caixa do jogo pendurada no pisca-pisca como bola de Natal: fio dourado + tampinha com argola."""
    jg = E.jogo(os.path.join(A, arq), alt, larg or int(alt * 1.2))
    d = ImageDraw.Draw(img)
    d.line((cx, fio_de, cx, top), fill=OURO, width=5)
    k = alt / 430
    tampa = Image.new("RGBA", (int(120 * k), int(70 * k)), (0, 0, 0, 0))
    td = ImageDraw.Draw(tampa)
    td.ellipse((42 * k, 0, 78 * k, 30 * k), outline=OURO, width=max(3, int(6 * k)))
    td.rounded_rectangle((8 * k, 22 * k, 112 * k, 66 * k), int(10 * k), fill=OURO, outline=MAR, width=max(3, int(4 * k)))
    brilho(img, cx, top + 40 * k + jg.height / 2, int(jg.height * 0.7))
    j = jg.rotate(rot, expand=True, resample=Image.BICUBIC)
    img.alpha_composite(j, (int(cx - j.width / 2), int(top + 40 * k)))
    img.alpha_composite(tampa, (int(cx - tampa.width / 2), int(top - 15 * k)))


def quem(perfil):
    t = perfil.replace("\n", " ")
    for pre in ("o amigo que ", "a amiga que ", "quem "):
        if t.startswith(pre):
            t = t[len(pre):]
    t = "PRA QUEM " + t.upper()
    if len(t) > 24:  # quebra em 2 linhas no espaço mais perto do meio
        esp = [i for i, c in enumerate(t) if c == " "]
        m = min(esp, key=lambda i: abs(i - len(t) / 2))
        t = t[:m] + "\n" + t[m + 1:]
    return t


def tela_jogo(k):
    arq, perfil, nome, ficha, frase = JOGOS[k]
    img = fundo()
    q = H == 1350
    enfeite(img, arq, W / 2, 410 if q else 330, 540 if q else 410, rot=-4 if k % 2 else 4)
    tit = E.titulo(quem(perfil), 78 if q else 64, AMA, larg_max=980)
    if tit.width > 990:
        tit = tit.resize((990, int(tit.height * 990 / tit.width)), Image.LANCZOS)
    E.cola(img, tit, W / 2, 255 if q else 205, -1, 1, 1)
    E.cola(img, E.pilula(f"PRESENTE: {nome}", 44 if q else 40, VERM, BR, fonte_titulo=True), W / 2,
           1120 if q else 885, -1, 1, 1)
    tx = E.texto(frase, 32 if q else 28, BR, 800, larg_max=920 if q else 960, entre=1.12)
    yf = (1195 if q else 948) + (tx.height - (32 if q else 28) * 1.5) / 2
    sombra = Image.new("RGBA", tx.size, (0, 0, 0, 0))
    sombra.putalpha(tx.getchannel("A").filter(ImageFilter.GaussianBlur(4)).point(lambda v: int(v * 0.8)))
    E.cola(img, sombra, W / 2 + 2, yf + 3, 0, 1, 1)
    E.cola(img, tx, W / 2, yf, 0, 1, 1)
    E.cola(img, E.pilula(ficha, 30 if q else 26, CREME, MAR), W / 2, yf + tx.height / 2 + (42 if q else 34), 1, 1, 1)
    return img.convert("RGB")


def tela_capa():
    img = fundo()
    q = H == 1350
    for arq, cx, top, alt, rot in (("mlem.png", 205, 560 if q else 470, 300 if q else 250, 5),
                                   ("sheriff.png", 540, 640 if q else 520, 360 if q else 290, -3),
                                   ("survive.png", 875, 580 if q else 480, 300 if q else 250, -6)):
        enfeite(img, arq, cx, top, alt, rot, fio_de=90)
    E.cola(img, E.titulo("QUEM VOCÊ TIROU NO\nAMIGO SECRETO?", 92 if q else 80, AMA), W / 2, 300 if q else 250, -2,
           1, 1)
    E.cola(img, E.pilula("a gente tem o presente certo!", 44 if q else 38, VERM, BR, fonte_titulo=True), W / 2,
           1130 if q else 900, 1, 1, 1)
    E.cola(img, E.pilula("ARRASTA PRO LADO →", 36 if q else 32, CREME, MAR, fonte_titulo=True), W / 2,
           1230 if q else 990, -1, 1, 1)
    return img.convert("RGB")


def tela_vale():
    img = fundo()
    E.cola(img, E.titulo("AINDA NÃO SABE\nO QUE DAR?", int(S(104)), AMA), W / 2, Y(330), -2, 1, 1)
    cw, ch = 900, int(S(560))
    card = E.bloco(cw, ch, (255, 250, 238), raio=40, ow=8, sombra=16).copy()
    d = ImageDraw.Draw(card)
    d.rounded_rectangle((0, 0, cw, int(S(120))), 40, fill=VERM)
    d.rectangle((8, int(S(80)), cw - 8, int(S(118))), fill=VERM)
    d.line((0, int(S(120)), cw, int(S(120))), fill=MAR, width=7)
    d.rounded_rectangle((0, 0, cw, ch), 40, outline=MAR, width=8)
    d.text((cw / 2, int(S(62))), "VALE-PRESENTE SUA VEZ", font=E.lilita(int(S(58))), fill=BR, anchor="mm")
    lg = E.logo(int(S(250)))
    card.alpha_composite(lg, (int(cw / 2 - lg.width / 2), int(S(150))))
    y = int(S(150)) + lg.height + int(S(30))
    x = cw / 2 - 3 * 245 / 2
    for v in ("R$ 100", "R$ 200", "R$ 300"):
        p = E.pilula(v, int(S(44)), AMA, MAR, fonte_titulo=True)
        card.alpha_composite(p, (int(x + 122 - p.width / 2), y))
        x += 245
    d.text((cw / 2, y + int(S(130))), "quem ganha usa o saldo pra alugar", font=E.fig(int(S(38)), 800), fill=MAR,
           anchor="mm")
    d.text((cw / 2, y + int(S(180))), "os jogos que quiser · vale 12 meses", font=E.fig(int(S(38)), 800), fill=MAR,
           anchor="mm")
    E.cola(img, card, W / 2, Y(820), 1, 1, 1)
    E.cola(img, E.pilula("COMPRE PELO LINK NA BIO", int(S(44)), PET, BR, fonte_titulo=True), W / 2, Y(1170), -1, 1, 1)
    E.cola(img, E.pilula("Marca aqui quem precisa ver isso antes do amigo secreto!", int(S(30)), BR, MAR), W / 2,
           Y(1265), 1, 1, 1)
    return img.convert("RGB")


def story_de(tela, ultima=False):
    st = DC.fundo_natal("verde").crop((0, 0, W, 1920))
    st.alpha_composite(D._luzes(0), (0, 0))
    y = (1920 - tela.height) // 2 if not ultima else 160
    st.alpha_composite(tela.convert("RGBA"), (0, y))
    if ultima:
        E.cola(st, E.pilula("compre o vale aqui:", 42, BR, MAR, fonte_titulo=True), W / 2, y + tela.height + 80, 0, 1, 1)
        d = ImageDraw.Draw(st)
        yy = y + tela.height + 140
        d.polygon([(W / 2 - 40, yy), (W / 2 + 40, yy), (W / 2, yy + 60)], fill=BR)
    return st.convert("RGB")


def main():
    os.makedirs(os.path.join(OUT, "stories"), exist_ok=True)
    telas = [tela_capa()] + [tela_jogo(k) for k in range(len(JOGOS))] + [tela_vale()]
    for k, t in enumerate(telas):
        t.save(os.path.join(OUT, f"{k + 1:02d}.png"))
        if H == 1350:
            story_de(t, k == len(telas) - 1).save(os.path.join(OUT, "stories", f"story_{k + 1:02d}.png"))
    sh = Image.new("RGB", (4 * 360, 2 * int(360 * H / W)), "white")
    for k, t in enumerate(telas):
        sh.paste(t.resize((360, int(360 * H / W))), ((k % 4) * 360, (k // 4) * int(360 * H / W)))
    sh.save(os.path.join(OUT, "previa.jpg"), quality=88)
    print("ok", OUT)


if __name__ == "__main__":
    main()
