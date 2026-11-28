#!/usr/bin/env python3
"""Domingo de Jogos de Natal (13/12) — 3 vídeos a partir das REFERÊNCIAS que ele subiu no Drive em 28/nov
(`brutos/ref1128/`, fora do git). Nada das referências entra no vídeo (são de outros perfis): tudo feito do zero com as
fotos deles (`assets/natal/`, brutos do Beca’s de 6/nov) e desenho.

  poster  a ref. da moça colando um pôster numa parede de tijolo: parede desenhada, o pôster entra, desenrola, leva as
          fitas e a câmera aproxima. Pôster em LETRAS RECORTADAS (ref. "Happy Birthday") + estrelinhas-adesivo (ref.
          das estrelas). O pôster também sai pra imprimir (A3) e como post/story.
  grade   a ref. de Natal "aesthetic": grade preta enchendo de fotos na batida → fotos em tela cheia com o título em
          letra cursiva → convite.
  agenda  a trend do Grinch ("é muita audácia me convidarem tão em cima da hora... minha agenda..."): ELES põem o
          áudio no Instagram; a agenda é escrita no tempo das falas (medido no áudio da referência) e no fim tudo é
          riscado por "13H ÀS 19H: DOMINGO DE JOGOS NO BECA’S".

Info do evento já no 1º segundo de cada vídeo. Mínimo de 15 pessoas é interno (não aparece).

    /usr/bin/python3 natal_refs.py poster --frame 0.2 2 4 8 12
    /usr/bin/python3 natal_refs.py poster|grade|agenda          # out/natal_<nome>_{com_som,para_musica}_final.mp4
    /usr/bin/python3 natal_refs.py poster --imprimir             # out/natal_poster/ (A3 PNG/PDF, post, story)
"""
import math
import os
import random
import subprocess
import sys
from functools import lru_cache

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageOps

import kit as K
import sons as S
import domingo as D
import domingo_carrossel as DC
from tarde import E, TB, W, H, MAR, PET, LAR, AMA, BR, ROSA
from motor import FPS, ffmpeg

ROOT = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(ROOT)
FONTES = os.path.join(REPO, "comum", "fontes")
NATAL = os.path.join(ROOT, "assets", "natal")
NOV06 = os.path.join(ROOT, "brutos", "nov06")
OUT = D.OUT
VERDE = (24, 110, 66)
VERM = D.VERM
CREME = D.CREME
DOURADO = (230, 186, 90)


@lru_cache(None)
def fonte(nome, s):
    if nome == "lilita":
        return E.lilita(s)
    if nome == "caveat":
        return ImageFont.truetype(os.path.join(REPO, "tikal-reels", "assets", "fonts", "Caveat.ttf"), s)
    return ImageFont.truetype(os.path.join(FONTES, nome), s)


@lru_cache(None)
def foto(nome):
    return Image.open(os.path.join(NATAL, nome + ".jpg")).convert("RGB")


@lru_cache(None)
def quadro_bruto(arq, t):
    dst = os.path.join(OUT, "_fotos", f"{arq}_{t:.2f}.png")
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    if not os.path.exists(dst):
        subprocess.run([ffmpeg(), "-v", "error", "-y", "-ss", str(t), "-i", os.path.join(NOV06, arq), "-frames:v", "1",
                        "-vf", "hqdn3d=2:2:3:3,eq=contrast=1.04:saturation=1.06,unsharp=5:5:0.4", dst], check=True)
    return Image.open(dst).convert("RGB")


def centro(img, im, cx, cy):
    img.alpha_composite(im, (int(cx - im.width / 2), int(cy - im.height / 2)))


def ease(u):
    u = min(1.0, max(0.0, u))
    return u * u * (3 - 2 * u)


# ---------------------------------------------------------------- final comum
@lru_cache(None)
def fundo_vermelho():
    return DC.fundo_natal("vermelho")


def convite(img, t, t0, titulo="NÃO DEIXA PRA\nCIMA DA HORA!"):
    """Tela final: guarda-chuvinhas no vermelho, título, cartão do convite e reserva."""
    f = fundo_vermelho().copy()
    TB_t = t - t0
    import tarde as T
    T.guarda_chuvas(f, TB_t + 3)
    f.alpha_composite(D._luzes(int(max(0, t) * 2.5) % 2), (0, 0))
    img.alpha_composite(f)
    K.poe(img, K.titulo(titulo, 104, AMA), W / 2, 560, t, t0 + 0.05, -2)
    K.poe(img, D.card(), W / 2, 1010, t, t0 + 0.3, 1)
    K.poe(img, E.pilula("SÓ 30 VAGAS · RESERVE PELO LINK NA BIO", 40, PET, BR, fonte_titulo=True), W / 2, 1380, t,
          t0 + 0.7, -1)
    K.poe(img, E.pilula("@suavez_bg  ×  @becascafe", 34, BR, MAR, fonte_titulo=True), W / 2, 1480, t, t0 + 0.9, 1)


# ================================================================ PÔSTER
CORES_PAPEL = [(250, 244, 230), (236, 64, 58), (24, 110, 66), (255, 199, 31), (28, 124, 150), (244, 136, 37),
               (40, 40, 44), (248, 196, 210)]
