#!/usr/bin/env python3
"""ART SOCIETY, letra A da série "um jogo pra cada letra do alfabeto" (gravado pelo Erik em 19/dez/2026).

Brutos (fora do git) em brutos/dez19/: 153300 = ele na estante (9 min, várias tentativas de cada fala; ele lia o
roteiro no celular), 154806…160702 = cenas do jogo na mesa (o som delas não entra: tem a Lila falando).
Palavras (Whisper medium, janelas das falas escolhidas) em brutos/dez19/w153300.json.

Edição: a ÚLTIMA tentativa boa de cada fala; rosto dele quando olha pra câmera e, nas falas lidas, as cenas do jogo
intercaladas (pedido dele). Placas no estilo do jogo (azul-marinho com moldura dourada, como os quadros da caixa).
SEM música e SEM efeitos. Legenda palavra a palavra.

    python3 artsociety.py --texto
    python3 artsociety.py --frame 2 10 20      # out/frames.jpg
    python3 artsociety.py                      # out/artsociety.mp4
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

BR = os.path.join(ROOT, "brutos", "dez19")
OUT = os.path.join(ROOT, "out")
MARROM, AMARELO, BRANCO = (63, 36, 18), (255, 199, 31), (250, 250, 250)
NAVY, NAVY2, OURO, OURO2, VERMELHO = (24, 38, 84), (36, 56, 118), (226, 178, 72), (255, 222, 140), (196, 36, 40)
GRADE = "hqdn3d=1.5:1.5:3:3,unsharp=5:5:0.3:5:5:0.0,eq=contrast=1.02:saturation=1.03"
RNN = os.path.join(REPO, "comum", "rnnn", "sh.rnnn")
VOZ = (f"highpass=f=80,arnndn=m={RNN}:mix=0.85,afftdn=nr=8:nf=-48,equalizer=f=250:t=q:w=1.2:g=-2,"
       "equalizer=f=3200:t=q:w=1.4:g=1.5")
SR = 44100
PAUSA_MIN, RESPIRO = 0.22, 0.12
FINAL = 3.6
Y_LEG = 1490
FALA = "153300"
PAL = json.load(open(os.path.join(BR, "w153300.json")))      # [[palavra, ini, fim]]
CAIXA = os.path.join(REPO, "hobby-reels", "assets", "acervo", "art_society.png")
FICHA = "2 a 4 jogadores · 60 min · 10+"        # Rejoy, 19/dez

# cenas da mesa (arquivo, início, fim)
PAREDE = [("160254", 0.5, 14.0)]
LEILAO = [("155626", 10.0, 20.5)]
PEGA = [("155658", 30.0, 41.0)]
PENDURA = [("155658", 12.0, 27.0), ("155839", 0.0, 4.0)]
QUADROS = [("160454", 0.5, 12.0)]
MUSEU = [("160454", 12.0, 24.0)]
PRESTIGIO = [("155658", 0.0, 3.0), ("160454", 24.0, 34.0)]
DECOR = [("155810", 3.5, 7.5), ("160055", 0.0, 5.5)]

# (nome, [(1ª palavra, última palavra, fim fixo)], segundos de rosto (None = só rosto), cenas, placa)
ITENS = [
    ("abertura", [(9.96, 13.32)], None, [], "UM JOGO PRA CADA LETRA DO ALFABETO"),
    ("letra", [(47.2, 48.96)], None, [], None),
    ("colecao", [(73.46, 78.28)], 1.7, PAREDE, "TODO MUNDO É COLECIONADOR DE ARTE"),
    ("capa", [(92.70, 94.46)], None, [], None),
    ("leilao", [(148.68, 152.22)], 1.1, LEILAO, "A CADA RODADA, UM LEILÃO"),
    ("secreto", [(165.88, 170.54)], 0.0, QUADROS, "LANCE SECRETO"),
    ("revela", [(216.70, 220.58)], 1.6, PEGA, "QUEM DÁ MAIS ESCOLHE PRIMEIRO"),
    ("parede", [(399.98, 402.94)], 0.0, PENDURA + DECOR, "PENDURA NA SUA PAREDE"),
    ("gafe", [(447.64, 453.64)], None, [], None),
    ("museu", [(228.14, 230.04), (233.24, 234.76)], 1.4, MUSEU, "O QUE SOBRA VAI PRO MUSEU"),
    ("sacada", [(240.52, 242.28, 242.55)], None, [], None),
    ("valoriza", [(291.32, 295.96)], 0.0, PRESTIGIO, "MUSEU VALORIZA O ESTILO"),
    ("fim", [(492.06, 500.60)], 4.2, PAREDE, "FIM DE JOGO"),
    ("ganha", [(508.94, 510.30)], None, [], None),
    ("cta", [(529.40, 533.96)], None, [], None),
]
CORRIGE = {"oleosa": "valiosa", "alocação": "locação", "beu": "bio", "art": "Art",
           "society": "Society"}


# ---------------------------------------------------------------- voz
def voz():
    os.makedirs(OUT, exist_ok=True)
    cam = os.path.join(OUT, f"_voz_{FALA}.wav")
    if not os.path.exists(cam):
        subprocess.run([ffmpeg(), "-y", "-loglevel", "error", "-i", os.path.join(BR, FALA + ".mp4"), "-vn", "-ac", "1",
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


def limites(ini, ult, fim=None):
    ws = pal()
    i0 = min(range(len(ws)), key=lambda k: abs(ws[k][0] - ini))
    i1 = min(range(len(ws)), key=lambda k: abs(ws[k][0] - ult))
    a = ws[i0][0] - 0.8
    if i0 > 0 and ws[i0 - 1][1] < ws[i0][0]:
        a = max(a, ws[i0 - 1][1] + 0.02)
    b = ws[i1][1] + 0.7
    if i1 + 1 < len(ws) and ws[i1 + 1][0] > ws[i1][1]:
        b = min(b, ws[i1 + 1][0] - 0.06)
    if fim:
        b = fim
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
            if (j - k) * 0.02 > PAUSA_MIN and k > 0 and j < n:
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
                n = nq(t, b - a)
                tl.append(dict(item=nome, a=a, b=b, t0=t, n=n, t1=t + n / FPS))
                t += n / FPS
        if nome == "letra":                 # segura 0,5 s a mais pra moldura do "A"
            t += 0.5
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
                if limpo == "letra" and abs(w0 - 47.2) < 0.3:      # o Whisper engoliu o "A"
                    w = "Letra A."
                elif limpo in CORRIGE:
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


# ---------------------------------------------------------------- peças no estilo do jogo
def moldura(d, box, larg=14):
    """moldura dourada dupla, como os quadros da caixa."""
    x0, y0, x1, y1 = box
    d.rectangle(box, fill=OURO, outline=MARROM, width=4)
    d.rectangle((x0 + larg * 0.45, y0 + larg * 0.45, x1 - larg * 0.45, y1 - larg * 0.45), outline=OURO2, width=3)
    d.rectangle((x0 + larg, y0 + larg, x1 - larg, y1 - larg), fill=NAVY, outline=MARROM, width=4)


@lru_cache(None)
def placa(txt, s=54):
    tx = texto(txt, "serif", s, OURO2)
    w, h = tx.width + 90, tx.height + 46
    im = Image.new("RGBA", (w + 12, h + 12), (0, 0, 0, 0))
    sh = Image.new("RGBA", im.size, (0, 0, 0, 0))
    ImageDraw.Draw(sh).rectangle((10, 12, w + 10, h + 12), fill=(0, 0, 0, 120))
    im.alpha_composite(sh.filter(ImageFilter.GaussianBlur(6)))
    d = ImageDraw.Draw(im)
    moldura(d, (0, 0, w, h), 13)
    for cx, cy in [(0, 0), (w, 0), (0, h), (w, h)]:       # cantinhos de moldura
        d.ellipse((cx - 11, cy - 11, cx + 11, cy + 11), fill=OURO, outline=MARROM, width=3)
    im.alpha_composite(tx, ((w - tx.width) // 2, (h - tx.height) // 2 - 3))
    return im


@lru_cache(None)
def quadro_A():
    w, h = 430, 520
    im = Image.new("RGBA", (w + 30, h + 30), (0, 0, 0, 0))
    sh = Image.new("RGBA", im.size, (0, 0, 0, 0))
    ImageDraw.Draw(sh).rectangle((18, 22, w + 18, h + 22), fill=(0, 0, 0, 140))
    im.alpha_composite(sh.filter(ImageFilter.GaussianBlur(10)))
    d = ImageDraw.Draw(im)
    moldura(d, (0, 0, w, h), 36)
    for k in range(6):                                    # ornamento da moldura
        x = 60 + k * 62
        d.ellipse((x - 7, 11, x + 7, 25), fill=OURO2, outline=MARROM, width=2)
        d.ellipse((x - 7, h - 25, x + 7, h - 11), fill=OURO2, outline=MARROM, width=2)
    letra = texto("A", "serif", 330, OURO2, MARROM, 5, 8, (10, 16, 40))
    im.alpha_composite(letra, ((w - letra.width) // 2, (h - letra.height) // 2 - 30))
    leg = texto("LETRA", "serif", 50, OURO2)
    im.alpha_composite(leg, ((w - leg.width) // 2, h - 112))
    return im


@lru_cache(None)
def caixa(alt):
    im = Image.open(CAIXA).convert("RGBA")
    im = im.crop(im.getbbox())
    im = im.resize((round(im.width * alt / im.height), alt), Image.LANCZOS)
    sh = Image.new("RGBA", (im.width + 30, im.height + 30), (0, 0, 0, 0))
    m = im.split()[3].point(lambda v: int(v * 0.45))
    sh.paste(Image.new("RGBA", im.size, (0, 0, 0, 255)), (18, 22), m)
    sh = sh.filter(ImageFilter.GaussianBlur(8))
    sh.alpha_composite(im, (0, 0))
    return sh


@lru_cache(None)
def carimbo(txt, sub):
    a = texto(txt, "lilita", 120, BRANCO, VERMELHO, 8)
    b = texto(sub, "lilita", 56, VERMELHO)
    w = max(a.width, b.width) + 70
    h = a.height + b.height + 60
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((0, 0, w - 1, h - 1), radius=26, outline=VERMELHO, width=12, fill=(255, 245, 235, 235))
    im.alpha_composite(a, ((w - a.width) // 2, 18))
    im.alpha_composite(b, ((w - b.width) // 2, 24 + a.height))
    return im


@lru_cache(None)
def cartas_viradas():
    """3 cartas de lance de costas: ninguém vê o lance."""
    im = Image.new("RGBA", (560, 330), (0, 0, 0, 0))
    for k, (x, r) in enumerate([(150, 10), (280, 0), (410, -10)]):
        c = Image.new("RGBA", (170, 240), (0, 0, 0, 0))
        d = ImageDraw.Draw(c)
        d.rounded_rectangle((0, 0, 169, 239), radius=16, fill=NAVY2, outline=OURO, width=8)
        d.rounded_rectangle((18, 18, 151, 221), radius=10, outline=OURO2, width=3)
        q = texto("?", "serif", 120, OURO2)
        c.alpha_composite(q, ((170 - q.width) // 2, (240 - q.height) // 2 - 6))
        cola(im, c, x, 165, rot=r)
    return im


def item_em(t):
    _, itens, _ = linha()
    return next((x for x in itens if x["t0"] <= t < x["t1"] + 1e-6), itens[-1])


def palavra_em(nome, prefixo):
    _, itens, _ = linha()
    it = next(x for x in itens if x["nome"] == nome)
    for w in palavras_tl():
        if it["t0"] - 0.05 <= w[0] < it["t1"] and re.sub(r"[^\wÀ-ú]", "", w[2].lower()).startswith(prefixo):
            return w[0]
    return it["t0"]


def overlay(t):
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    _, itens, tfim = linha()
    if t >= tfim:
        tela_final(img, t - tfim)
        return img
    img.alpha_composite(logo_card(150), (W - 186, 46))
    it = item_em(t)
    lt = t - it["t0"]
    if it["placa"]:
        u = out_back(seg(lt, 0.05, 0.4))
        cola(img, placa(it["placa"], 50 if len(it["placa"]) > 24 else 58), W / 2, 1300, rot=-1.5, sc=u)
    nome = it["nome"]
    if nome == "letra":
        u = out_back(seg(lt, 0.0, 0.35))
        cola(img, quadro_A(), W / 2 - 190, 1090, rot=-4, sc=0.8 * u)
        u2 = out_back(seg(t, palavra_em("letra", "art") - 0.05, palavra_em("letra", "art") + 0.3))
        cola(img, caixa(380), W / 2 + 200, 1130, rot=6, sc=u2)
    if nome == "secreto":
        cola(img, cartas_viradas(), W / 2, 900, sc=out_back(seg(lt, 0.3, 0.7)))
    if nome == "gafe":
        tg = palavra_em("gafe", "gafe")
        cola(img, carimbo("GAFE!", "NÃO VALE PONTO"), W / 2, 1190, rot=-8,
             sc=1.0 + 0.6 * (1 - ease(seg(t, tg - 0.05, tg + 0.15))), alpha=ease(seg(t, tg - 0.05, tg + 0.08)))
    if nome == "valoriza":
        u = out_back(seg(lt, 0.2, 0.6))
        seta = Image.new("RGBA", (180, 220), (0, 0, 0, 0))
        ImageDraw.Draw(seta).polygon([(90, 0), (180, 100), (125, 100), (125, 220), (55, 220), (55, 100), (0, 100)],
                                     fill=OURO, outline=MARROM, width=6)
        sobe = 30 * np.sin(lt * 4)
        cola(img, seta, W / 2, 880 - sobe, sc=u)
    if nome == "cta":
        u = out_back(seg(lt, 0.1, 0.45))
        cola(img, placa("LINK NA BIO · @SUAVEZ_BG", 50), W / 2, 1300, rot=-1.5, sc=u)
    legenda(img, t)
    return img


def tela_final(img, lt):
    cola(img, logo_card(260), W / 2, 300, sc=out_back(seg(lt, 0.0, 0.35)))
    cola(img, quadro_A(), 300, 760, rot=-6, sc=0.62 * out_back(seg(lt, 0.1, 0.4)))
    cola(img, caixa(470), 660, 780, rot=4, sc=out_back(seg(lt, 0.15, 0.5)))
    a = ease(seg(lt, 0.45, 0.75))
    cola(img, texto("ALUGUE O ART SOCIETY", "lilita", 82, AMARELO, MARROM, 7, 6, MARROM), W / 2, 1110, alpha=a)
    cola(img, placa(FICHA, 46), W / 2, 1220, alpha=a)
    cola(img, texto("RETIRE EM MAUÁ OU RECEBA EM CASA\nLINK NA BIO · @SUAVEZ_BG", "lilita", 50, BRANCO, MARROM, 5, 4,
                    MARROM), W / 2, 1360, alpha=ease(seg(lt, 0.6, 0.9)))
    cola(img, texto("QUAL JOGO VEM NA LETRA B?\nCOMENTA SEU PALPITE!", "lilita", 60, OURO2, MARROM, 6, 5, MARROM),
         W / 2, 1530, alpha=ease(seg(lt, 0.8, 1.1)))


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
    return _pipe(os.path.join(BR, src + ".mp4"), a, n, vf)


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
    fundo = np.zeros((H, W, 3), np.uint8)
    fundo[:] = NAVY
    yy = np.linspace(0, 1, H)[:, None, None]
    fundo = (fundo * (1.15 - 0.35 * yy)).clip(0, 255).astype(np.uint8)
    for _ in range(round(FINAL * FPS) + 2):
        yield fundo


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
    wav = os.path.join(OUT, "artsociety.wav")
    audio(wav)
    render(os.path.join(OUT, "artsociety.mp4"), wav)


if __name__ == "__main__":
    main()
