#!/usr/bin/env python3
"""boop. EM 1 MINUTO OU MENOS (gravado em 20/dez/2026: a Jéssica explicando + o Erik jogando na mesa).

Brutos (fora do git) em brutos/: VID_20261220_05xxxx = ela falando (câmera da frente, ESPELHADA), uma fala por
arquivo, várias tentativas; 20261220_11xxxx = a mesa (a cama do boop. com a caixa atrás), na ordem do roteiro.
brutos/fala.mov = as melhores tentativas emendadas e já desespelhadas (comando no fim deste arquivo);
brutos/wfala.json = palavras (Whisper medium).

Edição: rosto dela nas falas olhando pra câmera, cenas da mesa intercaladas nas regras, placas no estilo da caixa
(azul-marinho, lilás das patinhas, branco), cronômetro de 1:00, asterisco no boop ("empurra os seus também"),
carimbo "EXPLICADO EM N SEGUNDOS!" e tela final sobre o close da caixa deles. SEM música e SEM efeitos.

    python3 boop.py --texto
    python3 boop.py --frame 2 10 20      # out/frames.jpg
    python3 boop.py                      # out/boop.mp4

fala.mov:  053322 0.40-4.55 | 054313 3.25-10.90 | 054604 9.95-20.65 | 054704 11.75-21.75 | 054959 4.30-18.30 |
           055205 12.30-18.40 | 055624 0.45-8.20   (fps=30, hflip, concat)
"""
import argparse
import json
import os
import re
import subprocess
import sys
import wave
from functools import lru_cache

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

ROOT = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(ROOT)
sys.path.insert(0, os.path.join(REPO, "comum"))
sys.path.insert(0, os.path.join(REPO, "listas-reels"))
from motor import W, H, FPS, ease, seg, out_back, logo_card, cola, folha, ffmpeg  # noqa: E402
import base  # noqa: E402
from base import texto  # noqa: E402

base.FONTES["serif"] = "comum/fontes/DMSerifDisplay-Regular.ttf"

BR = os.path.join(ROOT, "brutos")
OUT = os.path.join(ROOT, "out")
MARROM, AMARELO, BRANCO = (63, 36, 18), (255, 199, 31), (250, 250, 250)
NAVY, NAVY2, LILAS, LARANJA, VERMELHO = (30, 36, 82), (46, 54, 112), (160, 164, 236), (240, 150, 50), (214, 52, 60)
AZUL = (62, 96, 178)
GRADE = "hqdn3d=1.5:1.5:3:3,unsharp=5:5:0.3:5:5:0.0,eq=contrast=1.02:saturation=1.03"
RNN = os.path.join(REPO, "comum", "rnnn", "sh.rnnn")
VOZ = (f"highpass=f=80,arnndn=m={RNN}:mix=0.85,afftdn=nr=8:nf=-48,equalizer=f=250:t=q:w=1.2:g=-2,"
       "equalizer=f=3200:t=q:w=1.4:g=1.5")
SR = 44100
PAUSA_MIN, RESPIRO = 0.22, 0.12
PROTEGE = [(16.80, 17.30)]   # o "p" do "boop" fica inteiro
FINAL = 4.2
Y_LEG = 1490
FALA = "fala"
PAL = json.load(open(os.path.join(BR, "wfala.json")))      # [[palavra, ini, fim]]
FICHA = "2 jogadores · 30 min · 10+"        # Rejoy, 20/dez

# cenas da mesa (arquivo, início, fim)
CAMA = [("110659", 0.0, 2.0)]
COLOCA = [("110659", 2.0, 7.6)]
BOOP = [("110659", 8.0, 15.0)]
EXCECAO = [("110827", 3.0, 9.8)]   # inclui o dedo apontando os gatinhos cinzas (6,3–7,8 s)
BORDA = [("110659", 15.0, 20.8)]
TRES = [("111048", 1.8, 6.8), ("111048", 9.0, 12.3)]
GANHA = [("111147", 0.0, 7.9)]