FONTES_RECORTE = ["Anton-Regular.ttf", "AbrilFatface-Regular.ttf", "Shrikhand-Regular.ttf", "ArchivoBlack-Regular.ttf",
                  "DMSerifDisplay-Regular.ttf", "BebasNeue-Regular.ttf", "lilita", "RubikMonoOne-Regular.ttf"]


def letra_recortada(ch, s, rnd):
    """Uma letra recortada de revista: papel colorido com borda irregular, letra em outra cor e fonte."""
    fn = rnd.choice(FONTES_RECORTE)
    f = fonte(fn, int(s * (0.9 if "Rubik" in fn else 1.15 if "Bebas" in fn or "Anton" in fn else 1.0)))
    fundo, cor = rnd.sample(CORES_PAPEL, 2)
    if sum(fundo) > 600 and sum(cor) > 600:
        cor = MAR
    d0 = ImageDraw.Draw(Image.new("L", (1, 1)))
    l, t, r, b = d0.textbbox((0, 0), ch, font=f)
    pw, ph = int(r - l + s * 0.34), int(b - t + s * 0.30)
    im = Image.new("RGBA", (pw + 30, ph + 30), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    pts = []
    for k in range(14):  # borda cortada à tesoura (polígono irregular)
        a = k / 14 * 2 * math.pi
        cx, cy = 15 + pw / 2, 15 + ph / 2
        rx, ry = pw / 2 * rnd.uniform(0.93, 1.06), ph / 2 * rnd.uniform(0.93, 1.06)
        c, sn = math.cos(a), math.sin(a)
        m = max(abs(c), abs(sn))
        pts.append((cx + rx * c / m, cy + ry * sn / m))
    sh = Image.new("RGBA", im.size, (0, 0, 0, 0))
    ImageDraw.Draw(sh).polygon([(x + 5, y + 6) for x, y in pts], fill=(40, 20, 10, 110))
    im.alpha_composite(sh.filter(ImageFilter.GaussianBlur(3)))
    d.polygon(pts, fill=fundo)
    d.text((15 + pw / 2 - (l + r) / 2, 15 + ph / 2 - (t + b) / 2), ch, font=f, fill=cor, anchor="la")
    return im.rotate(rnd.uniform(-9, 9), expand=True, resample=Image.BICUBIC)


def palavra_recortada(txt, s, seed):
    rnd = random.Random(seed)
    ls = [letra_recortada(c, s, rnd) for c in txt]
    w = sum(l.width for l in ls) - 16 * (len(ls) - 1)
    h = max(l.height for l in ls) + 20
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    x = 0
    for l in ls:
        im.alpha_composite(l, (x, int((h - l.height) / 2 + rnd.uniform(-8, 8))))
        x += l.width - 16
    return im


def estrela(r, cor, brilho=True, seed=0):
    """Estrela-adesivo: borda branca, cor com degradê 'metálico' e pontinhos de glitter."""
    S_ = int(r * 2.6)
    im = Image.new("RGBA", (S_, S_), (0, 0, 0, 0))
    c = S_ / 2

    def pts(rr):
        out = []
        for k in range(10):
            a = -math.pi / 2 + k * math.pi / 5
            q = rr if k % 2 == 0 else rr * 0.45
            out.append((c + q * math.cos(a), c + q * math.sin(a)))
        return out
    d = ImageDraw.Draw(im)
    sh = Image.new("RGBA", im.size, (0, 0, 0, 0))
    ImageDraw.Draw(sh).polygon([(x + 4, y + 6) for x, y in pts(r * 1.12)], fill=(40, 20, 10, 120))
    im.alpha_composite(sh.filter(ImageFilter.GaussianBlur(3)))
    d.polygon(pts(r * 1.12), fill=(255, 255, 255))
    base = Image.new("RGBA", im.size, cor + (255,))
    g = Image.new("L", im.size, 0)
    gd = ImageDraw.Draw(g)
    for y in range(S_):  # luz de cima à esquerda
        gd.line((0, y, S_, y), fill=int(140 * max(0, 1 - y / S_ * 1.4)))
    clara = Image.new("RGBA", im.size, (255, 255, 255, 255))
    base = Image.composite(clara, base, g)
    m = Image.new("L", im.size, 0)
    ImageDraw.Draw(m).polygon(pts(r), fill=255)
    im.paste(base, (0, 0), m)
    if brilho:
        rnd = random.Random(seed)
        dd = ImageDraw.Draw(im)
        for _ in range(int(r * 0.9)):
            x, y = rnd.uniform(c - r * 0.7, c + r * 0.7), rnd.uniform(c - r * 0.7, c + r * 0.7)
            if m.getpixel((int(x), int(y))):
                q = rnd.uniform(1, 2.6)
                dd.ellipse((x - q, y - q, x + q, y + q), fill=(255, 255, 255, int(rnd.uniform(90, 220))))
    return im


@lru_cache(None)
def poster(k=1.0):
    """Pôster A3 (proporção 1:1,414) em letras recortadas. k = escala (1 = 1000x1414)."""
    pw, ph = int(1000 * k), int(1414 * k)
    img = Image.new("RGBA", (pw, ph), (252, 247, 236, 255))
    d = ImageDraw.Draw(img)
    rnd = random.Random(5)
    for _ in range(int(9000 * k * k)):  # fibra do papel
        x, y = rnd.uniform(0, pw), rnd.uniform(0, ph)
        d.point((x, y), fill=(236, 228, 210))
    # faixa vermelha no topo com flocos
    d.rectangle((0, 0, pw, int(250 * k)), fill=VERM)
    for _ in range(14):
        f = DC.floco(rnd.uniform(14, 30) * k, a=140)
        img.alpha_composite(f, (int(rnd.uniform(0, pw - f.width)), int(rnd.uniform(0, 250 * k - f.height))))
    sel = E.pilula("ESPECIAL DE NATAL", int(46 * k), VERDE, BR, fonte_titulo=True)
    centro(img, sel, pw / 2, 170 * k)
    t1 = palavra_recortada("DOMINGO", int(120 * k), 3)
    t1 = t1.resize((int(min(t1.width, pw * 0.94)), int(t1.height * min(t1.width, pw * 0.94) / t1.width)), Image.LANCZOS)
    centro(img, t1, pw / 2, 395 * k)
    t2 = palavra_recortada("DE", int(84 * k), 9)
    centro(img, t2, pw / 2, 545 * k)
    t3 = palavra_recortada("JOGOS", int(140 * k), 14)
    t3 = t3.resize((int(min(t3.width, pw * 0.9)), int(t3.height * min(t3.width, pw * 0.9) / t3.width)), Image.LANCZOS)
    centro(img, t3, pw / 2, 700 * k)
    for x, y, r, c, s_ in ((90, 330, 46, (214, 40, 46), 1), (910, 520, 40, DOURADO, 2), (110, 640, 34, (40, 90, 170), 3),
                           (905, 300, 30, DOURADO, 4), (880, 820, 26, (214, 40, 46), 5)):
        centro(img, estrela(r * k, c, seed=s_), x * k, y * k)
    # data em fita
    dt = E.pilula("DOMINGO, 13/12 · 13H ÀS 19H", int(52 * k), AMA, MAR, fonte_titulo=True)
    dt = dt.rotate(-2, expand=True, resample=Image.BICUBIC)
    centro(img, dt, pw / 2, 880 * k)
    d.text((pw / 2, 975 * k), "Beca’s Café · Rua Sorocaba, 35 · Mauá", font=E.fig(int(40 * k), 800), fill=MAR,
           anchor="mm")
    d.text((pw / 2, 1065 * k), "R$ 40", font=E.lilita(int(96 * k)), fill=LAR, anchor="mm", stroke_width=int(5 * k),
           stroke_fill=MAR)
    d.text((pw / 2, 1140 * k), "R$ 25 viram consumação no café", font=E.fig(int(36 * k), 800), fill=MAR, anchor="mm")
    d.text((pw / 2, 1190 * k), "+ jogos e monitoria a tarde toda", font=E.fig(int(32 * k), 700), fill=MAR, anchor="mm")
    d.rounded_rectangle((70 * k, 1235 * k, pw - 70 * k, 1305 * k), int(34 * k), fill=PET)
    d.text((pw / 2, 1270 * k), "SÓ 30 VAGAS · SÓ COM RESERVA", font=E.lilita(int(42 * k)), fill=BR, anchor="mm")
    pc = TB.parceria(int(70 * k))
    centro(img, pc, pw / 2, 1360 * k)
    return img


def parede(w=1500, h=2400, seed=2):
    """Parede de tijolo desenhada (tijolos com variação de cor, rejunte claro, luz suave)."""
    rnd = random.Random(seed)
    img = Image.new("RGB", (w, h), (196, 186, 172))
    d = ImageDraw.Draw(img)
    bw, bh, j = 150, 52, 9
    for row, y in enumerate(range(-bh, h, bh + j)):
        off = (bw + j) / 2 if row % 2 else 0
        x = -off
        while x < w:
            base = rnd.choice([(150, 70, 52), (138, 62, 46), (160, 82, 60), (128, 58, 44), (170, 92, 66)])
            v = rnd.uniform(-12, 12)
            c = tuple(int(max(0, min(255, q + v))) for q in base)
            d.rectangle((x, y, x + bw, y + bh), fill=c)
            x += bw + j
    a = np.array(img).astype(np.float32)
    a += np.random.default_rng(seed).normal(0, 7, a.shape)
    yy, xx = np.mgrid[0:h, 0:w]
    luz = 1.08 - 0.25 * ((xx / w - 0.45) ** 2 + (yy / h - 0.35) ** 2)
    a *= luz[..., None]
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(0.6)).convert("RGBA")


