#!/usr/bin/env python3
"""5 jogos cooperativos pro Natal (17/dez/2026). Gravado pelo Erik na frente da estante (microfone rosa na mão).
Brutos (fora do git): brutos/dez17/ (as falas: 090901 abertura, 091025 Unlock, 091137 MicroMacro/Take Time/Blablabel,
091643 Sky Team + fechamento; cenas novas 092125 MicroMacro e 092506/092520/092549 Blablabel) e brutos/coop/ (cenas
antigas: 20261017_140020 Unlock, VID_20261018_* Take Time, VID_20261101_* Sky Team).

Edição: ele falando na estante; em cada jogo o rosto fica até ~0,9 s depois de dizer o nome e depois entram as cenas do
jogo na mesa (sem o som delas) com a voz dele por cima. Caixa oficial (foto do site) no canto, nome numerado e ficha do
site (Rejoy, conferida em 17/dez). Legenda palavra a palavra. SEM música (pedido dele para vídeo gravado).

    python3 coop_natal.py --frame 3 12 20     # out/frames_coop.jpg
    python3 coop_natal.py --texto             # texto e duração
    python3 coop_natal.py                     # out/coop_natal.mp4
"""
import argparse
import json
import math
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
from base import texto  # noqa: E402
from motor import emoji  # noqa: E402
sys.path.insert(0, ROOT)
import efeitos_coop as FX  # noqa: E402

BR = os.path.join(ROOT, "brutos", "dez17")
CO = os.path.join(ROOT, "brutos", "coop")
OUT = os.path.join(ROOT, "out")
MARROM, PETROLEO, LARANJA, AMARELO, BRANCO = (63, 36, 18), (28, 124, 150), (244, 136, 37), (255, 199, 31), (250, 250, 250)
VERMELHO, VERDE = (200, 40, 40), (24, 110, 66)
GRADE = "hqdn3d=1.5:1.5:3:3,unsharp=5:5:0.3:5:5:0.0,eq=contrast=1.02:saturation=1.03"
VOZ = "highpass=f=80,afftdn=nr=8:nf=-48,equalizer=f=250:t=q:w=1.2:g=-2,equalizer=f=3200:t=q:w=1.4:g=1.5"
SR = 44100
TR = json.load(open(os.path.join(BR, "transc.json")))      # {bruto: [(palavra, ini, fim)]} (Whisper medium)

