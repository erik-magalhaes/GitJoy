#!/usr/bin/env python3
"""Carrossel "QUEM VOCÊ TIROU NO AMIGO SECRETO?" (4/dez/2026, pedido dele: "se o seu amigo secreto é assim, dá esse jogo").
Conceito ETIQUETA DE PRESENTE: fundo VERDE natalino (o vermelho é do evento), pisca-pisca no alto, etiqueta kraft
pendurada por barbante com "PARA: <perfil>", caixa de presente aberta com a caixa OFICIAL do jogo saindo. Jogos que não
estavam no amigo secreto de out/2026 nem nos posts recentes. Final = VALE-PRESENTE do site (R$ 100/200/300, 12 meses).

    /usr/bin/python3 amigo_secreto2.py [--quadrado]     # out/amigo_secreto2[_1x1]/01..08.png + stories/
"""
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
    d.text((c + 50, 58), "PARA:", font=E.lilita(52), fill=VERM, anchor="lm")
    s = 66
    f = E.lilita(s)
    while max(d.textlength(l, font=f) for l in perfil.split("\n")) > w - c - 100:
        s -= 2
        f = E.lilita(s)
    for k, l in enumerate(perfil.split("\n")):
        d.text((c + 50, 150 + k * s * 1.12), l, font=f, fill=MAR, anchor="lm")
    return im


def pendura(img, tag, cx, ytopo, rot):
    if H != 1350:
        tag = tag.resize((int(tag.width * S(1)), int(tag.height * S(1))), Image.LANCZOS)
    t = tag.rotate(rot, expand=True, resample=Image.BICUBIC)
    furo_x = cx - t.width / 2 + 75
    d = ImageDraw.Draw(img)
    d.line((furo_x - 60, 0, furo_x, ytopo + t.height / 2), fill=(236, 226, 200), width=5)
    img.alpha_composite(t, (int(cx - t.width / 2), int(ytopo)))


def caixa_presente(w, h, cor=VERM, fita=AMA):
    """Caixa de presente ABERTA (frente) — a tampa fica atrás, inclinada (desenhada à parte)."""
    sh = 14
    im = Image.new("RGBA", (w + sh, h + sh), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rectangle((sh, sh, w + sh, h + sh), fill=MAR)
    d.rectangle((0, 0, w, h), fill=cor, outline=MAR, width=7)
    rnd = random.Random(w)
    clara = tuple(min(255, int(c + (255 - c) * 0.35)) for c in cor)
    for _ in range(int(w * h / 2600)):
        x, y = rnd.uniform(14, w - 14), rnd.uniform(14, h - 14)
        d.ellipse((x - 6, y - 6, x + 6, y + 6), fill=clara)
    fw = w // 8
    d.rectangle((w / 2 - fw / 2, 0, w / 2 + fw / 2, h), fill=fita, outline=MAR, width=5)
    return im


def tampa(w, cor=VERM, fita=AMA):
    h = int(w * 0.2)
    im = Image.new("RGBA", (w + 14, h + 14 + 90), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    y0 = 90
    d.rectangle((14, y0 + 14, w + 14, y0 + h + 14), fill=MAR)
    d.rectangle((0, y0, w, y0 + h), fill=cor, outline=MAR, width=7)
    fw = w // 8
    d.rectangle((w / 2 - fw / 2, y0, w / 2 + fw / 2, y0 + h), fill=fita, outline=MAR, width=5)
    r = w * 0.17
    cx = w / 2
    d.ellipse((cx - r * 1.05, y0 - r * 0.9, cx - r * 0.05, y0 + r * 0.1), fill=fita, outline=MAR, width=5)
    d.ellipse((cx + r * 0.05, y0 - r * 0.9, cx + r * 1.05, y0 + r * 0.1), fill=fita, outline=MAR, width=5)
    d.ellipse((cx - fw * 0.6, y0 - fw * 0.5, cx + fw * 0.6, y0 + fw * 0.5), fill=fita, outline=MAR, width=5)
    return im


def presente_aberto(img, jogo, cx, ybase, alt_jogo, larg_cx=560):
    """Tampa voando atrás à esquerda, jogo saindo de dentro da caixa, frente da caixa por cima."""
    hc = int(larg_cx * 0.42)
    jg = E.jogo(jogo, alt_jogo, int(larg_cx * 0.95))
    brilho = Image.new("L", img.size, 0)
    ImageDraw.Draw(brilho).ellipse((cx - larg_cx * 0.6, ybase - hc - jg.height * 0.9, cx + larg_cx * 0.6,
                                    ybase - hc * 0.4), fill=150)
    brilho = brilho.filter(ImageFilter.GaussianBlur(60))
    img.alpha_composite(Image.composite(Image.new("RGBA", img.size, (255, 236, 160, 255)),
                                        Image.new("RGBA", img.size, (0, 0, 0, 0)), brilho))
    img.alpha_composite(jg, (int(cx - jg.width / 2), int(ybase - hc * 0.55 - jg.height)))
    img.alpha_composite(caixa_presente(larg_cx, hc), (int(cx - larg_cx / 2), int(ybase - hc)))


def tela_jogo(k):
    arq, perfil, nome, ficha, frase = JOGOS[k]
    img = fundo()
    pendura(img, etiqueta(perfil), W / 2 + 40, Y(150), -3 if k % 2 else 3)
    presente_aberto(img, os.path.join(A, arq), W / 2, Y(1040), int(S(450 if H == 1350 else 400)), int(S(540)))
    ch = int(S(235))
    card = E.bloco(960, ch, (255, 250, 238), raio=34, ow=7, sombra=12)
    img.alpha_composite(card, (54, int(Y(1090))))
    E.cola(img, E.pilula(f"PRESENTE: {nome}", int(S(44)), AMA, MAR, fonte_titulo=True), W / 2, Y(1090), -1, 1, 1)
    E.cola(img, E.texto(frase, int(S(33)), MAR, 800, larg_max=880, entre=1.15), W / 2, Y(1090) + S(105), 0, 1, 1)
    E.cola(img, E.pilula(ficha, int(S(28)), PET, BR), W / 2, Y(1090) + S(195), 0, 1, 1)
    return img.convert("RGB")


def tela_capa():
    img = fundo()
    E.cola(img, E.titulo("QUEM VOCÊ\nTIROU NO\nAMIGO SECRETO?", int(S(110)), AMA), W / 2, Y(400), -2, 1, 1)
    E.cola(img, E.pilula("a gente tem o presente certo!", int(S(44)), BR, MAR, fonte_titulo=True), W / 2, Y(640), 1, 1,
           1)
    pendura(img, etiqueta("???", 480, 220), W / 2 - 250, Y(720), 5)
    presente_aberto(img, os.path.join(A, "sheriff.png"), W / 2 + 230, Y(1200), int(S(360)), int(S(400)))
    E.cola(img, E.pilula("ARRASTA PRO LADO →", int(S(36)), AMA, MAR, fonte_titulo=True), W / 2, Y(1275), -1, 1, 1)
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