@lru_cache(None)
def cena_parede():
    """Parede + 2 pôsteres velhos já colados (Sua Vez) nos lados; o meio fica livre."""
    pa = parede()
    for cx, txt, cor in ((150, "ALUGUE JOGOS\nDE TABULEIRO", PET), (1350, "JOGOS NA\nSUA FESTA", LAR)):
        p = Image.new("RGBA", (420, 594), (246, 242, 232, 255))
        dd = ImageDraw.Draw(p)
        dd.text((210, 230), txt, font=E.lilita(54), fill=cor, anchor="mm", align="center")
        lg = E.logo(230)
        p.alpha_composite(lg, (95, 380))
        p = p.rotate(random.Random(cx).uniform(-2, 2), expand=True, resample=Image.BICUBIC)
        sh = Image.new("RGBA", p.size, (0, 0, 0, 0))
        sh.putalpha(p.getchannel("A").point(lambda v: int(v * 0.35)))
        pa.alpha_composite(sh.filter(ImageFilter.GaussianBlur(8)), (int(cx - p.width / 2 + 8), 905 + 10))
        pa.alpha_composite(p, (int(cx - p.width / 2), 905))
    return pa


PCX, PCY = 750, 1210          # centro do pôster novo na parede
PK = 0.74                     # escala do pôster na parede (1000 px * 0,56 = 560)