ACERVO = os.path.join(REPO, "hobby-reels", "assets", "acervo")
# (nome, [(bruto, 1ª palavra, última palavra)], palavra do nome do jogo, jogo)
ITENS = [
    ("abertura", [("090901", 5.16, 12.22)], None, None),     # Natal é época de união... a jogada direito.
    ("unlock", [("091025", 49.00, 54.18)], "unlock", 0),     # E pra começar, eu separei o Unlock... os enigmas.
    ("micro", [("091137", 10.50, 17.16), ("091137", 25.18, 29.30, 30.05)], "micro", 1),   # o segundo da lista... fofoca / a gente precisa passear...
    ("take", [("091137", 140.48, 149.16)], "take", 2),       # e para trazer uma vibe meio mágica... a infinidade do tempo
    ("blabla", [("091137", 265.78, 282.74)], "blablabel", 3),  # Natal é sinônimo de casa cheia... do jeito certo.
    ("sky", [("091643", 29.58, 33.22), ("091643", 35.88, 39.38)], "skytin", 4),   # E Natal é época de viajar... / Aqui vamos ser pilotos...
    ("cta", [("091643", 99.20, 103.24)], None, None),        # Todos esses jogos estão disponíveis... Corre lá!
]
# jogo: título, caixa (foto do site recortada), ficha do site, cenas da mesa [(arquivo, início, fim)] — tocadas em ordem
JOGOS = [
    ("UNLOCK!", os.path.join(ACERVO, "unlock_timeless_adventures.png"), "1 a 6 jogadores · 90 min",
     [(os.path.join(CO, "20261017_140020.mp4"), 0.3, 6.0)]),
    ("MICROMACRO", os.path.join(ACERVO, "micromacro_crime_city_full_house.png"), "1 a 4 jogadores · 45 min",
     [(os.path.join(BR, "092125.mp4"), 2.0, 7.0), (os.path.join(BR, "092125.mp4"), 22.0, 30.0)]),
    ("TAKE TIME", os.path.join(ACERVO, "take_time.png"), "2 a 4 jogadores · 30 min",
     [(os.path.join(CO, "VID_20261018_153455_104.mp4"), 3.0, 7.0), (os.path.join(CO, "VID_20261018_153721_103.mp4"), 0.5, 8.0)]),
    ("BLABLABEL", os.path.join(ACERVO, "blablabel.png"), "2 a 5 jogadores · 45 min",
     [(os.path.join(BR, "092520.mp4"), 1.0, 8.0), (os.path.join(BR, "092549.mp4"), 0.5, 8.0),
      (os.path.join(BR, "092506.mp4"), 0.5, 7.5)]),
    ("SKY TEAM", os.path.join(ROOT, "assets", "sky", "sky_team.png"), "2 jogadores · 20 min",
     [(os.path.join(CO, "VID_20261101_085035_011.mp4"), 0.3, 4.8), (os.path.join(CO, "VID_20261101_085111_316.mp4"), 3.0, 9.0)]),
]
DEPOIS_NOME = 0.9
CORTE_APOS = {"micro": ("fofoca", 0.5)}    # o rosto fica até a piada (o zoom da fofoca) e só depois vão as cenas        # rosto até esse tempo depois do nome; depois, as cenas do jogo
PAUSA_MIN, RESPIRO = 0.30, 0.14
FINAL = 3.2
Y_LEG = 1480             # legenda no peito (o rosto fica em y≈500–900)
CORRIGE = {"skytin": "Sky Team", "micro": "MicroMacro", "macros": None, "take": "Take Time", "time": None,
           "unlock": "Unlock", "bill": "bio", "sua": "Sua", "vez": "Vez", "natal": "Natal", "mozão": "Mozão"}


# ---------------------------------------------------------------- áudio e cortes
@lru_cache(None)
def voz(src):
    os.makedirs(OUT, exist_ok=True)
    cam = os.path.join(OUT, f"_coop_{src}.wav")
    if not os.path.exists(cam):
        subprocess.run([ffmpeg(), "-y", "-loglevel", "error", "-i", os.path.join(BR, src + ".mp4"), "-vn", "-ac", "1",
                        "-ar", str(SR), "-af", VOZ, cam], check=True)
    with wave.open(cam) as w:
        return np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float64) / 32768


@lru_cache(None)
def energia(src):
    x = voz(src)
    j = int(0.02 * SR)
    n = len(x) // j
    e = 10 * np.log10(np.mean(x[:n * j].reshape(n, j) ** 2, 1) + 1e-10)
    return e, max(np.percentile(e, 10) + 13, -40.0)


def pal(src):
    return [(s, e, w.strip()) for w, s, e in TR[src]]


def limites(src, ini, ult, fim=None):
    """do fim da palavra anterior ao começo da próxima, apertado pela energia (o fim segue o agudo do último som)."""
    ws = pal(src)
    i0 = min(range(len(ws)), key=lambda k: abs(ws[k][0] - ini))
    i1 = min(range(len(ws)), key=lambda k: abs(ws[k][0] - ult))
    a = max(ws[i0 - 1][1] + 0.02 if i0 > 0 else 0, ws[i0][0] - 0.45)
    b = min(ws[i1 + 1][0] - 0.06 if i1 + 1 < len(ws) else ws[i1][1] + 0.6, ws[i1][1] + 0.7)
    e, lim = energia(src)
    ja, jb = int(a / 0.02), int(b / 0.02)
    v = np.where(e[ja:jb] > lim)[0]
    if len(v):
        a = max(a, (ja + v[0]) * 0.02 - 0.06)
        b = min(b, (ja + v[-1] + 1) * 0.02 + 0.12)
    if fim:                 # o Whisper espremeu as últimas palavras: fim medido na energia
        b = fim
    return a, b


