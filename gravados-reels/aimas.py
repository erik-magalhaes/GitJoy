#!/usr/bin/env python3
"""Reels "AI, MAS…" (Erik, 13/dez/2026; referência: "ai, mas não tem filme bom na Netflix" com o pôster do filme).
Ele faz a reclamação com voz de chato e responde com um jogo, olhando pra câmera, na frente da estante.
Brutos em brutos/dez13/ (fora do git; câmera de TRÁS, não espelhar): 094520 (3:27) e 094929 (1:39).
Uso a ÚLTIMA tentativa boa de cada fala. Como a referência: a reclamação fica escrita
entre aspas o trecho todo; na resposta a câmera fecha nele (punch-in, segue o rosto com o YuNet do OpenCV) e a FOTO
DO SITE entra com um "PÁ!" (som + tranco) na altura das mãos dele; legenda palavra a palavra só da resposta.
Sem trilha (pedido de 11/dez); o PÁ foi pedido dele (13/dez). Nada dele de costas: cortes começam com ele de frente.

    python3 aimas.py --frame 1 5 12      # out/frames_aimas.jpg
    python3 aimas.py                     # out/aimas.mp4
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
from base import texto  # noqa: E402

BR = os.path.join(ROOT, "brutos", "dez13")
A = os.path.join(ROOT, "assets", "aimas")
OUT = os.path.join(ROOT, "out")
MARROM, PETROLEO, LARANJA, AMARELO, BRANCO = (63, 36, 18), (28, 124, 150), (244, 136, 37), (255, 199, 31), (250, 250, 250)
ROSA, VERM = (219, 39, 119), (206, 38, 44)
GRADE = "hqdn3d=1.5:1.5:3:3,unsharp=5:5:0.3:5:5:0.0,eq=contrast=1.02:saturation=1.03"
VOZ = "highpass=f=80,afftdn=nr=8:nf=-48,equalizer=f=250:t=q:w=1.2:g=-2,equalizer=f=3200:t=q:w=1.4:g=1.5"
TR = json.load(open(os.path.join(BR, "transc_medium.json")))

# reclamação escrita, arquivo, início, começo da resposta, fim, foto do site, nome, zoom (punch-in)
FALAS = [
    ("AI, MAS JOGO DE TABULEIRO\nDEMORA DEMAIS!", "094520", 3.07, 5.15, 7.95, "telma", "TELMA", 1.0),
    ("AI, MAS É MUITO DIFÍCIL\nDE APRENDER!", "094520", 40.35, 42.98, 45.95, "hitster", "HITSTER", 1.07),
    ("AI, MAS JOGO DE TABULEIRO\nÉ COISA DE CRIANÇA!", "094520", 139.85, 141.97, 145.38, "dead-by-daylight-the-board-game",
     "DEAD BY DAYLIGHT", 1.0),
    ("AI, MAS AQUI EM CASA\nÉ MUITA GENTE!", "094929", 33.38, 35.38, 38.85, "say-my-name", "SAY MY NAME", 1.07),
    ("AI, MAS JOGO DE TABULEIRO\nÉ MUITO CARO!", "094929", 87.35, 89.95, 95.9, None, None, 1.0),
]
# o que o Whisper (medium) errou: palavra → texto ("" = some)
CORRIGE = {"hitster": "Hitster", "delight": "Daylight", "dracula": "Drácula", "grille": "Girl", "r": "", ",99": "",
           "$12": "R$ 12,99", "99": ""}
FIX = {("094520", 5.22): "Telma", ("094520", 5.32): ""}      # "Até uma," = Telma
FINAL = 3.2
# "PÁ!" (tempo do bruto) além do começo da resposta: no "caro", o logo entra no "Sua Vez" e o preço no "R$"
PA_CARO = (89.70, 94.02)
ROSTO = os.path.join(ROOT, "assets", "modelos", "yunet.onnx")
Z_PERG, Y_PERG = 1.15, 500      # reclamação: plano médio, rosto em y≈500
Z_RESP, Y_RESP = 1.55, 420      # resposta: punch-in, rosto em y≈420
Y_ASPAS = 860


def nq(t0, d):
    return round((t0 + d) * FPS) - round(t0 * FPS)


def palavras(src, a, b):
    out = []
    for s in TR[src]:
        for w0, w1, w in s["pal"]:
            if a - 0.05 <= w0 < b:
                out.append([w0, w1, w.strip()])
    return out


# silêncio entre o gesto e o nome do jogo (tempo do bruto): sai, a fala emenda no gesto
FIM_IMG = {3: 38.48}      # Say my Name: a imagem para aqui (depois ele vira), a voz termina o "diversão"
CORTE = {0: (4.85, 5.14), 1: (42.55, 42.88), 2: (141.72, 141.94), 3: (35.12, 35.28), 4: (89.38, 89.62)}


def v_local(k, raw):
    """tempo do bruto → tempo dentro do trecho (o corte some)."""
    a = FALAS[k][2]
    c0, c1 = CORTE[k]
    if raw <= c0:
        return raw - a
    return max(c0, raw - (c1 - c0)) - a


def r_bruto(k, loc):
    a = FALAS[k][2]
    c0, c1 = CORTE[k]
    return a + loc if a + loc < c0 else a + loc + (c1 - c0)


def linha():
    tl, t = [], 0.0
    for k, (q, src, a, c, b, foto, nome, z) in enumerate(FALAS):
        n = nq(t, b - a - (CORTE[k][1] - CORTE[k][0]))
        tl.append(dict(k=k, src=src, a=a, n=n, t0=t, tc=t + v_local(k, c), t1=t + n / FPS, z=z))
        t += n / FPS
    return tl, t


TL, T_FIM = linha()
DUR = T_FIM + FINAL


# ---------------------------------------------------------------- peças
def titulo(txt, s, cor=BRANCO):
    return texto(txt, "lilita", s, cor, MARROM, max(6, s // 11), max(5, s // 13), MARROM, entre=1.05)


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
def poster(arq, s=470):
    """Foto do site (quadrada, fundo laranja) com borda branca, cantos redondos e sombra marrom."""
    im = Image.open(os.path.join(A, arq + ".jpg")).convert("RGB").resize((s, s), Image.LANCZOS)
    b = 14
    out = Image.new("RGBA", (s + 2 * b + 14, s + 2 * b + 14), (0, 0, 0, 0))
    d = ImageDraw.Draw(out)
    d.rounded_rectangle((14, 14, s + 2 * b + 13, s + 2 * b + 13), radius=36, fill=MARROM)
    d.rounded_rectangle((0, 0, s + 2 * b, s + 2 * b), radius=36, fill=BRANCO, outline=MARROM, width=6)
    m = Image.new("L", (s, s), 0)
    ImageDraw.Draw(m).rounded_rectangle((0, 0, s - 1, s - 1), radius=24, fill=255)
    out.paste(im, (b, b), m)
    return out


def legenda(img, p, t):
    """Palavra a palavra (blocos de até 3), a falada em amarelo."""
    k = p["k"]
    src, a, c, b = FALAS[k][1], FALAS[k][2], FALAS[k][3], FALAS[k][4]
    ws = [w for w in palavras(src, c - 0.15, b)]
    if not ws:
        return
    raw = a + (t - p["t0"])
    blocos, atual = [], []
    for w in ws:
        atual.append(w)
        if len(atual) == 3 or re.search(r"[.,!?]$", w[2]):
            blocos.append(atual)
            atual = []
    if atual:
        blocos.append(atual)
    for bl in blocos:
        if bl[0][0] - 0.05 <= raw < (bl[-1][1] + 0.25):
            partes = []
            for w in bl:
                limpo = w[2].lower().strip(".")
                txt = FIX.get((src, round(w[0], 2)), CORRIGE.get(limpo, CORRIGE.get(re.sub(r"[^\wÀ-ú$]", "", limpo), w[2].strip(".,"))))
                if not txt:
                    continue
                partes.append((txt.upper(), AMARELO if w[0] <= raw else BRANCO))
            if not partes:
                return
            ims = [texto(x, "lilita", 70, cor, MARROM, 6, 5, MARROM) for x, cor in partes]
            tw = sum(i.width for i in ims) - 4 * (len(ims) - 1)
            x = (W - tw) / 2
            for i in ims:
                img.alpha_composite(i, (int(x), int(1585 - i.height / 2)))
                x += i.width - 4
            return


# ---------------------------------------------------------------- câmera (segue o rosto)
def _rosto_track(src, a, dur):
    import cv2
    d = cv2.FaceDetectorYN.create(ROSTO, "", (540, 960), 0.6)
    passo = 1 / 6
    r = subprocess.run([ffmpeg(), "-loglevel", "error", "-ss", f"{a:.3f}", "-t", f"{dur:.3f}", "-i",
                        os.path.join(BR, src + ".mp4"), "-vf", "fps=6,scale=540:960", "-f", "rawvideo", "-pix_fmt",
                        "bgr24", "-"], capture_output=True)
    fr = np.frombuffer(r.stdout, np.uint8).reshape(-1, 960, 540, 3)
    pts = []
    for k, g in enumerate(fr):
        _, f = d.detect(np.ascontiguousarray(g))
        if f is not None:
            x, y, w, h = max(f, key=lambda v: v[2])[:4]
            if w > 60:
                pts.append((k * passo, float(x + w / 2) * 2, float(y + h / 2) * 2, float(w) * 2))
    return pts


_CACHE = os.path.join(OUT, "_aimas_rosto.json")


@lru_cache(None)
def rastros():
    cache = json.load(open(_CACHE)) if os.path.exists(_CACHE) else {}
    out = {}
    for p in TL:
        dur = FALAS[p["k"]][4] - p["a"] + 0.2
        chave = f"{p['src']}_{p['a']:.2f}_{dur:.2f}"
        if chave not in cache:
            cache[chave] = _rosto_track(p["src"], p["a"], dur)
        pts = np.array(cache[chave])
        ts = np.array([r_bruto(p["k"], i / FPS) - p["a"] for i in range(p["n"])])
        cols = [np.interp(ts, pts[:, 0], pts[:, c]) for c in (1, 2, 3)]
        # suaviza (~0,6 s) para a câmera não tremer
        k = 19
        ker = np.ones(k) / k
        cols = [np.convolve(np.pad(c, k // 2, mode="edge"), ker, mode="valid") for c in cols]
        out[p["k"]] = np.stack(cols, 1)
    os.makedirs(OUT, exist_ok=True)
    json.dump(cache, open(_CACHE, "w"))
    return out


# gesto de "segurar a placa" (tempo do bruto, centro entre as mãos x,y no quadro bruto 1080x1920, tamanho do pôster)
GESTO = {
    0: (4.55, 475, 1080, 430),     # Telma: o sinal (mãos em garra no peito); o "Telma" vem logo depois do corte
    1: (42.94, 520, 1180, 430),    # Hitster: no nome
    2: (141.45, 520, 1000, 420),   # Dead by Daylight: o sinal
    3: (35.00, 510, 1010, 450),    # Say my Name: o sinal
    4: (89.70, 430, 1030, 400),    # caro: mãos emoldurando → logo
}


@lru_cache(None)
def objeto(k):
    """(t do vídeo, x, y, tamanho) do que entra na mão; no 'caro' = logo no 'Sua Vez'."""
    p = TL[k]
    q, src, a, c, b, foto, *_ = FALAS[k]
    tg, x, y, sz = GESTO[k]
    if x is None:
        fx0, fy0, fw0 = rastros()[k][min(p["n"] - 1, max(0, round(v_local(k, tg) * FPS)))]
        x, y = fx0, fy0 + 0.62 * fw0 + 60 + sz / 2
    tv = p["t0"] + v_local(k, tg)
    i = min(p["n"] - 1, max(0, round((tv - p["t0"]) * FPS)))
    fx, fy, fw = rastros()[k][i]
    y = max(y, fy + 0.62 * fw + 25 + sz / 2)          # nunca em cima do queixo
    return tv, float(x), float(y), sz


def pas(p):
    """Instantes (tempo do vídeo) dos 'PÁ!' deste trecho."""
    k = p["k"]
    if FALAS[k][5]:
        return [objeto(k)[0]]
    return [objeto(k)[0]]          # o preço entra sem barulho


def planos(p):
    """Planos: (início, fim, zoom de, até, giro, modo). Câmera calma: sem giro, só zoom lento; close de vez em quando."""
    k, t0, tc, t1 = p["k"], p["t0"], p["tc"], p["t1"]
    tg = objeto(k)[0]
    if k % 2 == 1:                                               # de vez em quando: corta pro close no fim da reclamação
        m = t0 + 0.6 * (tg - t0)
        pl = [(t0, m, 1.12, 1.20, 0, "rosto:600"), (m, tg, 1.50, 1.56, 0, "rosto:640")]
    else:
        pl = [(t0, tg, 1.12, 1.30, 0, "rosto:600")]              # reclamação, aproximando devagar
    pl.append((tg, t1 + 1, 1.0, 1.06, 0, "mao"))                 # o jogo na mão, zoom bem lento
    return pl


@lru_cache(None)
def cabe_em_cima(k):
    p = TL[k]
    tv, ox, oy, sz = objeto(k)
    i = min(p["n"] - 1, max(0, round((tv - p["t0"]) * FPS)))
    fx, fy, fw = rastros()[k][i]
    queixo = fy + 0.62 * fw
    return (oy - sz / 2) - queixo > 175


def _encaixe(p):
    """zoom e centro que mostram do boné até embaixo do jogo."""
    k = p["k"]
    tv, ox, oy, sz = objeto(k)
    i = min(p["n"] - 1, max(0, round((tv - p["t0"]) * FPS)))
    fx, fy, fw = rastros()[k][i]
    topo, base = fy - 1.0 * fw, oy + sz / 2 + (60 if cabe_em_cima(k) else (160 if FALAS[k][5] else 250))
    z = min(max(1520 / (base - topo), 1.28), 1.8)                          # do boné até o jogo: pernas fora
    cy = max(topo + (H / 2 - 170) / z, base - (1760 - H / 2) / z)
    return z, (fx + ox) / 2, cy


@lru_cache(None)
def rosto_medio(k, i0, i1):
    r = rastros()[k]
    i0 = max(0, min(i0, len(r) - 1))
    i1 = max(i0 + 1, min(i1, len(r)))
    return float(r[i0:i1, 0].mean()), float(r[i0:i1, 1].mean())


def camera(p, t):
    """(escala, giro, centro x, centro y, rosto x, rosto y, largura do rosto)."""
    i = min(p["n"] - 1, max(0, round((t - p["t0"]) * FPS)))
    fx, fy, fw = rastros()[p["k"]][i]
    pl = planos(p)
    sh = next((x for x in pl if x[0] <= t < x[1]), pl[-1])
    pa_, pb, z0, z1, g, modo = sh
    u = ease(min(1.0, max(0.0, (t - pa_) / max(0.3, pb - pa_))))
    if modo == "mao":
        zf, cx, cy = _encaixe(p)
        z = zf * (z0 + (z1 - z0) * u)
    else:
        yalvo = float(modo.split(":")[1])
        z = z0 + (z1 - z0) * u
        mx, my = rosto_medio(p["k"], round((pa_ - p["t0"]) * FPS), round((pb - p["t0"]) * FPS))
        cx, cy = mx, my + (H / 2 - yalvo) / z          # câmera parada no plano (não segue cada mexida)
    for tp in pas(p):
        v = t - tp
        if 0 <= v < 0.25:            # só um soquinho de zoom no PÁ
            z *= 1 + 0.03 * np.exp(-v / 0.07)
    zc = z * (1 + 1.25 * abs(np.sin(np.radians(g))))   # margem para o giro não mostrar borda
    cw, ch = W / zc, H / zc
    cx = min(max(cx, cw / 2), W - cw / 2)
    cy = min(max(cy, ch / 2), H - ch / 2)
    return zc, g, cx, cy, fx, fy, fw


def na_tela(p, t, x, y):
    zc, g, cx, cy, *_ = camera(p, t)
    co, si = np.cos(np.radians(g)), np.sin(np.radians(g))
    dx, dy = x - cx, y - cy
    return W / 2 + zc * (co * dx + si * dy), H / 2 + zc * (-si * dx + co * dy)


def overlay(t):
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    if t >= T_FIM:
        tela_final(img, t - T_FIM)
        return img
    img.alpha_composite(logo_card(150), (W - 186, 46))
    p = next(x for x in TL if x["t0"] <= t < x["t1"] + 1e-6)
    q = FALAS[p["k"]][0]
    lt = t - p["t0"]
    zc, g, cx, cy, fx, fy, fw = camera(p, t)
    _, queixo = na_tela(p, t, fx, fy + 0.62 * fw)
    ya = queixo + 100
    tv, ox, oy, sz = objeto(p["k"])
    qi = aspas_img(q)
    sc = out_back(seg(lt, 0.0, 0.18))
    if t >= tv:
        _, topo = na_tela(p, t, ox, oy - sz / 2)
        if cabe_em_cima(p["k"]):        # frase no peito, entre o queixo e o jogo
            ya = min(ya, topo - qi.height / 2 - 12)
        else:                           # senão vai pra baixo do jogo (no "caro", embaixo do preço)
            _, pe = na_tela(p, t, ox, oy + sz / 2 + (0 if FALAS[p["k"]][5] else 95))
            ya = pe + qi.height / 2 + 18
            sc = out_back(seg(t, tv, tv + 0.2))
    cola(img, qi, W / 2, min(ya, 1760), sc=sc)
    return img          # sem legenda palavra a palavra (a referência não tem)


def pop(u):
    if u < 0.1:
        return 1.35 - 0.35 * ease(u / 0.1)
    return 1 + 0.04 * np.exp(-(u - 0.1) / 0.05) * np.cos((u - 0.1) * 60)


def na_mao(fr, p, t):
    """Desenha o jogo (ou o logo) no quadro BRUTO, entre as mãos: a câmera mexe e ele vai junto."""
    k = p["k"]
    tv, ox, oy, sz = objeto(k)
    if t < tv:
        return fr
    q, src, a, c, b, foto, nome, _ = FALAS[k]
    im = Image.fromarray(fr).convert("RGBA")
    u = t - tv
    r = (-4, 3)[k % 2]
    if foto:
        cola(im, poster(foto, sz - 40), ox, oy, rot=r, sc=pop(u))
    else:
        cola(im, logo_card(sz - 60), ox, oy, sc=pop(u))
        t2 = p["t0"] + v_local(k, PA_CARO[1])
        if t >= t2:
            cola(im, pilula("ALUGUE A PARTIR DE R$ 12,99", 34, VERDE), ox, oy + sz / 2 + 10, rot=-2, sc=pop(t - t2))
    return np.asarray(im.convert("RGB"))


@lru_cache(None)
def aspas_img(q):
    txt = "“" + q.replace("\n", " ").capitalize() + "”"
    pal = txt.split()
    melhor = min(range(1, len(pal)), key=lambda k: abs(len(" ".join(pal[:k])) - len(" ".join(pal[k:]))))
    txt = " ".join(pal[:melhor]) + "\n" + " ".join(pal[melhor:])
    return texto(txt, "lilita", 70, AMARELO, MARROM, 7, 0, MARROM, entre=1.0)


VERDE = (46, 160, 90)


def tela_final(img, lt):
    cola(img, logo_card(380), W / 2, 260, sc=out_back(seg(lt, 0.0, 0.4)))
    fotos = [f for f in (x[5] for x in FALAS) if f]
    for k, f in enumerate(fotos):
        x = W / 2 + ((k % 2) - 0.5) * 340
        y = 640 + (k // 2) * 330
        cola(img, poster(f, 290), x, y, rot=(-4, 3, -2, 4, -3, 2)[k], sc=out_back(seg(lt, 0.1 + 0.07 * k, 0.4 + 0.07 * k)))
    v = ease(seg(lt, 0.6, 1.0))
    linhas = [("ALUGUE POR 5 OU 7 DIAS", "lilita", 70, AMARELO),
              ("RETIRE EM MAUÁ OU RECEBA EM CASA", "figtree", 44, BRANCO),
              ("LINK NA BIO · @SUAVEZ_BG", "lilita", 60, BRANCO)]
    for j, (txt, f, s, cor) in enumerate(linhas):
        cola(img, texto(txt, f, s, cor, MARROM, 6 if f == "lilita" else 3, 5 if f == "lilita" else 3, MARROM, entre=1.2),
             W / 2, 1260 + j * 130, alpha=v)


# ---------------------------------------------------------------- vídeo
def ler(src, a, n):
    p = subprocess.Popen([ffmpeg(), "-loglevel", "error", "-ss", f"{a:.3f}", "-i", os.path.join(BR, src + ".mp4"),
                          "-frames:v", str(n), "-vf", f"fps={FPS},scale={W}:{H},{GRADE}", "-an", "-f",
                          "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
    k, ultimo = 0, None
    while k < n:
        buf = p.stdout.read(W * H * 3)
        if len(buf) < W * H * 3:
            break
        ultimo = np.frombuffer(buf, np.uint8).reshape(H, W, 3)
        yield ultimo
        k += 1
    while k < n:
        yield ultimo
        k += 1
    p.stdout.close()
    p.wait()


def list_pad(it, n):
    ult, k = None, -1
    for k, fr in enumerate(it):
        ult = fr
        yield fr
    for _ in range(n - k - 1):
        yield ult


def quadros():
    ultimo = None
    for p in TL:
        c0, c1 = CORTE[p["k"]]
        n1 = round((c0 - p["a"]) * FPS)
        n2 = p["n"] - n1
        if p["k"] in FIM_IMG:
            n2 = round((FIM_IMG[p["k"]] - c1) * FPS)
        pedacos = list_pad(__import__("itertools").chain(ler(p["src"], p["a"], n1), ler(p["src"], c1, n2)), p["n"])
        for i, fr in enumerate(pedacos):
            t = p["t0"] + i / FPS
            fr = na_mao(fr, p, t)
            zc, g, cx, cy, *_ = camera(p, t)
            co, si = np.cos(np.radians(g)) / zc, np.sin(np.radians(g)) / zc
            af = (co, -si, cx - co * W / 2 + si * H / 2, si, co, cy - si * W / 2 - co * H / 2)
            im = Image.fromarray(fr).transform((W, H), Image.AFFINE, af, Image.BICUBIC)
            ultimo = np.asarray(im)
            yield ultimo
    base = Image.fromarray(ultimo).filter(ImageFilter.GaussianBlur(20))
    fundo = np.asarray(Image.blend(base, Image.new("RGB", (W, H), PETROLEO), 0.78))
    for _ in range(round(FINAL * FPS) + 2):
        yield fundo


PRE_PA = 0.005      # o impacto começa quase em cima do quadro


def som_pa(sr=44100):
    """o barulho de impacto do vídeo de referência (média das 5 vezes alinhadas = sem a voz de lá)."""
    with wave.open(os.path.join(A, "impacto.wav")) as w:
        return np.frombuffer(w.readframes(w.getnframes()), np.int16) / 32768


# ---------------------------------------------------------------- áudio
def audio(path):
    sr = 44100
    total = np.zeros(int(DUR * sr) + sr)
    for p in TL:
        q, src, a, c, b, *_ = FALAS[p["k"]]
        r = subprocess.run([ffmpeg(), "-loglevel", "error", "-ss", f"{a:.3f}", "-t", f"{b - a + 0.1:.3f}", "-i",
                            os.path.join(BR, src + ".mp4"), "-vn", "-ac", "1", "-ar", "44100", "-af", VOZ, "-f", "s16le", "-"],
                           capture_output=True)
        x = np.frombuffer(r.stdout, np.int16).astype(np.float64) / 32768
        c0, c1 = CORTE[p["k"]]
        n1 = round(p["n"] and round((c0 - a) * FPS) / FPS * sr)     # o corte cai no mesmo quadro do vídeo
        j1 = n1 + round((c1 - c0) * sr)
        xf = int(0.008 * sr)
        ini, fim = x[:n1].copy(), x[j1:].copy()
        ini[-xf:] *= np.linspace(1, 0, xf)
        fim[:xf] *= np.linspace(0, 1, xf)
        x = np.concatenate([ini, fim])[:round(p["n"] / FPS * sr)]
        f = int(0.015 * sr)
        x[:f] *= np.linspace(0, 1, f)
        x[-f:] *= np.linspace(1, 0, f)
        i0 = round(p["t0"] * sr)
        total[i0:i0 + len(x)] += x
    pa = som_pa(sr)
    sfx = np.zeros_like(total)
    for p in TL:
        for tp in pas(p):
            i0 = round((tp - PRE_PA) * sr)
            sfx[i0:i0 + len(pa)] += pa
            j0, j1 = round((tp - 0.02) * sr), round((tp + 0.25) * sr)   # a voz abaixa um pouco no PÁ
            total[j0:j1] *= 0.7
    voz_pico = np.percentile(np.abs(total), 99.9)
    total += 0.95 * voz_pico * sfx
    with wave.open(path, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(sr)
        w.writeframes((np.clip(total[:int(DUR * sr)], -1, 1) * 32767).astype(np.int16).tobytes())
    r = subprocess.run([ffmpeg(), "-hide_banner", "-i", path, "-af", "loudnorm=I=-15.5:TP=-2:LRA=11:print_format=json",
                        "-f", "null", "-"], capture_output=True, text=True)
    m = json.loads(r.stderr[r.stderr.rindex("{"):r.stderr.rindex("}") + 1])
    tmp = path.replace(".wav", "_n.wav")
    subprocess.run([ffmpeg(), "-y", "-loglevel", "error", "-i", path, "-af",
                    f"loudnorm=I=-15.5:TP=-2:LRA=11:linear=true:measured_I={m['input_i']}:measured_TP={m['input_tp']}:"
                    f"measured_LRA={m['input_lra']}:measured_thresh={m['input_thresh']}:offset={m['target_offset']}",
                    "-ar", "44100", tmp], check=True)
    os.replace(tmp, path)


def render(saida, wav):
    p = subprocess.Popen([ffmpeg(), "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                          "-framerate", str(FPS), "-i", "-", "-i", wav, "-c:v", "libx264", "-crf", "19", "-preset", "medium",
                          "-tune", "film", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags",
                          "+faststart", saida], stdin=subprocess.PIPE)
    for n, fr in enumerate(quadros()):
        t = n / FPS
        if t >= DUR:
            break
        im = Image.fromarray(fr).convert("RGBA")
        im.alpha_composite(overlay(t))
        p.stdin.write(im.convert("RGB").tobytes())
    p.stdin.close()
    p.wait()
    print("ok", saida, os.path.getsize(saida) // 1024 ** 2, "MB", flush=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--frame", type=float, nargs="*")
    a = ap.parse_args()
    os.makedirs(OUT, exist_ok=True)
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
        folha([ims[k] for k in sorted(ims)], os.path.join(OUT, "frames_aimas.jpg"))
        return
    wav = os.path.join(OUT, "aimas.wav")
    audio(wav)
    render(os.path.join(OUT, "aimas.mp4"), wav)


if __name__ == "__main__":
    main()