# (nome, [(1ª palavra, última palavra, fim fixo)], segundos de rosto (None = só rosto), cenas, placa)
ITENS = [
    ("gancho", [(0.0, 3.34)], None, [], "BOOP. EM 1 MINUTO OU MENOS"),
    ("jogadores", [(4.82, 7.56)], None, [], "2 JOGADORES · 8 GATINHOS CADA"),
    ("cama", [(8.06, 11.10, 11.62)], 1.1, CAMA, "A CAMA É O TABULEIRO"),
    ("coloca", [(12.48, 15.28, None, 12.45)], 0.9, COLOCA, "COLOCA 1 GATINHO NUM LUGAR LIVRE"),
    ("boop", [(16.04, 21.92)], 1.1, BOOP, "BOOP! EMPURRA 1 CASA PRA LONGE"),
    ("excecao", [(23.10, 27.50)], 0.0, EXCECAO, "TEM PEÇA ATRÁS? NÃO EMPURRA"),
    ("borda", [(27.82, 31.94)], 0.0, BORDA, "CAIU DA CAMA? VOLTA PRA MÃO DO DONO"),
    ("tres", [(33.18, 37.38)], 0.0, TRES, "3 GATINHOS EM LINHA = 3 GATÕES"),
    ("gatoes", [(38.10, 42.86, None, 38.08)], None, [], "GATÃO EMPURRA TODO MUNDO"),
    ("gatinho", [(43.68, 46.00)], None, [], "GATINHO NÃO EMPURRA GATÃO"),
    ("ganha", [(47.36, 52.18)], 0.9, GANHA, "3 GATÕES EM LINHA = VITÓRIA!"),
    ("fim", [(53.24, 55.46)], None, [], None),
    ("cta", [(56.00, 59.92)], None, [], "LINK NA BIO · @SUAVEZ_BG"),
]
CORRIGE = {"bupi": "boop.", "boop": "boop", "minuto": "minuto ou"}


# ---------------------------------------------------------------- voz
def voz():
    os.makedirs(OUT, exist_ok=True)
    cam = os.path.join(OUT, f"_voz_{FALA}.wav")
    if not os.path.exists(cam):
        subprocess.run([ffmpeg(), "-y", "-loglevel", "error", "-i", os.path.join(BR, FALA + ".mov"), "-vn", "-ac", "1",
                        "-ar", str(SR), "-af", VOZ, cam], check=True)
    with wave.open(cam) as w:
        return np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float64) / 32768


@lru_cache(None)
def _x():
    return voz()


@lru_cache(None)
def energia():
    x = _x()
    j = int(0.02 * SR)
    n = len(x) // j
    return 10 * np.log10(np.mean(x[:n * j].reshape(n, j) ** 2, 1) + 1e-10)


def pal():
    return [(s, e, w.strip()) for w, s, e in PAL]


@lru_cache(None)
def faixa(lo, hi):
    x = _x()
    j = int(0.02 * SR)
    n = len(x) // j - 1
    out = np.zeros(n + 2)
    for k0 in range(0, n, 4000):
        k1 = min(n, k0 + 4000)
        idx = np.arange(2 * j)[None, :] + (np.arange(k0, k1) * j)[:, None]
        S = np.abs(np.fft.rfft(x[idx] * np.hanning(2 * j), axis=1)) ** 2
        fr = np.fft.rfftfreq(2 * j, 1 / SR)
        out[k0:k1] = S[:, (fr > lo) & (fr < hi)].sum(1) / (S.sum(1) + 1e-12)
    return out