def sem_pausas(src, a, b):
    e, lim = energia(src)
    ja, jb = int(a / 0.02), int(np.ceil(b / 0.02))
    on = e[ja:jb] > lim
    out, k0, k, n = [], 0, 0, len(on)
    while k < n:
        if not on[k]:
            j = k
            while j < n and not on[j]:
                j += 1
            if (j - k) * 0.02 > PAUSA_MIN and k > 0 and j < n:
                meio = RESPIRO / 2
                out.append((a + k0 * 0.02, a + k * 0.02 + meio))
                k0 = j - int(meio / 0.02)
            k = j
        else:
            k += 1
    out.append((a + k0 * 0.02, b))
    return [(x, y) for x, y in out if y - x > 0.05]


def nq(t0, d):
    return round((t0 + d) * FPS) - round(t0 * FPS)


@lru_cache(None)
def linha():
    """pedaços de voz: dict(item, k, src, a, b, t0, t1, n) e os itens com (t0, t1, t_corte)."""
    tl, itens, t = [], [], 0.0
    for k, (nome, trechos, palavra, jogo) in enumerate(ITENS):
        ti = t
        for tr in trechos:
            src = tr[0]
            a0, b0 = limites(*tr)
            for a, b in sem_pausas(src, a0, b0):
                n = nq(t, b - a)
                tl.append(dict(item=nome, k=k, src=src, a=a, b=b, t0=t, n=n, t1=t + n / FPS))
                t += n / FPS
        corte = None
        if palavra:
            for p in tl:
                if p["item"] != nome:
                    continue
                w = next((w for w in pal(p["src"]) if p["a"] - 0.05 <= w[0] < p["b"] and
                          w[2].lower().strip(".,!?").startswith(palavra)), None)
                if w:
                    corte = p["t0"] + (min(w[1], p["b"]) - p["a"]) + DEPOIS_NOME
                    t_nome = p["t0"] + max(0.0, w[0] - p["a"])
                    break
        if nome in CORTE_APOS:
            alvo, folga = CORTE_APOS[nome]
            for p in tl:
                if p["item"] != nome:
                    continue
                w = next((w for w in pal(p["src"]) if p["a"] - 0.05 <= w[0] < p["b"] and
                          w[2].lower().strip(".,!?").startswith(alvo)), None)
                if w:
                    corte = p["t0"] + (min(w[1], p["b"]) - p["a"]) + folga
                    break
        itens.append(dict(nome=nome, t0=ti, t1=t, corte=corte, t_nome=t_nome if palavra else None, jogo=jogo))
    return tl, itens, t


# ---------------------------------------------------------------- legenda
@lru_cache(None)
def palavras_tl():
    tl, _, _ = linha()
    out = []
    for p in tl:
        for w0, w1, w in pal(p["src"]):
            if p["a"] - 0.08 <= w0 < p["b"] - 0.05:
                limpo = re.sub(r"[^\wÀ-ú]", "", w.lower())
                if limpo in CORRIGE:
                    if CORRIGE[limpo] is None:
                        continue
                    w = CORRIGE[limpo] + re.sub(r"^[\wÀ-ú]+", "", w)
                out.append([p["t0"] + max(0.0, w0 - p["a"]), p["t0"] + min(w1, p["b"]) - p["a"], w])
    for k, w in enumerate(out):     # "no Sua Vez" → "na Sua Vez"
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


