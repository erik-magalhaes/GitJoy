#!/usr/bin/env python3
"""Divulgação dos COMBOS do site (3/dez/2026, "deu certo e ficou ótimo no site, cria material de divulgação").
Conceito ENCARTE DE SUPERMERCADO (novo; o "cardápio de lanchonete" já foi usado no carrossel de combos de out/2026):
fundo amarelo com raios, faixa vermelha de topo, estrelas de OFERTA, etiquetas de preço "de/por" e as caixas do site
recortadas (combos.recorte). Preços = os do site para 5 DIAS (combos.preco).

    /usr/bin/python3 divulga.py           # out/divulga/01..06.png (1080x1350) + stories/ (1080x1920)
    /usr/bin/python3 divulga.py --reels   # + out/divulga/combos_{reels,stories}_{com_som,para_musica}_final.mp4
"""
import math
import os
import subprocess
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

import combos as C
from combos import E, MAR, PET, LAR, AMA, BR

W, H = 1080, 1350
OUT = os.path.join(C.OUT, "divulga")
VERM = (214, 36, 44)
AMA_ENC = (255, 214, 40)


def brl(v):
    return f"R$ {v:.2f}".replace(".", ",")


def soma(js, dias=5):
    return sum(C.preco(j, dias) for j in js)


def por(c, dias=5):
    s = soma(c["jogos"], dias)
    v = float(c["valor"].replace(",", "."))
    return s * (1 - v / 100) if c["tipo"].startswith("Perc") else s - v


CB = {c["slug"]: c for c in C.combos()}


# ------------------------------------------------------------------ peças do encarte
def fundo(w=W, h=H):
    img = Image.new("RGBA", (w, h), AMA_ENC + (255,))
    d = ImageDraw.Draw(img)
    cx, cy = w / 2, h * 0.55
    for k in range(24):  # raios
        a0, a1 = k * math.tau / 24, (k + 0.5) * math.tau / 24
        d.polygon([(cx, cy), (cx + 3000 * math.cos(a0), cy + 3000 * math.sin(a0)),
                   (cx + 3000 * math.cos(a1), cy + 3000 * math.sin(a1))], fill=(255, 224, 80, 255))
    luz = Image.new("L", (w, h), 0)
    ImageDraw.Draw(luz).ellipse((-200, h * 0.15, w + 200, h * 1.05), fill=120)
    luz = luz.filter(ImageFilter.GaussianBlur(180))
    img = Image.composite(Image.new("RGBA", (w, h), (255, 240, 170, 255)), img, luz)
    return img


def faixa_topo(img, txt="COMBOS DA SUA VEZ", y=0, h=118):
    d = ImageDraw.Draw(img)
    d.rectangle((0, y, img.width, y + h), fill=VERM)
    for x in range(-40, img.width + 40, 46):  # serrilhado de etiqueta embaixo da faixa
        d.polygon([(x, y + h), (x + 23, y + h + 18), (x + 46, y + h)], fill=VERM)
    d.text((img.width / 2, y + h / 2 + 2), txt, font=E.lilita(62), fill=BR, anchor="mm", stroke_width=4, stroke_fill=MAR)
    lg = E.logo(120)
    img.alpha_composite(lg, (img.width - lg.width - 22, y + 14))