def limites(ini, ult, fim=None, comeco=None):
    ws = pal()
    i0 = min(range(len(ws)), key=lambda k: abs(ws[k][0] - ini))
    i1 = min(range(len(ws)), key=lambda k: abs(ws[k][0] - ult))
    a = max(0.0, ws[i0][0] - 0.8)
    if i0 > 0 and ws[i0 - 1][1] <= ws[i0][0] + 0.01:
        a = max(a, ws[i0 - 1][1] + 0.02)
    b = ws[i1][1] + 0.7
    if i1 + 1 < len(ws) and ws[i1 + 1][0] >= ws[i1][1] - 0.01:
        b = min(b, ws[i1 + 1][0] - 0.06)
    if fim:
        b = fim
    if comeco:
        a = comeco
    return a, b


@lru_cache(None)
def mascara():
    e = energia()
    piso = np.percentile(e, 10)
    n = len(e)
    nucleo, borda = (e > piso + 22) & (faixa(80, 1000)[:n] > 0.35), e > piso + 11
    sib = (faixa(4500, 22050)[:n] > 0.5) & (e > piso + 8)
    m = nucleo.copy()
    k = 0
    while k < n:
        if nucleo[k]:
            j = k
            while j < n and nucleo[j]:
                j += 1
            a = k
            while a > 0 and k - a < 6 and borda[a - 1] and not nucleo[a - 1]:
                a -= 1
            while a > 0 and k - a < 10 and sib[a - 1]:
                a -= 1
            b = j
            while b < n and b - j < 15 and borda[b] and not nucleo[b]:
                b += 1
            for pulo in range(4):
                if b + pulo < n and sib[b + pulo]:
                    b2 = b + pulo
                    while b2 < n and b2 - j < 20 and sib[b2]:
                        b2 += 1
                    b = b2
                    break
            m[a:b] = True
            k = j
        else:
            k += 1
    m2 = m.copy()
    k = 0
    while k < n:
        if not m[k]:
            j = k
            while j < n and not m[j]:
                j += 1
            if 0 < k and j < n and j - k <= 4:
                m2[k:j] = True
            k = j
        else:
            k += 1
    return m2


def sem_pausas(a, b):
    m = mascara()
    ja, jb = int(a / 0.02), int(np.ceil(b / 0.02))
    on = m[ja:jb]
    v = np.where(on)[0]
    if len(v):
        ja, jb = ja + max(0, v[0] - 2), ja + v[-1] + 6
        on = m[ja:jb]
    a0 = ja * 0.02
    out, k0, k, n = [], 0, 0, len(on)
    while k < n:
        if not on[k]:
            j = k
            while j < n and not on[j]:
                j += 1
            pa, pb = a0 + k * 0.02, a0 + j * 0.02
            protegida = any(pa < y and pb > x for x, y in PROTEGE)
            if (j - k) * 0.02 > PAUSA_MIN and k > 0 and j < n and not protegida:
                out.append((a0 + k0 * 0.02, a0 + k * 0.02 + RESPIRO))
                k0 = j - 2
            k = j
        else:
            k += 1
    out.append((a0 + k0 * 0.02, min(b + 0.15, jb * 0.02)))
    return [(x, y) for x, y in out if y - x > 0.05]


def nq(t0, d):
    return round((t0 + d) * FPS) - round(t0 * FPS)


@lru_cache(None)
def linha():
    tl, itens, t = [], [], 0.0
    for nome, trechos, rosto, cenas, placa in ITENS:
        ti = t
        for tr in trechos:
            a0, b0 = limites(*tr)
            for a, b in sem_pausas(a0, b0):
                if tl and a < tl[-1]["b"]:
                    a = tl[-1]["b"]
                if b - a < 0.06:
                    continue
                n = nq(t, b - a)
                tl.append(dict(item=nome, a=a, b=b, t0=t, n=n, t1=t + n / FPS))
                t += n / FPS
        itens.append(dict(nome=nome, t0=ti, t1=t, rosto=rosto, cenas=cenas, placa=placa))
    return tl, itens, t