def fita(w=110, rot=0):
    im = Image.new("RGBA", (w, 38), (238, 228, 196, 210))
    d = ImageDraw.Draw(im)
    for x in range(0, w, 7):
        d.line((x, 0, x, 3), fill=(0, 0, 0, 0))
        d.line((x + 3, 35, x + 3, 38), fill=(0, 0, 0, 0))
    return im.rotate(rot, expand=True, resample=Image.BICUBIC)


T_ENTRA, T_DESENROLA, T_FITA, T_ZOOM, T_CTA_P, DUR_P = 0.25, 1.3, 2.2, 4.4, 9.2, 13.6


def poster_na_parede(t):
    pa = cena_parede().copy()
    pr = poster(PK * 1.0)
    if t >= T_ENTRA:
        if t < T_DESENROLA:  # chega enrolado (cilindro) pela direita
            u = ease((t - T_ENTRA) / (T_DESENROLA - T_ENTRA))
            rolo = Image.new("RGBA", (pr.width, 70), (240, 234, 220, 255))
            ImageDraw.Draw(rolo).rectangle((0, 0, pr.width - 1, 69), outline=(200, 190, 170), width=3)
            x = PCX + (1 - u) * 900
            centro(pa, rolo.rotate(8 * (1 - u), expand=True), x, PCY - pr.height / 2 + 35)
        else:  # desenrola de cima pra baixo
            u = ease((t - T_DESENROLA) / (T_FITA - T_DESENROLA))
            hh = max(70, int(pr.height * u))
            vis = pr.crop((0, 0, pr.width, hh))
            sh = Image.new("RGBA", vis.size, (0, 0, 0, 0))
            sh.putalpha(Image.new("L", vis.size, 90))
            y0 = int(PCY - pr.height / 2)
            pa.alpha_composite(sh.filter(ImageFilter.GaussianBlur(10)), (int(PCX - pr.width / 2 + 10), y0 + 12))
            pa.alpha_composite(vis, (int(PCX - pr.width / 2), y0))
            if u < 1:  # rolinho na ponta de baixo
                rolo = Image.new("RGBA", (pr.width, 46), (232, 224, 206, 255))
                ImageDraw.Draw(rolo).line((0, 10, pr.width, 10), fill=(255, 255, 255), width=4)
                pa.alpha_composite(rolo, (int(PCX - pr.width / 2), y0 + hh - 23))
    if t >= T_FITA:
        y0, y1 = PCY - pr.height / 2, PCY + pr.height / 2
        x0, x1 = PCX - pr.width / 2, PCX + pr.width / 2
        for k, (x, y, r) in enumerate(((x0 + 20, y0 + 6, -32), (x1 - 20, y0 + 6, 30), (x0 + 20, y1 - 6, 30),
                                       (x1 - 20, y1 - 6, -30))):
            if t >= T_FITA + k * 0.12:
                centro(pa, fita(120, r), x, y)
    return pa


def cam_poster(t):
    """Câmera: plano geral levemente balançando (mão) → aproxima o pôster."""
    z0 = 1.0
    z1 = min(2400 / poster(PK).height * 0.86, 1500 / poster(PK).width * 0.94)   # pôster ocupando ~82% da altura
    u = ease((t - T_ZOOM) / 1.6)
    z = z0 + (z1 - z0) * u
    cx = 750 + (PCX - 750) * u + 6 * math.sin(t * 1.3)
    cy = 1200 + (PCY - 1200) * u + 5 * math.sin(t * 1.7 + 1)
    return z, cx, cy


def quadro_poster(t, modo="reels"):
    pa = poster_na_parede(t)
    z, cx, cy = cam_poster(t)
    base = 2400 / H
    ww, hh = W * base / z, H * base / z
    x0, y0 = min(max(cx - ww / 2, 0), 1500 - ww), min(max(cy - hh / 2, 0), 2400 - hh)
    img = pa.resize((W, H), Image.BICUBIC, box=(x0, y0, x0 + ww, y0 + hh))
    # se o zoom passa da resolução do pôster, cola o pôster em alta por cima (fica nítido)
    if t >= T_FITA and z > 1.3:
        hi = poster(1.4)
        pw = poster(PK).width * z / base
        ph = poster(PK).height * z / base
        px = (PCX - poster(PK).width / 2 - x0) / base * z
        py = (PCY - poster(PK).height / 2 - y0) / base * z
        img.alpha_composite(hi.resize((int(pw), int(ph)), Image.LANCZOS), (int(px), int(py)))
    vin = Image.new("L", (W, H), 0)
    ImageDraw.Draw(vin).ellipse((-300, -200, W + 300, H + 200), fill=255)
    vin = vin.filter(ImageFilter.GaussianBlur(160))
    img = Image.composite(img, Image.blend(img, Image.new("RGBA", (W, H), (0, 0, 0, 255)), 0.35), vin)
    # rótulos da ref. (azul, retos): já no 1º quadro
    if t < T_ZOOM + 0.2:
        E.cola(img, E.pilula("SAVE THE DATE", 54, (40, 64, 180), BR, fonte_titulo=True), W / 2, 330, 0, 1, 1)
        E.cola(img, E.pilula("DOMINGO, 13/12", 54, (40, 64, 180), BR, fonte_titulo=True), W / 2, 1600, 0, 1, 1)
    if t >= T_CTA_P:
        K.escurece(img, 1460, 1900, 190)
        K.poe(img, E.pilula("SÓ 30 VAGAS · SÓ COM RESERVA", 46, VERM, BR, fonte_titulo=True), W / 2, 1600, t,
              T_CTA_P + 0.05, -1)
        K.poe(img, E.pilula("RESERVE PELO LINK NA BIO", 44, AMA, MAR, fonte_titulo=True), W / 2, 1720, t,
              T_CTA_P + 0.35, 1)
    K.marca(img)
    return img.convert("RGB")