def estrela(txt, r=150, cor=VERM, pontas=16, s=40, rot=-8):
    tam = int(r * 2 + 30)
    im = Image.new("RGBA", (tam, tam), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    c = tam / 2
    pts = []
    for k in range(pontas * 2):
        rr = r if k % 2 == 0 else r * 0.8
        a = k * math.pi / pontas
        pts.append((c + rr * math.cos(a), c + rr * math.sin(a)))
    d.polygon([(x + 7, y + 9) for x, y in pts], fill=MAR)
    d.polygon(pts, fill=cor, outline=MAR, width=6)
    linhas = txt.split("\n")
    lh = s * 1.05
    for i, ln in enumerate(linhas):
        d.text((c, c + (i - (len(linhas) - 1) / 2) * lh), ln, font=E.lilita(s), fill=BR, anchor="mm",
               stroke_width=3, stroke_fill=MAR)
    return im.rotate(rot, expand=True, resample=Image.BICUBIC)


def etiqueta(de, por_, rotulo="", w=430, dias="5 dias de jogo"):
    """Etiqueta de preço branca com furinho: DE (riscado) / POR (grande, vermelho)."""
    h = 250 if rotulo else 210
    im = E.bloco(w, h, BR, raio=26, ow=6, sombra=10).copy()
    d = ImageDraw.Draw(im)
    d.ellipse((22, 22, 44, 44), fill=AMA_ENC, outline=MAR, width=4)
    y = 40
    if rotulo:
        d.text((w / 2 + 12, y), rotulo, font=E.lilita(30), fill=PET, anchor="mm")
        y += 46
    t = f"de {brl(de)}"
    d.text((w / 2, y), t, font=E.fig(30, 800), fill=(120, 100, 90), anchor="mm")
    bw = d.textlength(t, font=E.fig(30, 800))
    d.line((w / 2 - bw / 2 - 4, y + 2, w / 2 + bw / 2 + 4, y + 2), fill=VERM, width=4)
    d.text((w / 2, y + 66), f"por {brl(por_)}", font=E.lilita(66), fill=VERM, anchor="mm", stroke_width=2, stroke_fill=MAR)
    d.text((w / 2, y + 122), dias, font=E.fig(26, 800), fill=MAR, anchor="mm")
    return im


def caixas(slugs, larg, alt):
    return C.leque(slugs, larg, alt)


def rodape(img, y=1295):
    E.cola(img, E.pilula("retire em Mauá ou receba em casa · link na bio", 30, BR, MAR), W / 2, y, 0, 1, 1)


# ------------------------------------------------------------------ telas
def t_capa():
    img = fundo()
    faixa_topo(img)
    E.cola(img, E.titulo("CHEGARAM OS\nCOMBOS!", 128, BR), 540, 330, -2, 1, 1)
    E.cola(img, E.pilula("no nosso site, com desconto de verdade", 38, PET, BR), 540, 520, 1, 1, 1)
    E.cola(img, caixas(["lemur", "final-girl", "marvel-united", "hitster", "glifos"], 960, 400), 540, 770, 0, 1, 1)
    E.cola(img, estrela("3 PELO\nPREÇO\nDE 1!", 118, s=34), 250, 1080, -10, 1, 1)
    E.cola(img, estrela("EXPANSÃO\nPELA\nMETADE!", 125, cor=PET, s=30), 830, 1080, 8, 1, 1)
    E.cola(img, E.pilula("ARRASTA PRO LADO!", 34, AMA, MAR, fonte_titulo=True), 540, 1200, 0, 1, 1)
    return img.convert("RGB")


def t_micro():
    img = fundo()
    faixa_topo(img)
    E.cola(img, E.titulo("LEVE 3, PAGUE 1!", 112, BR), 540, 235, -2, 1, 1)
    E.cola(img, E.pilula("LINHA MICRO DA PAPERGAMES", 40, PET, BR, fonte_titulo=True), 540, 345, 1, 1, 1)
    grupos = [("1·2·3", ["o-que-o-que", "duo-regna", "qui-quitanda"]),
              ("4·5·6", ["procuratos", "glifos", "glitches"]),
              ("7·8·9", ["lemur", "cordoba", "lux-nova"])]
    for k, (rot, js) in enumerate(grupos):
        x = 190 + k * 350
        E.cola(img, caixas(js, 330, 300), x, 590, 0, 1, 1)
        E.cola(img, E.pilula(rot, 34, MAR, BR, fonte_titulo=True), x, 775, (-2, 1, 2)[k], 1, 1)
    c = CB["linha-micro-1-2-3"]
    E.cola(img, etiqueta(soma(c["jogos"]), por(c), "CADA TRIO"), 330, 1000, -3, 1, 1)
    E.cola(img, estrela("10 MIN\nCADA\nJOGO", 115, cor=LAR, s=32), 840, 990, 8, 1, 1)
    E.cola(img, E.pilula("jogos rápidos do Reiner Knizia que cabem no bolso", 30, BR, MAR), 540, 1190, 0, 1, 1)
    rodape(img)
    return img.convert("RGB")


def t_final_girl():
    img = fundo()
    faixa_topo(img)
    E.cola(img, E.titulo("FINAL GIRL:\nO FILME SAI PELA METADE!", 84, BR), 540, 265, -2, 1, 1)
    fg = list(C.FG)
    E.cola(img, caixas(["final-girl", *fg], 1000, 380), 540, 610, 0, 1, 1)
    um = CB["combo-final-girl-happy-trails"]
    mar = CB["final-girl-maratona"]
    E.cola(img, etiqueta(soma(um["jogos"]), por(um), "JOGO BASE + 1 FILME"), 290, 990, -3, 1, 1)
    E.cola(img, etiqueta(soma(mar["jogos"]), por(mar), "A MARATONA: BASE + 4"), 790, 990, 3, 1, 1)
    E.cola(img, E.pilula("ou base + 2 filmes · você joga sozinho contra o assassino", 28, BR, MAR), 540, 1185, 0, 1, 1)
    rodape(img)
    return img.convert("RGB")


def t_marvel():
    img = fundo()
    faixa_topo(img)
    E.cola(img, E.titulo("MARVEL UNITED:\nEXPANSÃO PELA METADE!", 84, BR), 540, 265, -2, 1, 1)
    E.cola(img, caixas(["marvel-united", "marvel-united-rise-of-the-black-panther", "marvel-united-civil-war",
                        "marvel-united-enter-the-spider-verse"], 980, 330), 540, 560, 0, 1, 1)
    E.cola(img, caixas(["marvel-united-x-men", "marvel-united-x-men-blue-team", "marvel-united-x-men-gold-team"], 620, 250),
           330, 850, 0, 1, 1)
    c = CB["marvel-united-pantera-negra"]
    E.cola(img, etiqueta(soma(c["jogos"]), por(c), "BASE + 1 EXPANSÃO", w=400), 820, 860, 3, 1, 1)
    E.cola(img, E.pilula("Pantera Negra · Civil War · Aranhaverso · X-Men Blue e Gold Team", 28, PET, BR), 540, 1075, -1, 1, 1)
    E.cola(img, E.pilula("cooperativo: todo mundo junto contra o vilão", 30, BR, MAR), 540, 1160, 1, 1, 1)
    rodape(img)
    return img.convert("RGB")


def bloco_mais(c, tit, slugs, w=480, h=410):
    b = E.bloco(w, h, BR, raio=30, ow=6, sombra=10).copy()
    d = ImageDraw.Draw(b)
    d.text((w / 2, 44), tit, font=E.lilita(36), fill=MAR, anchor="mm")
    lq = caixas(slugs, w + 60, 260)
    lq = lq.crop(lq.getbbox())
    lq.thumbnail((w - 30, 205))
    b.alpha_composite(lq, (int(w / 2 - lq.width / 2), int(75 + (205 - lq.height) / 2)))
    d.text((w / 2, h - 100), f"de {brl(soma(c['jogos']))}", font=E.fig(26, 800), fill=(120, 100, 90), anchor="mm")
    tw = d.textlength(f"de {brl(soma(c['jogos']))}", font=E.fig(26, 800))
    d.line((w / 2 - tw / 2 - 3, h - 98, w / 2 + tw / 2 + 3, h - 98), fill=VERM, width=3)
    d.text((w / 2, h - 50), f"por {brl(por(c))}", font=E.lilita(52), fill=VERM, anchor="mm", stroke_width=2,
           stroke_fill=MAR)
    return b


def t_mais():
    img = fundo()
    faixa_topo(img)
    E.cola(img, E.titulo("E TEM MAIS!", 112, BR), 540, 225, -2, 1, 1)
    itens = [(CB["festa-hitster"], "FESTA HITSTER: 3 POR 2", ["hitster", "hitster-lado-b", "hitster-verao"]),
             (CB["dungeon-fighter-fogo-neles"], "DUNGEON FIGHTER + EXP.", ["dungeon-fighter", "dungeon-fighter-fire-at-will"]),
             (CB["convidados-indesejados-1-e-2"], "CONVIDADOS 1 + 2", ["awkward-guests", "convidados-indesejados-2-os-casos-berwick"]),
             (CB["faz-ou-bebe-completo"], "FAZ OU BEBE + 2 EXP.", ["faz-ou-bebe-original", "faz-ou-bebe-errou-bebeu",
                                                                  "faz-ou-bebe-pesadao"])]
    for k, (c, tit, js) in enumerate(itens):
        x, y = 285 + (k % 2) * 510, 535 + (k // 2) * 440
        E.cola(img, bloco_mais(c, tit, js), x, y, (-1.5, 1.5, 1, -1)[k], 1, 1)
    E.cola(img, E.pilula("preços para 5 dias de jogo · Faz ou Bebe é 18+", 28, BR, MAR), 540, 1228, 0, 1, 1)
    rodape(img, 1300)
    return img.convert("RGB")


def t_final():
    img = fundo()
    faixa_topo(img)
    E.cola(img, E.titulo("ESCOLHE O SEU\nCOMBO!", 112, BR), 540, 300, -2, 1, 1)
    E.cola(img, caixas(["qui-quitanda", "final-girl-the-happy-trails-horror", "marvel-united-x-men", "hitster-lado-b"],
                       900, 360), 540, 640, 0, 1, 1)
    b = E.bloco(900, 300, BR, raio=36, ow=7, sombra=12).copy()
    d = ImageDraw.Draw(b)
    for i, (t, f) in enumerate((("Tá tudo no nosso site", E.lilita(54)), ("é só escolher o combo e reservar", E.fig(36, 800)),
                                ("retire em Mauá ou receba em casa", E.fig(36, 800)), ("21 combos esperando por você", E.fig(32, 700)))):
        d.text((450, 62 + i * 64 + (8 if i else 0)), t, font=f, fill=MAR if i else VERM, anchor="mm")
    E.cola(img, b, 540, 1000, 0, 1, 1)
    E.cola(img, E.pilula("LINK NA BIO · @SUAVEZ_BG", 40, PET, BR, fonte_titulo=True), 540, 1215, -1, 1, 1)
    E.cola(img, E.pilula("Comenta: qual combo você levaria?", 30, AMA, MAR), 540, 1295, 1, 1, 1)
    return img.convert("RGB")


TELAS = [t_capa, t_micro, t_final_girl, t_marvel, t_mais, t_final]


def story_de(tela, ultima=False):
    st = fundo(1080, 1920)
    st.alpha_composite(tela.convert("RGBA"), (0, 285 if not ultima else 150))
    if ultima:
        E.cola(st, E.pilula("escolhe o seu aqui:", 42, BR, MAR), 540, 1560, 0, 1, 1)
        s = Image.new("RGBA", (120, 140), (0, 0, 0, 0))
        dd = ImageDraw.Draw(s)
        pts = [(42, 0), (78, 0), (78, 70), (112, 70), (60, 136), (8, 70), (42, 70)]
        dd.polygon(pts, fill=VERM)
        dd.line(pts + [pts[0]], fill=MAR, width=6)
        E.cola(st, s, 540, 1660, 0, 0.5, 1)
    return st.convert("RGB")


# ------------------------------------------------------------------ Reels (as telas virando como páginas de encarte)
def reels(ims, modo):
    import imageio_ffmpeg
    sys.path.insert(0, os.path.join(C.REPO, "becas-reels"))
    import sons
    ff = imageio_ffmpeg.get_ffmpeg_exe()
    fps, dur_t = 30, [2.6, 3.0, 3.0, 3.0, 3.2, 3.4]
    tot = sum(dur_t) + 0.6
    tmp = os.path.join(OUT, f"_{modo}.mp4")
    p = subprocess.Popen([ff, "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "1080x1920", "-r", str(fps),
                          "-i", "-", "-c:v", "libx264", "-crf", "18", "-pix_fmt", "yuv420p", tmp], stdin=subprocess.PIPE)
    base = fundo(1080, 1920).convert("RGB")
    telas = [im.convert("RGBA") for im in ims]
    eventos, t0 = [], 0.0
    for k, d in enumerate(dur_t):
        eventos.append((t0 + 0.05, sons.cartao(), 1.0))
        eventos.append((t0 + 0.35, sons.sino(), 0.5))
        t0 += d
    n = int(tot * fps)
    for i in range(n):
        t = i / fps
        k, acc = 0, 0.0
        while k < len(dur_t) - 1 and t >= acc + dur_t[k]:
            acc += dur_t[k]
            k += 1
        u = t - acc
        fr = base.copy().convert("RGBA")
        tela = telas[k]
        ent = min(1, u / 0.3)
        e = 1 - (1 - ent) ** 3
        esc = 0.86 + 0.14 * e + 0.015 * min(1, u / dur_t[k])
        ang = (1 - e) * (-6 if k % 2 else 6)
        im = tela.resize((int(1080 * esc), int(1350 * esc)), Image.BICUBIC).rotate(ang, expand=True, resample=Image.BICUBIC)
        y = 285 + (1 - e) * 400 + (1350 - 1350 * esc) / 2
        fr.alpha_composite(im, (int(540 - im.width / 2), int(y - (im.height - 1350 * esc) / 2)))
        if modo == "stories" and k == len(dur_t) - 1:
            fr = Image.open(os.path.join(OUT, "stories", "story_06.png")).convert("RGBA") if u > 0.3 else fr
        p.stdin.write(fr.convert("RGB").tobytes())
    p.stdin.close()
    p.wait()
    for som in ("com_som", "para_musica"):
        wav = os.path.join(OUT, f"_{modo}_{som}.wav")
        mus = sons.musica_pop(tot, 0.0) if som == "com_som" else None
        sons.grava(wav, tot, eventos, mus, musica_ganho=0.45, fx_ganho=0.9 if som == "com_som" else 0.7)
        fin = os.path.join(OUT, f"combos_{modo}_{som}_final.mp4")
        subprocess.run([ff, "-v", "error", "-y", "-i", tmp, "-i", wav, "-c:v", "copy", "-c:a", "aac", "-b:a", "192k",
                        "-af", "loudnorm=I=-15.5:TP=-2", "-shortest", "-movflags", "+faststart", fin], check=True)
        print(fin)


def main():
    os.makedirs(os.path.join(OUT, "stories"), exist_ok=True)
    ims = [f() for f in TELAS]
    for k, im in enumerate(ims):
        im.save(os.path.join(OUT, f"{k + 1:02d}.png"))
        story_de(im, k == len(ims) - 1).save(os.path.join(OUT, "stories", f"story_{k + 1:02d}.png"))
    sh = Image.new("RGB", (len(ims) * 360, 450), "white")
    for k, im in enumerate(ims):
        sh.paste(im.resize((360, 450)), (k * 360, 0))
    sh.save(os.path.join(OUT, "previa.jpg"))
    if "--reels" in sys.argv:
        reels(ims, "reels")
        reels(ims, "stories")
    print("ok", OUT)


if __name__ == "__main__":
    main()