@lru_cache(None)
def palavras_tl():
    tl, _, _ = linha()
    out, vistos = [], set()
    for p in tl:
        for w0, w1, w in pal():
            if w0 < p["b"] - 0.05 and w1 > p["a"] + min(0.08, (w1 - w0) / 2) and (w0, w) not in vistos:
                vistos.add((w0, w))
                limpo = re.sub(r"[^\wÀ-ú]", "", w.lower())
                if limpo in CORRIGE:
                    w = CORRIGE[limpo] + ("" if CORRIGE[limpo][-1] in ".!?" else re.sub(r"^[\wÀ-ú]+", "", w))
                out.append([p["t0"] + max(0.0, w0 - p["a"]), p["t0"] + min(w1, p["b"]) - p["a"], w])
    for k, w in enumerate(out):
        if w[2].startswith("Sua") and k > 0 and out[k - 1][2].lower() == "no":
            out[k - 1][2] = "na"
    return out


@lru_cache(None)
def blocos():
    out, atual = [], []
    for w in palavras_tl():
        atual.append(w)
        if len(atual) == 3 or re.search(r"[.,!?]$", w[2]):
            out.append(atual)
            atual = []
    if atual:
        out.append(atual)
    return out


def legenda(img, t):
    for bl in blocos():
        if bl[0][0] - 0.05 <= t < bl[-1][1] + 0.2:
            partes = [(w[2].strip(".,").upper(), AMARELO if w[0] <= t else BRANCO) for w in bl if w[2].strip(".,")]
            ims = [texto(x, "lilita", 70, cor, MARROM, 6, 5, MARROM) for x, cor in partes]
            tw = sum(i.width for i in ims) - 4 * (len(ims) - 1)
            x = (W - tw) / 2
            for i in ims:
                img.alpha_composite(i, (int(x), int(Y_LEG - i.height / 2)))
                x += i.width - 4
            return