def audio_poster(nome):
    ev = [(T_ENTRA, S.arrasta(0.5), 0.5), (T_DESENROLA, S.arrasta(0.9), 0.6)]
    ev += [(T_FITA + k * 0.12, S.tic(k % 2 == 0), 0.45) for k in range(4)]
    ev += [(T_ZOOM, S.sopro(0.8), 0.35), (T_CTA_P, S.sino(), 0.45)]
    return ev, S.musica_cafe(DUR_P + 0.5)


def imprimir():
    pasta = os.path.join(OUT, "natal_poster")
    os.makedirs(pasta, exist_ok=True)
    a3 = poster(3.508).convert("RGB")   # 3508 x 4960 = A3 a 300 dpi
    a3.save(os.path.join(pasta, "poster_A3.png"))
    a3.save(os.path.join(pasta, "poster_A3.pdf"), resolution=300)
    # post 1080x1350 = o pôster na parede; story = plano um pouco mais aberto
    pa = poster_na_parede(T_FITA + 1)
    post = pa.crop((PCX - 520, PCY - 650, PCX + 520, PCY + 650)).resize((1080, 1350), Image.LANCZOS)
    hi = poster(1.4)
    k = 1080 / 1040
    pr = poster(PK)
    post.alpha_composite(hi.resize((int(pr.width * k), int(pr.height * k)), Image.LANCZOS),
                         (int((520 - pr.width / 2) * k), int((650 - pr.height / 2) * k)))
    post.convert("RGB").save(os.path.join(pasta, "post.png"))
    st = Image.new("RGBA", (1080, 1920))
    st.alpha_composite(pa.crop((PCX - 600, PCY - 1066, PCX + 600, PCY + 1067)).resize((1080, 1920), Image.LANCZOS))
    k2 = 1080 / 1200
    st.alpha_composite(hi.resize((int(pr.width * k2), int(pr.height * k2)), Image.LANCZOS),
                       (int((600 - pr.width / 2) * k2), int((1066 - pr.height / 2) * k2)))
    K.escurece(st, 1540, 1900, 170)
    E.cola(st, E.pilula("RESERVE PELO LINK NA BIO", 44, AMA, MAR, fonte_titulo=True), W / 2, 1700, 0, 1, 1)
    st.convert("RGB").save(os.path.join(pasta, "story.png"))
    print("ok", pasta)


# ================================================================ GRADE AESTHETIC
GRADE_FOTOS = [("patio", 0.4), ("bebidas", 0.5), ("boop", 0.4), ("croissant", 0.5), ("flamecraft", 0.5),
               ("cartas", 0.5), ("lanche", 0.5), ("seasalt", 0.5), ("parede", 0.4), ("monkey", 0.4), ("cidade", 0.5),
               ("bolo", 0.5)]
# tempos tirados da própria montagem da referência (cada troca cai numa batida da música)
_EV = [0.57, 1.03, 1.47, 1.73, 1.97, 2.23, 2.43]
T_TILE = [t for t, n in zip(_EV, [1, 1, 2, 2, 2, 2, 2]) for _ in range(n)]
CORTES = [3.37, 3.83, 4.33, 4.57, 4.80, 5.03, 5.23, 5.70, 6.20, 6.67, 7.13, 7.40, 7.57, 7.87, 8.03, 8.53, 9.00, 9.23,
          9.47, 9.97, 10.40, 10.87]
T_GRADE_FIM = CORTES[0]
TELA = [("patio", 0.4), ("bebidas", 0.5), ("cartas", 0.5), ("croissant", 0.5), ("boop", 0.4), ("lanche", 0.5),
        ("flamecraft", 0.5), ("parede", 0.4), ("seasalt", 0.5), ("monkey", 0.4), ("bolo", 0.5), ("cidade", 0.5)]
T_TELA_FIM = 11.57
DUR_G = 14.6


@lru_cache(None)
def foto_g(nome):
    if nome == "parede":
        return quadro_bruto("20261106_150726.mp4", 1.6)
    if nome == "bolo":
        return quadro_bruto("20261106_151311.mp4", 1.2)
    return foto(nome)