# ---------------------------------------------------------------- peças
@lru_cache(None)
def pilula(txt, s, cor, fg=BRANCO):
    tx = texto(txt, "lilita", s, fg)
    im = Image.new("RGBA", (tx.width + 44, tx.height + 10), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((7, 7, im.width - 1, im.height - 1), radius=im.height // 2, fill=MARROM)
    d.rounded_rectangle((0, 0, im.width - 8, im.height - 8), radius=im.height // 2, fill=cor, outline=MARROM, width=6)
    im.alpha_composite(tx, (18, 0))
    return im


@lru_cache(None)
def caixa(j, alt):
    im = Image.open(JOGOS[j][1]).convert("RGBA")
    im = im.crop(im.getbbox())
    im = im.resize((round(im.width * alt / im.height), alt), Image.LANCZOS)
    sh = Image.new("RGBA", (im.width + 30, im.height + 30), (0, 0, 0, 0))
    m = im.split()[3].point(lambda v: int(v * 0.45))
    sh.paste(Image.new("RGBA", im.size, (0, 0, 0, 255)), (18, 22), m)
    sh = sh.filter(ImageFilter.GaussianBlur(8))
    sh.alpha_composite(im, (0, 0))
    return sh


def overlay(t):
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    tl, itens, tfim = linha()
    if t >= tfim:
        tela_final(img, t - tfim)
        return img
    img.alpha_composite(logo_card(150), (W - 186, 46))
    it = next(x for x in itens if x["t0"] <= t < x["t1"] + 1e-6)
    if it["nome"] == "abertura":
        u = out_back(seg(t, 0.15, 0.55))
        cola(img, pilula("5 JOGOS COOPERATIVOS PRO NATAL", 52, VERMELHO), W / 2, 330, rot=-2, sc=u)
    if it["jogo"] is not None:
        j = it["jogo"]
        nome, _, ficha, _ = JOGOS[j]
        if t >= it["t_nome"] - 0.1:
            u = out_back(seg(t, it["t_nome"] - 0.1, it["t_nome"] + 0.2))
            cola(img, caixa(j, 330), 860, 1180, rot=5, sc=u)
            cola(img, pilula(f"{j + 1} · {nome}", 66, VERMELHO), W / 2, 300, rot=-2, sc=u)
            u2 = ease(seg(t, it["t_nome"] + 0.25, it["t_nome"] + 0.55))
            cola(img, pilula(ficha, 40, VERDE), W / 2, 400, rot=1, alpha=u2)
    piadas_overlay(img, t)
    if it["nome"] == "cta":
        u = out_back(seg(t, it["t0"] + 0.1, it["t0"] + 0.45))
        cola(img, pilula("LINK NA BIO · @SUAVEZ_BG", 50, VERMELHO), W / 2, 330, rot=-2, sc=u)
    legenda(img, t)
    return img


BLAS = ["BLÁ BLÁ!", "BLÉ?", "BLU BLU!", "BLÁ!", "BLI BLÓ?", "BLÁ BLÁ BLÁ!"]
POS_BLA = [(230, 560), (850, 640), (190, 900), (880, 960), (300, 1230), (800, 1270)]
BRILHOS = [(200, 480), (870, 520), (150, 820), (930, 860), (260, 1150), (840, 1180), (540, 330)]


@lru_cache(None)
def balao(txt):
    tx = texto(txt, "lilita", 58, MARROM)
    im = Image.new("RGBA", (tx.width + 60, tx.height + 70), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((0, 0, im.width - 1, im.height - 32), radius=36, fill=BRANCO, outline=MARROM, width=6)
    d.polygon([(40, im.height - 36), (90, im.height - 36), (30, im.height - 2)], fill=BRANCO, outline=MARROM)
    d.line([(40, im.height - 36), (30, im.height - 2), (90, im.height - 36)], fill=MARROM, width=6)
    d.line([(44, im.height - 35), (86, im.height - 35)], fill=BRANCO, width=8)
    im.alpha_composite(tx, (30, 10))
    return im


def piadas_overlay(img, t):
    pj = piadas()
    if dentro(t, pj["raiva"]):
        u = out_back(seg(t, pj["raiva"][0], pj["raiva"][0] + 0.2))
        pulsa = 1 + 0.12 * math.sin(t * 22)
        cola(img, emoji("💢", 150), 250, 560, rot=-10, sc=u * pulsa)
        cola(img, emoji("💢", 120), 840, 600, rot=12, sc=u * pulsa)
        cola(img, emoji("😡", 170), 860, 1180, rot=8, sc=u)
    if dentro(t, pj["fofoca"]):
        u = out_back(seg(t, pj["fofoca"][0] + 0.15, pj["fofoca"][0] + 0.4))
        cola(img, emoji("👀", 170), 220, 560, rot=-8, sc=u)
        cola(img, pilula("FOFOCA!", 70, LARANJA), 280, 1260, rot=-6, sc=u)
    if dentro(t, pj["magica"]):
        for k, (x, y) in enumerate(BRILHOS):
            ph = (t - pj["magica"][0]) * 3.2 + k * 0.9
            sc = max(0.0, math.sin(ph)) * ease(seg(t, pj["magica"][0], pj["magica"][0] + 0.2 + 0.08 * k))
            if sc > 0.05:
                cola(img, emoji("✨", 120), x, y, rot=k * 17, sc=sc)
    if dentro(t, pj["barulho"]):
        dt = t - pj["barulho"][0]
        for k in range(len(BLAS)):
            t0 = k * 0.35
            if dt >= t0:
                x, y = POS_BLA[k]
                cola(img, balao(BLAS[k]), x, y, rot=[-6, 5, -4, 7, -5, 4][k], sc=out_back(seg(dt, t0, t0 + 0.25)))
    ta = pj["aviao"]
    if ta is not None and ta - 0.1 <= t < ta + 1.6:
        u = seg(t, ta - 0.1, ta + 1.6)
        cola(img, emoji("✈️", 200), -150 + u * (W + 300), 520 - 160 * u, rot=12)
    tm = pj["mozao"]
    if tm is not None and tm - 0.05 <= t < tm + 2.0:
        for k in range(7):
            u = seg(t, tm + 0.12 * k, tm + 1.4 + 0.12 * k)
            if 0 < u < 1:
                cola(img, emoji(["💕", "❤️", "💘"][k % 3], 110), 160 + k * 125, 1380 - u * 700,
                     rot=math.sin(u * 6 + k) * 15, alpha=1 - u ** 3)
    a, b = pj["relogio"]
    if a is not None and a <= t < b:
        resto = max(0, 3600 - (t - a) * 400)
        cola(img, pilula(f"⏱ {int(resto // 60):02d}:{int(resto % 60):02d}", 66, VERMELHO), W / 2, 520, rot=-2,
             sc=out_back(seg(t, a, a + 0.25)))
    tc = pj["corre"]
    if tc is not None and tc - 0.1 <= t < tc + 1.4:
        u = seg(t, tc - 0.1, tc + 1.3)
        cola(img, emoji("💨", 110), W + 60 - u * (W + 260) + 120, 1290)
        cola(img, emoji("🏃", 150), W + 60 - u * (W + 260), 1270)


def tela_final(img, lt):
    cola(img, logo_card(300), W / 2, 330, sc=out_back(seg(lt, 0.0, 0.35)))
    for k in range(5):
        x, y = [(210, 730), (540, 730), (870, 730), (375, 1050), (705, 1050)][k]
        u = out_back(seg(lt, 0.15 + 0.1 * k, 0.45 + 0.1 * k))
        cola(img, caixa(k, 290), x, y, rot=[-5, 4, 3, -4, 0][k], sc=u)
    a = ease(seg(lt, 0.7, 1.0))
    cola(img, texto("SUA FAMÍLIA SE AJUDA\nOU SE SABOTA?", "lilita", 76, AMARELO, MARROM, 7, 6, MARROM, entre=1.05),
         W / 2, 1380, alpha=a)
    cola(img, pilula("COMENTA AQUI!", 50, VERMELHO), W / 2, 1530, rot=-2, alpha=ease(seg(lt, 0.9, 1.2)))


# ---------------------------------------------------------------- piadas (pedido dele: "quero que seja engraçado")
def quando(item, *prefixos, ultimo=False):
    """tempo do vídeo (início, fim) da 1ª palavra do item que começa com um dos prefixos."""
    _, itens, _ = linha()
    it = next(x for x in itens if x["nome"] == item)
    ws = [w for w in palavras_tl() if it["t0"] <= w[0] < it["t1"] and
          re.sub(r"[^\wÀ-ú]", "", w[2].lower()).startswith(prefixos)]
    if not ws:
        return None
    w = ws[-1] if ultimo else ws[0]
    return w[0], w[1]


@lru_cache(None)
def piadas():
    """janelas de cada efeito no tempo do vídeo."""
    _, itens, tfim = linha()
    fim = {it["nome"]: (it["corte"] or it["t1"]) for it in itens}
    d = {}
    d["raiva"] = (quando("abertura", "puto")[0] - 0.05, quando("abertura", "direito")[1] + 0.25)
    # touca só no 1º pedaço, do "Natal" até a raiva do tio Jair (pedido dele: não repetir nos outros jogos)
    d["touca"] = [(quando("abertura", "natal")[0] - 0.05, d["raiva"][0])]
    d["fofoca"] = (quando("micro", "fofoca")[0] - 0.1, fim["micro"])
    d["magica"] = (quando("take", "mágica")[0] - 0.05, fim["take"])
    d["barulho"] = (quando("blabla", "barulho")[0] - 0.05, fim["blabla"])
    d["aviao"] = quando("sky", "viajar")[0]
    d["mozao"] = quando("sky", "mozão")[0]
    d["corre"] = quando("cta", "corre")[0]
    it = next(x for x in itens if x["nome"] == "unlock")
    d["relogio"] = (it["corte"], it["t1"])
    return d


def dentro(t, jan):
    return jan is not None and jan[0] <= t < jan[1]


@lru_cache(None)
def trilha_rosto():
    """posição do rosto (cx, topo, largura) por quadro do vídeo, só nos trechos em que ele aparece."""
    cam = os.path.join(OUT, "_coop_rostos.json")
    if os.path.exists(cam):
        return {int(k): v for k, v in json.load(open(cam)).items()}
    tl, _, _ = linha()
    por_q = {}
    for p in tl:
        rs = FX.rostos(os.path.join(BR, p["src"] + ".mp4"), p["a"], p["b"], ffmpeg(), 0.1)
        if not rs:
            continue
        ts = np.array([r[0] for r in rs])
        for i in range(p["n"]):
            ts_ = p["a"] + i / FPS
            por_q[round(p["t0"] * FPS) + i] = [float(np.interp(ts_, ts, [r[k] for r in rs])) for k in (1, 2, 3)]
    # suaviza (o detector treme um pouco)
    ks = sorted(por_q)
    arr = np.array([por_q[k] for k in ks])
    for c in range(3):
        arr[:, c] = np.convolve(np.pad(arr[:, c], 3, mode="edge"), np.ones(7) / 7, "valid")
    por_q = {k: arr[i].tolist() for i, k in enumerate(ks)}
    json.dump(por_q, open(cam, "w"))
    return por_q


def poe_touca(fr, q, t, jan, zx):
    """touca no topo da cabeça (por cima do boné). zx = (x0, y0, z) do enquadramento."""
    r = trilha_rosto().get(q)
    if r is None:
        return fr
    cx, topo, larg = r
    x0, y0, z = zx
    cx, topo, larg = (cx - x0) * z, (topo - y0) * z, larg * z
    u = out_back(seg(t, jan[0], jan[0] + 0.3))
    tc = FX.touca(larg * 1.32 * max(u, 0.05))
    im = Image.fromarray(fr).convert("RGBA")
    # a faixa branca encaixa na aba do boné (o boné some embaixo da touca)
    im.alpha_composite(tc, (int(cx - tc.width * 0.47), int(topo + larg * 0.35 * max(u, 0.05) - tc.height)))
    return np.asarray(im.convert("RGB"))


def treme(fr, t, forca):
    rng = np.random.default_rng(int(t * FPS))
    dx, dy = rng.integers(-forca, forca + 1, 2)
    return np.roll(np.roll(fr, int(dx), 1), int(dy), 0)


def vermelho(fr, u):
    f = fr.astype(np.float32)
    lum = f.mean(2, keepdims=True)
    red = np.concatenate([lum * 1.25 + 40, lum * 0.35, lum * 0.3], 2)
    return np.clip(f * (1 - u) + red * u, 0, 255).astype(np.uint8)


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


def ler(ent, a, n):
    vf = (f"fps={FPS},scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},{GRADE}")
    return _pipe(ent, a, n, vf)


def cenas(j, n):
    """n quadros das cenas da mesa do jogo j, uma depois da outra (a última segura se faltar)."""
    feitos = 0
    lista = JOGOS[j][3]
    for k, (ent, a, b) in enumerate(lista):
        m = round((b - a) * FPS) if k < len(lista) - 1 else n - feitos
        m = min(m, n - feitos)
        if m <= 0:
            break
        yield from ler(ent, a, m)
        feitos += m


def zoom(fr, z, centro=(540, 820)):
    """(quadro, (x0, y0, z))"""
    if z == 1.0:
        return fr, (0.0, 0.0, 1.0)
    cw, ch = W / z, H / z
    x0 = min(max(centro[0] - cw / 2, 0), W - cw)
    y0 = min(max(centro[1] - ch / 2, 0), H - ch)
    return np.asarray(Image.fromarray(fr).resize((W, H), Image.BICUBIC, box=(x0, y0, x0 + cw, y0 + ch))), (x0, y0, z)


def quadros():
    tl, itens, tfim = linha()
    ultimo = None
    for it in itens:
        k = ITENS.index(next(x for x in ITENS if x[0] == it["nome"]))
        z = 1.0 if k % 2 == 0 else 1.07
        n_corte = round(it["corte"] * FPS) if it["corte"] else None
        gen = None
        for p in [x for x in tl if x["item"] == it["nome"]]:
            for i, fr in enumerate(ler(os.path.join(BR, p["src"] + ".mp4"), p["a"], p["n"])):
                q = round(p["t0"] * FPS) + i
                if n_corte is not None and q >= n_corte:
                    if gen is None:
                        gen = cenas(it["jogo"], round(it["t1"] * FPS) - n_corte + 2)
                    fr = next(gen, ultimo)
                else:
                    t = q / FPS
                    pj = piadas()
                    zz, cen = z, (540, 820)
                    if dentro(t, pj["fofoca"]):          # zoom dramático no rosto
                        zz = z + 0.38 * ease(seg(t, pj["fofoca"][0], pj["fofoca"][0] + 0.25))
                        r = trilha_rosto().get(q)
                        if r:
                            cen = (r[0], r[1] + r[2] * 0.55)
                    fr, zx = zoom(fr, zz, cen)
                    for jan in pj["touca"]:
                        if dentro(t, jan):
                            fr = poe_touca(fr, q, t, jan, zx)
                    if dentro(t, pj["raiva"]):
                        u = ease(seg(t, pj["raiva"][0], pj["raiva"][0] + 0.15))
                        fr = treme(vermelho(fr, 0.75 * u), t, 16)
                    if dentro(t, pj["barulho"]):
                        fr = treme(fr, t, 7)
                ultimo = fr
                yield fr
    base = Image.fromarray(ultimo).filter(ImageFilter.GaussianBlur(24))
    fundo = np.asarray(Image.blend(base, Image.new("RGB", (W, H), VERMELHO), 0.82))
    for _ in range(round(FINAL * FPS) + 2):
        yield fundo


def audio(path):
    tl, _, tfim = linha()
    dur = tfim + FINAL
    total = np.zeros(int(dur * SR) + SR)
    xf = int(0.012 * SR)
    for p in tl:
        x = voz(p["src"])
        i0 = round(p["a"] * SR)
        s = x[i0:i0 + round(p["n"] / FPS * SR)].copy()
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
    m = json.loads(r.stderr[r.stderr.rindex("{"):r.stderr.rindex("}") + 1])
    tmp = path.replace(".wav", "_n.wav")
    subprocess.run([ffmpeg(), "-y", "-loglevel", "error", "-i", path, "-af",
                    f"loudnorm=I=-15.5:TP=-2:LRA=11:linear=true:measured_I={m['input_i']}:measured_TP={m['input_tp']}:"
                    f"measured_LRA={m['input_lra']}:measured_thresh={m['input_thresh']}:offset={m['target_offset']}",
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
            print(f"{it['t0']:5.1f}-{it['t1']:5.1f} corte={it['corte'] and round(it['corte'], 2)}  {' '.join(ws)}")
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
        folha([ims[k] for k in sorted(ims)], os.path.join(OUT, "frames_coop.jpg"))
        return
    wav = os.path.join(OUT, "coop_natal.wav")
    audio(wav)
    render(os.path.join(OUT, "coop_natal.mp4"), wav)


if __name__ == "__main__":
    main()