# ---------------------------------------------------------------- peças no estilo da caixa
@lru_cache(None)
def placa(txt, s=56, fundo=NAVY, cor=BRANCO, borda=LILAS):
    tx = texto(txt, "lilita", s, cor)
    w, h = tx.width + 80, tx.height + 40
    im = Image.new("RGBA", (w + 16, h + 18), (0, 0, 0, 0))
    sh = Image.new("RGBA", im.size, (0, 0, 0, 0))
    ImageDraw.Draw(sh).rounded_rectangle((8, 14, w + 8, h + 14), radius=h // 2, fill=(0, 0, 0, 120))
    im.alpha_composite(sh.filter(ImageFilter.GaussianBlur(6)))
    ImageDraw.Draw(im).rounded_rectangle((0, 0, w, h), radius=h // 2, fill=fundo, outline=borda, width=8)
    for k in range(4):                                     # patinhas lilás nas pontas, como no fundo da caixa
        x = 34 if k < 2 else w - 34
        pata(im, x, h / 2 + (-1 if k % 2 else 1) * 0, 0.0)
    im.alpha_composite(tx, ((w - tx.width) // 2, (h - tx.height) // 2 - 2))
    return im


def pata(im, x, y, _):
    d = ImageDraw.Draw(im)
    c = (*LILAS, 150)
    d.ellipse((x - 9, y - 2, x + 9, y + 13), fill=c)
    for dx, dy in [(-11, -9), (-4, -15), (4, -15), (11, -9)]:
        d.ellipse((x + dx - 4, y + dy - 4, x + dx + 4, y + dy + 4), fill=c)


@lru_cache(None)
def nota(txt):
    """o asterisco: cartão branco com borda laranja."""
    tx = texto(txt, "lilita", 44, NAVY)
    ast = texto("*", "lilita", 110, LARANJA, NAVY, 6)
    w, h = tx.width + ast.width + 70, max(tx.height, 70) + 36
    im = Image.new("RGBA", (w + 14, h + 16), (0, 0, 0, 0))
    sh = Image.new("RGBA", im.size, (0, 0, 0, 0))
    ImageDraw.Draw(sh).rounded_rectangle((8, 12, w + 8, h + 12), radius=26, fill=(0, 0, 0, 110))
    im.alpha_composite(sh.filter(ImageFilter.GaussianBlur(6)))
    ImageDraw.Draw(im).rounded_rectangle((0, 0, w, h), radius=26, fill=(255, 250, 240), outline=LARANJA, width=7)
    im.alpha_composite(ast, (22, (h - ast.height) // 2 + 18))
    im.alpha_composite(tx, (40 + ast.width, (h - tx.height) // 2))
    return im


@lru_cache(None)
def sprite3d(nome, h):
    g = Image.open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets", "gato3d", nome + ".png")).convert("RGBA")
    return g.resize((round(g.width * h / g.height), h), Image.LANCZOS)


@lru_cache(None)
def mesinha():
    """Mesinha de madeira em 3D (tampo em perspectiva + frente + pernas); a borda da direita = 1 minuto."""
    S = 2
    w, h = 560 * S, 170 * S
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    esc, med, cla = (92, 52, 26), (160, 100, 54), (205, 146, 88)
    for x in (60, 470):                                   # pernas de trás (mais escuras) e da frente
        d.rounded_rectangle((S * (x + 22), S * 40, S * (x + 44), S * 150), radius=8, fill=esc)
        d.rounded_rectangle((S * x, S * 60, S * (x + 26), S * 168), radius=8, fill=med, outline=(63, 36, 18), width=S * 3)
    topo = [(S * 30, S * 14), (S * 556, S * 14), (S * 536, S * 44), (S * 6, S * 44)]
    d.polygon(topo, fill=cla, outline=(63, 36, 18), width=S * 3)
    for k in range(1, 5):                                 # veios da madeira
        y = S * (14 + 6 * k)
        d.line((S * 30 - k * 5 * S, y, S * 545 - k * 5 * S, y), fill=(190, 128, 72), width=S)
    d.rounded_rectangle((S * 6, S * 44, S * 536, S * 64), radius=6, fill=med, outline=(63, 36, 18), width=S * 3)
    return im.resize((w // S, h // S), Image.LANCZOS)


def cronometro(img, seg_rest, frac, fase):
    """Gatinho laranja 3D empurra um vasinho pela mesa; na borda da direita = 1 minuto.
    fase: 0..1 dentro de cada segundo (a patinha empurra)."""
    X0, Y0 = 24, 150
    mesa = mesinha()
    sombra = Image.new("RGBA", (mesa.width, 40), (0, 0, 0, 0))
    ImageDraw.Draw(sombra).ellipse((10, 4, mesa.width - 10, 36), fill=(0, 0, 0, 70))
    img.alpha_composite(sombra.filter(ImageFilter.GaussianBlur(8)), (X0, Y0 + 150))
    img.alpha_composite(mesa, (X0, Y0))
    chao = Y0 + 34                                        # onde os pés pisam no tampo
    k = int(fase * 10) % 10
    gt = sprite3d(f"gato_{k:02d}", 132)
    g0 = sprite3d("gato_00", 132)
    vs = sprite3d("vaso", 118)
    curso = mesa.width - 36 - g0.width * 0.86 - vs.width
    xv = X0 + 22 + g0.width * 0.86 + curso * min(1.0, frac)
    empurrao = 7 * max(0.0, np.sin(np.pi * min(1, fase * 2)))
    for spr, x in ((vs, xv + empurrao * 0.5), (gt, xv - g0.width * 0.86 - 4)):
        sh = Image.new("RGBA", (spr.width, 24), (0, 0, 0, 0))
        ImageDraw.Draw(sh).ellipse((spr.width * 0.12, 4, spr.width * 0.88, 20), fill=(60, 30, 10, 90))
        img.alpha_composite(sh.filter(ImageFilter.GaussianBlur(4)), (int(x), chao - 12))
        img.alpha_composite(spr, (int(x), chao - spr.height + 4))
    cor = VERMELHO if seg_rest <= 10 else NAVY
    tx = texto(f"0:{seg_rest:02d}" if seg_rest < 60 else "1:00", "lilita", 46, BRANCO)
    pil = Image.new("RGBA", (tx.width + 36, tx.height + 16), (0, 0, 0, 0))
    ImageDraw.Draw(pil).rounded_rectangle((0, 0, pil.width - 1, pil.height - 1), radius=pil.height // 2,
                                          fill=cor, outline=LILAS, width=4)
    pil.alpha_composite(tx, (18, 8))
    cola(img, pil, X0 + mesa.width / 2, Y0 + 125)


@lru_cache(None)
def carimbo(txt, sub):
    a = texto(txt, "lilita", 112, BRANCO, VERMELHO, 8)
    b = texto(sub, "lilita", 58, VERMELHO)
    w = max(a.width, b.width) + 70
    h = a.height + b.height + 60
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((0, 0, w - 1, h - 1), radius=26, outline=VERMELHO, width=12, fill=(255, 245, 235, 235))
    im.alpha_composite(a, ((w - a.width) // 2, 18))
    im.alpha_composite(b, ((w - b.width) // 2, 24 + a.height))
    return im


def item_em(t):
    _, itens, _ = linha()
    return next((x for x in itens if x["t0"] <= t < x["t1"] + 1e-6), itens[-1])


def item(nome):
    _, itens, _ = linha()
    return next(x for x in itens if x["nome"] == nome)


def palavra_em(nome, prefixo):
    it = item(nome)
    for w in palavras_tl():
        if it["t0"] - 0.05 <= w[0] < it["t1"] and re.sub(r"[^\wÀ-ú]", "", w[2].lower()).startswith(prefixo):
            return w[0]
    return it["t0"]


def relogio():
    return item("jogadores")["t0"], item("ganha")["t1"]


def overlay(t):
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    _, itens, tfim = linha()
    if t >= tfim:
        tela_final(img, t - tfim)
        return img
    img.alpha_composite(logo_card(150), (W - 186, 46))
    it = item_em(t)
    lt = t - it["t0"]
    r0, r1 = relogio()
    if r0 - 0.4 <= t < item("fim")["t0"] + 2.2:
        tt = min(max(t - r0, 0), r1 - r0)
        resto = int(np.ceil(60 - tt)) if tt > 0 else 60
        cronometro(img, resto, tt / 60, ((t - r0) % 1) if r0 <= t < r1 else 0.0)
    if it["placa"]:
        u = out_back(seg(lt, 0.05, 0.4))
        cola(img, placa(it["placa"], 50 if len(it["placa"]) > 26 else 58), W / 2, 1310, rot=-1.5, sc=u)
    nome = it["nome"]
    if nome == "boop":
        te = palavra_em("boop", "empurr")
        cola(img, nota("EMPURRA OS GATINHOS DO ADVERSÁRIO\nE OS SEUS TAMBÉM! CUIDADO!"), W / 2, 1140, rot=1,
             sc=out_back(seg(t, te - 0.05, te + 0.3)))
    if nome == "ganha":
        to = palavra_em("ganha", "ou")
        cola(img, nota("OU OS 8 GATÕES NA CAMA\nAO MESMO TEMPO"), W / 2, 1140, rot=1,
             sc=out_back(seg(t, to - 0.05, to + 0.3)))
    if nome == "fim":
        n = round(r1 - r0)
        cola(img, carimbo("EXPLICADO", f"EM {n} SEGUNDOS!"), W / 2, 1250, rot=-8,
             sc=1.0 + 0.6 * (1 - ease(seg(lt, 0.0, 0.18))), alpha=ease(seg(lt, 0.0, 0.1)) * (1 - seg(lt, 2.2, 2.5)))
    legenda(img, t)
    return img


def tela_final(img, lt):
    sombra = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    g = np.zeros((H, W, 4), np.uint8)
    g[..., :3] = NAVY
    yy = np.clip((np.arange(H) - 900) / 500, 0, 1)
    g[..., 3] = (np.clip(yy * 235, 0, 235) * ease(seg(lt, 0.0, 0.5)))[:, None].astype(np.uint8)
    sombra = Image.fromarray(g, "RGBA")
    img.alpha_composite(sombra)
    cola(img, logo_card(200), W / 2, 1020, sc=out_back(seg(lt, 0.0, 0.35)))
    a = ease(seg(lt, 0.4, 0.7))
    cola(img, texto("ALUGUE O BOOP.", "lilita", 96, BRANCO, NAVY, 8, 6, (10, 12, 40)), W / 2, 1180, alpha=a)
    cola(img, placa(FICHA, 46), W / 2, 1300, alpha=a)
    cola(img, texto("RETIRE EM MAUÁ OU RECEBA EM CASA\nLINK NA BIO · @SUAVEZ_BG", "lilita", 50, BRANCO, NAVY, 5, 4,
                    (10, 12, 40)), W / 2, 1440, alpha=ease(seg(lt, 0.6, 0.9)))
    cola(img, texto("QUEM VOCÊ DESAFIARIA NO BOOP.?\nMARCA AQUI!", "lilita", 58, AMARELO, NAVY, 6, 5, (10, 12, 40)),
         W / 2, 1620, alpha=ease(seg(lt, 0.8, 1.1)))


# ---------------------------------------------------------------- vídeo
def _pipe(ent, a, n, vf):
    p = subprocess.Popen([ffmpeg(), "-loglevel", "error", "-ss", f"{a:.3f}", "-i", ent, "-frames:v", str(n), "-vf", vf,
                          "-an", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
    k, ultimo = 0, None
    while k < n:
        buf = p.stdout.read(W * H * 3)
        if len(buf) < W * H * 3:
            break
        ultimo = np.frombuffer(buf, np.uint8).reshape(H, W, 3)
        yield ultimo
        k += 1
    while k < n and ultimo is not None:
        yield ultimo
        k += 1
    p.stdout.close()
    p.wait()


def ler(src, a, n):
    vf = f"fps={FPS},scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},{GRADE}"
    return _pipe(os.path.join(BR, src + (".mov" if src == FALA else ".mp4")), a, n, vf)


USO = {}


def cenas(lista, n):
    """n quadros das cenas, em ordem; cada lista continua de onde parou (não repete trecho)."""
    feitos = 0
    chave = id(lista)
    k, pos = USO.get(chave, (0, None))
    while feitos < n:
        src, a, b = lista[k % len(lista)]
        ini = pos if pos is not None else a
        m = min(round((b - ini) * FPS), n - feitos)
        if m <= 0:
            k, pos = k + 1, None
            continue
        yield from ler(src, ini, m)
        feitos += m
        pos = ini + m / FPS
        if pos >= b - 0.05:
            k, pos = k + 1, None
    USO[chave] = (k, pos)


def quadros():
    USO.clear()
    tl, itens, tfim = linha()
    ultimo = None
    for it in itens:
        q0, q1 = round(it["t0"] * FPS), round(it["t1"] * FPS)
        corte = q1 if it["rosto"] is None else q0 + round(it["rosto"] * FPS)
        pedacos = [p for p in tl if p["item"] == it["nome"]]
        gen = None
        q = q0
        for p in pedacos:
            for fr in ler(FALA, p["a"], p["n"]):
                if q >= corte and it["cenas"]:
                    if gen is None:
                        gen = cenas(it["cenas"], q1 - corte + 2)
                    fr = next(gen, ultimo)
                ultimo = fr
                yield fr
                q += 1
        while q < q1:                                   # quadros sem voz no fim do item (o "A" segurando)
            yield ultimo
            q += 1
    yield from ler("111251", 1.4, round(FINAL * FPS) + 2)


def audio(path):
    tl, _, tfim = linha()
    dur = tfim + FINAL
    total = np.zeros(int(dur * SR) + SR)
    xf = int(0.012 * SR)
    x = _x()
    m = mascara().astype(float)
    g = np.repeat(np.maximum(m, 0.05), int(0.02 * SR))
    ker = np.hanning(int(0.03 * SR))
    g = np.convolve(g, ker / ker.sum(), "same")
    for p in tl:
        i0 = round(p["a"] * SR)
        s = x[i0:i0 + round(p["n"] / FPS * SR)].copy()
        s *= g[i0:i0 + len(s)]
        s[:xf] *= np.linspace(0, 1, xf)
        s[-xf:] *= np.linspace(1, 0, xf)
        j = round(p["t0"] * SR)
        total[j:j + len(s)] += s
    with wave.open(path, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes((np.clip(total[:int(dur * SR)], -1, 1) * 32767).astype(np.int16).tobytes())
    r = subprocess.run([ffmpeg(), "-hide_banner", "-i", path, "-af", "loudnorm=I=-15.5:TP=-2:LRA=11:print_format=json",
                        "-f", "null", "-"], capture_output=True, text=True)
    mm = json.loads(r.stderr[r.stderr.rindex("{"):r.stderr.rindex("}") + 1])
    tmp = path.replace(".wav", "_n.wav")
    subprocess.run([ffmpeg(), "-y", "-loglevel", "error", "-i", path, "-af",
                    f"loudnorm=I=-15.5:TP=-2:LRA=11:linear=true:measured_I={mm['input_i']}:measured_TP={mm['input_tp']}:"
                    f"measured_LRA={mm['input_lra']}:measured_thresh={mm['input_thresh']}:offset={mm['target_offset']}",
                    "-ar", str(SR), tmp], check=True)
    os.replace(tmp, path)


def render(saida, wav):
    _, _, tfim = linha()
    dur = tfim + FINAL
    p = subprocess.Popen([ffmpeg(), "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                          "-framerate", str(FPS), "-i", "-", "-i", wav, "-c:v", "libx264", "-crf", "20", "-preset", "medium",
                          "-tune", "film", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags",
                          "+faststart", saida], stdin=subprocess.PIPE)
    for n, fr in enumerate(quadros()):
        t = n / FPS
        if t >= dur:
            break
        im = Image.fromarray(fr).convert("RGBA")
        im.alpha_composite(overlay(t))
        p.stdin.write(im.convert("RGB").tobytes())
    p.stdin.close()
    p.wait()
    print("ok", saida, f"{dur:.1f} s", os.path.getsize(saida) // 1024 ** 2, "MB", flush=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--frame", type=float, nargs="*")
    ap.add_argument("--texto", action="store_true")
    a = ap.parse_args()
    os.makedirs(OUT, exist_ok=True)
    tl, itens, tfim = linha()
    if a.texto:
        print(f"{tfim + FINAL:.1f} s")
        for it in itens:
            ws = [w[2] for w in palavras_tl() if it["t0"] <= w[0] < it["t1"]]
            print(f"{it['t0']:5.1f}-{it['t1']:5.1f} {it['nome']:9s} {' '.join(ws)}")
        return
    if a.frame:
        alvo = {round(x * FPS): x for x in a.frame}
        ims = {}
        for n, fr in enumerate(quadros()):
            if n in alvo:
                im = Image.fromarray(fr).convert("RGBA")
                im.alpha_composite(overlay(n / FPS))
                ims[n] = im.convert("RGB")
            if len(ims) == len(alvo):
                break
        folha([ims[k] for k in sorted(ims)], os.path.join(OUT, "frames.jpg"))
        return
    wav = os.path.join(OUT, "boop.wav")
    audio(wav)
    render(os.path.join(OUT, "boop.mp4"), wav)


if __name__ == "__main__":
    main()