def aquece(im):
    """Cor de Natal 'aesthetic': quente, um pouco menos saturada, sombras levantadas."""
    a = np.asarray(im.convert("RGB")).astype(np.float32) / 255
    a = 0.06 + a * 0.92
    a[..., 0] *= 1.05
    a[..., 2] *= 0.92
    g = a.mean(2, keepdims=True)
    a = g + (a - g) * 0.9
    return Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8)).convert("RGBA")


@lru_cache(None)
def tile(nome, ay, w, h):
    return aquece(ImageOps.fit(foto_g(nome), (w, h), Image.LANCZOS, centering=(0.5, ay)))


@lru_cache(None)
def cheia(nome, ay):
    return aquece(ImageOps.fit(foto_g(nome), (W + 140, H + 250), Image.LANCZOS, centering=(0.5, ay)))


@lru_cache(None)
def titulo_cursivo(s=150):
    f = fonte("GreatVibes-Regular.ttf", s)
    txt = "Domingo de Jogos"
    d = ImageDraw.Draw(Image.new("L", (1, 1)))
    w = int(d.textlength(txt, font=f)) + 80
    im = Image.new("RGBA", (w, int(s * 1.5)), (0, 0, 0, 0))
    sh = Image.new("RGBA", im.size, (0, 0, 0, 0))
    ImageDraw.Draw(sh).text((40, s * 0.15), txt, font=f, fill=(0, 0, 0, 170))
    im.alpha_composite(sh.filter(ImageFilter.GaussianBlur(8)))
    ImageDraw.Draw(im).text((40, s * 0.15), txt, font=f, fill=(255, 250, 240))
    if im.width > W - 60:
        im = im.resize((W - 60, int(im.height * (W - 60) / im.width)), Image.LANCZOS)
    return im


@lru_cache(None)
def subtitulo():
    f = E.fig(40, 800)
    txt = "E S P E C I A L   D E   N A T A L   ·   1 3 / 1 2"
    d = ImageDraw.Draw(Image.new("L", (1, 1)))
    w = int(d.textlength(txt, font=f)) + 40
    im = Image.new("RGBA", (w, 70), (0, 0, 0, 0))
    sh = Image.new("RGBA", im.size, (0, 0, 0, 0))
    ImageDraw.Draw(sh).text((20, 12), txt, font=f, fill=(0, 0, 0, 180))
    im.alpha_composite(sh.filter(ImageFilter.GaussianBlur(5)))
    ImageDraw.Draw(im).text((20, 12), txt, font=f, fill=(255, 246, 228))
    if im.width > W - 80:
        im = im.resize((W - 80, int(im.height * (W - 80) / im.width)), Image.LANCZOS)
    return im


def titulos(img, t):
    centro(img, titulo_cursivo(), W / 2, 830)
    centro(img, subtitulo(), W / 2, 960)
    pl = E.pilula("SÓ 30 VAGAS · SÓ COM RESERVA", 34, VERM, BR, fonte_titulo=True)
    centro(img, pl, W / 2, 1060)


def quadro_grade(t, modo="reels"):
    img = Image.new("RGBA", (W, H), (12, 8, 8, 255))
    if t < T_GRADE_FIM:
        cols, lins, m = 3, 4, 10
        tw, th = (W - (cols + 1) * m) // cols, (H - (lins + 1) * m) // lins
        d = ImageDraw.Draw(img)
        ordem = [5, 0, 10, 3, 8, 1, 6, 11, 2, 9, 4, 7]
        for k, idx in enumerate(ordem):
            c, l = idx % cols, idx // cols
            x, y = m + c * (tw + m), m + l * (th + m)
            d.rectangle((x - 2, y - 2, x + tw + 1, y + th + 1), outline=(120, 20, 24), width=3)
            if t >= T_TILE[k]:
                nome, ay = GRADE_FOTOS[idx]
                img.alpha_composite(tile(nome, ay, tw, th), (x, y))
        K.escurece(img, 640, 1180, 200)
        titulos(img, t)
    elif t < T_TELA_FIM:
        k = max(i for i in range(len(CORTES)) if CORTES[i] <= t)
        fim = CORTES[k + 1] if k + 1 < len(CORTES) else T_TELA_FIM
        u = (t - CORTES[k]) / (fim - CORTES[k])
        nome, ay = TELA[k % len(TELA)]
        im = cheia(nome, ay)
        if k >= len(TELA):          # 2ª passada: aproxima ao contrário pra não repetir igual
            u = 1 - u
        z = 1 + 0.05 * u
        ww, hh = (W + 140) / z, (H + 250) / z
        x0, y0 = ((W + 140) - ww) / 2, ((H + 250) - hh) / 2
        img.alpha_composite(im.resize((W, H), Image.BICUBIC, box=(x0, y0, x0 + ww, y0 + hh)))
        K.escurece(img, 640, 1180, 150)
        titulos(img, t)
    else:
        convite(img, t, T_TELA_FIM, "VEM PRO NOSSO\nNATAL DE JOGOS!")
    if t < T_TELA_FIM:
        K.marca(img)
    return img.convert("RGB")


def audio_grade(nome):
    ev = []   # sem efeitos: a música é a da trend (ele põe/ou entra a da referência)
    return ev, S.musica_cafe(DUR_G + 0.5)


# ================================================================ AGENDA (áudio do Grinch)
# tempos das falas medidos no áudio da referência (Whisper): a trilha deles começa no "É muita audácia..."
LINHAS = [(11.28, "4h00", "hora da autocompaixão", None),
          (14.18, "4h30", "contemplar o abismo", None),
          (17.90, "5h00", "solucionar a fome do mundo", "(e não contar a ninguém)"),
          (22.18, "5h30", "malhar o corpinho", None),
          (24.42, "6h30", "jantar comigo mesmo", "(não dá pra cancelar de novo)"),
          (28.06, "7h00", "lutar contra meu lado bom", "(e vencer)")]
T_ABRE, T_OCUPADO, T_RISCA, T_NOVO, T_CTA_A = 5.5, 31.66, 33.0, 34.0, 38.2
DUR_A = 43.0
PG_X, PG_Y, PG_W, PG_H = 90, 300, 900, 1300
TINTA = (30, 44, 110)


@lru_cache(None)
def pagina():
    pg = Image.new("RGBA", (PG_W, PG_H), (252, 248, 238, 255))
    d = ImageDraw.Draw(pg)
    rnd = random.Random(3)
    for _ in range(7000):
        d.point((rnd.uniform(0, PG_W), rnd.uniform(0, PG_H)), fill=(238, 230, 214))
    d.rectangle((0, 0, PG_W, 170), fill=(248, 240, 224))
    d.text((60, 60), "DOMINGO", font=E.lilita(64), fill=VERM)
    d.text((PG_W - 60, 62), "13 DEZ", font=E.lilita(64), fill=MAR, anchor="ra")
    for y in range(230, PG_H - 40, 86):
        d.line((40, y, PG_W - 40, y), fill=(196, 210, 230), width=2)
    d.line((150, 180, 150, PG_H - 30), fill=(232, 150, 150), width=3)
    for x in range(70, PG_W - 40, 70):  # espiral
        d.ellipse((x - 14, -14, x + 14, 14), fill=(120, 120, 128))
    sh = Image.new("RGBA", (PG_W + 40, PG_H + 40), (0, 0, 0, 0))
    ImageDraw.Draw(sh).rounded_rectangle((20, 26, PG_W + 20, PG_H + 26), 18, fill=(40, 10, 10, 130))
    sh = sh.filter(ImageFilter.GaussianBlur(14))
    m = Image.new("L", pg.size, 0)
    ImageDraw.Draw(m).rounded_rectangle((0, 0, PG_W - 1, PG_H - 1), 18, fill=255)
    sh.paste(pg, (0, 0), m)
    return sh


@lru_cache(None)
def linha_img(hora, txt, sub):
    f, f2 = fonte("caveat", 62), fonte("caveat", 46)
    im = Image.new("RGBA", (PG_W - 60, 160), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.text((10, 10), hora, font=f, fill=VERM)
    d.text((140, 10), txt, font=f, fill=TINTA)
    if sub:
        d.text((150, 82), sub, font=f2, fill=(90, 100, 140))
    return im


def escreve(img, im, x, y, u):
    """Revela a escrita da esquerda pra direita (u 0→1)."""
    if u <= 0:
        return
    bb = im.getbbox() or (0, 0, 1, 1)
    w = int(bb[0] + (bb[2] - bb[0]) * min(1, u))
    img.alpha_composite(im.crop((0, 0, max(1, w), im.height)), (int(x), int(y)))


def fundo_agenda(t):
    f = fundo_vermelho().copy()
    f.alpha_composite(D._luzes(int(max(0, t) * 2.5) % 2), (0, 0))
    return f


@lru_cache(None)
def cartao_convite():
    c = E.bloco(820, 560, CREME, raio=30, ow=7, sombra=14).copy()
    d = ImageDraw.Draw(c)
    d.text((410, 70), "VOCÊ ESTÁ CONVIDADO!", font=E.lilita(52), fill=VERM, anchor="mm")
    d.text((410, 170), "DOMINGO DE JOGOS", font=E.lilita(80), fill=LAR, anchor="mm", stroke_width=4, stroke_fill=MAR)
    d.text((410, 245), "especial de Natal", font=fonte("GreatVibes-Regular.ttf", 64), fill=VERDE, anchor="mm")
    sel = E.pilula("DOMINGO, 13/12 · 13H ÀS 19H", 38, AMA, MAR, fonte_titulo=True)
    c.alpha_composite(sel, (int(410 - sel.width / 2), 300))
    d.text((410, 420), "Beca’s Café · Rua Sorocaba, 35 · Mauá", font=E.fig(34, 800), fill=MAR, anchor="mm")
    d.text((410, 488), "SÓ 30 VAGAS · SÓ COM RESERVA", font=E.lilita(38), fill=PET, anchor="mm")
    return c


def quadro_agenda(t, modo="reels"):
    img = Image.new("RGBA", (W, H), (0, 0, 0, 255))
    if t >= T_CTA_A:
        convite(img, t, T_CTA_A)
        return img.convert("RGB")
    img.alpha_composite(fundo_agenda(t))
    if t < T_ABRE + 0.5:   # o convite chegando (já no 1º quadro)
        E.cola(img, E.pilula("QUANDO ME CONVIDAM PRO", 46, BR, MAR, fonte_titulo=True), W / 2, 330, -1, 1, 1)
        sai = ease((t - T_ABRE) / 0.5) if t > T_ABRE else 0
        E.cola(img, cartao_convite(), W / 2 - sai * 1200, 960 + 8 * math.sin(t * 2), -3 + 2 * math.sin(t * 1.3), 1, 1)
        if t > 2.0:
            E.cola(img, E.pilula("...ASSIM, EM CIMA DA HORA:", 44, AMA, MAR, fonte_titulo=True), W / 2, 1400, 1, 1, 1)
    if t >= T_ABRE:
        u = ease((t - T_ABRE) / 0.6)
        pg = pagina()
        img.alpha_composite(pg, (int(PG_X + (1 - u) * 1100), PG_Y))
        if u >= 1:
            E.cola(img, E.pilula("MINHA AGENDA:", 44, BR, MAR, fonte_titulo=True), W / 2, 230, -2, 1, 1)
            for k, (ti, hora, txt, sub) in enumerate(LINHAS):
                y = PG_Y + 230 - 70 + k * 172 + 20
                escreve(img, linha_img(hora, txt, sub), PG_X + 30, y, (t - ti) / 0.9)
            if t >= T_OCUPADO:   # carimbo
                st = Image.new("RGBA", (640, 190), (0, 0, 0, 0))
                sd = ImageDraw.Draw(st)
                sd.rounded_rectangle((6, 6, 634, 184), 26, outline=VERM + (230,), width=12)
                sd.text((320, 95), "OCUPADO", font=E.lilita(130), fill=VERM + (230,), anchor="mm")
                st = st.rotate(14, expand=True, resample=Image.BICUBIC)
                s = 1 + 0.6 * max(0, 1 - (t - T_OCUPADO) / 0.15)
                E.cola(img, st, W / 2, PG_Y + 700, 0, s, 1)
            if t >= T_RISCA:   # risca tudo
                d = ImageDraw.Draw(img)
                for k in range(len(LINHAS)):
                    uk = min(1, max(0, (t - T_RISCA - k * 0.08) / 0.25))
                    if uk <= 0:
                        continue
                    y = PG_Y + 230 - 70 + k * 172 + 20 + 50
                    x0, x1 = PG_X + 40, PG_X + 40 + (PG_W - 100) * uk
                    d.line((x0, y, x1, y + 8), fill=VERM, width=9)
            if t >= T_NOVO:   # o plano novo
                nv = Image.new("RGBA", (PG_W - 40, 260), (0, 0, 0, 0))
                nd = ImageDraw.Draw(nv)
                nd.text((20, 10), "13h às 19h:", font=fonte("caveat", 84), fill=VERDE)
                nd.text((20, 110), "DOMINGO DE JOGOS NO BECA’S!", font=fonte("caveat", 64), fill=VERDE)
                ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
                ov.alpha_composite(Image.new("RGBA", (PG_W - 40, 290), (252, 248, 238, 235)),
                                   (PG_X + 20, PG_Y + 960))
                img.alpha_composite(ov)
                escreve(img, nv, PG_X + 30, PG_Y + 975, (t - T_NOVO) / 1.4)
                if t > T_NOVO + 1.5:
                    E.cola(img, E.pilula("MUDANÇA DE PLANOS.", 50, VERDE, BR, fonte_titulo=True), W / 2, 1700, -2, 1, 1)
    K.marca(img)
    return img.convert("RGB")


def audio_agenda(nome):
    ev = [(0.05, S.cartao(), 0.4), (T_ABRE, S.arrasta(0.6), 0.5)]
    ev += [(ti, S.arrasta(0.8), 0.25) for ti, *_ in LINHAS]
    ev += [(T_OCUPADO, S.estouro(), 0.6), (T_RISCA, S.arrasta(0.5), 0.5), (T_NOVO, S.arrasta(1.2), 0.35),
           (T_NOVO + 1.5, S.sino(), 0.5), (T_CTA_A, S.sopro(0.5, False), 0.4)]
    return ev, S.musica_pop(DUR_A + 0.5, 0.0)


# ================================================================ render
VIDEOS = {"poster": (quadro_poster, audio_poster, DUR_P), "grade": (quadro_grade, audio_grade, DUR_G),
          "agenda": (quadro_agenda, audio_agenda, DUR_A)}
ATUAL = [None]


def _render(fi):
    return VIDEOS[ATUAL[0]][0](fi / FPS).tobytes()


def main():
    args = sys.argv[1:]
    nome = args[0]
    ATUAL[0] = nome
    if nome == "poster" and "--imprimir" in args:
        imprimir()
        return
    quadro, audio, dur = VIDEOS[nome]
    if "--frame" in args:
        ts = [float(a) for a in args[args.index("--frame") + 1:] if not a.startswith("--")]
        K.folha([quadro(t) for t in ts], os.path.join(OUT, f"frames_natal_{nome}.jpg"))
        print("DUR", dur)
        return
    ev, mus = audio(nome)
    com = os.path.join(OUT, f"natal_{nome}_com.wav")
    sem = os.path.join(OUT, f"natal_{nome}_sem.wav")
    S.grava(com, dur, ev, mus, musica_ganho=0.42, fx_ganho=0.75)
    S.grava(sem, dur, ev, None, fx_ganho=0.75)
    K.entrega(f"natal_{nome}", dur, _render, com, sem)
    print("ok", nome, dur)


if __name__ == "__main__":
    main()
