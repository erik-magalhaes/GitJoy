#!/usr/bin/env python3
"""Reels "PESSOA NOVA EM 2027" (Jéssica, 28/dez/2026): "Eu sei que você prometeu ser uma pessoa diferente em 2027,
então eu trouxe 6 jogos que vão combinar com a sua nova personalidade." Roteiro em roteiro_pessoa_nova.md (ela mudou
as falas: o vídeo segue o que ela FALOU). Brutos em brutos/dez28/ (fora do git; Drive de brutos, VID_20261228_06xxxx).

Pedido do Erik: a FOTO DO JOGO aparece onde ela APONTA PRA CIMA (a câmera "desce" e a caixa cai do alto, em cima do
fundo de parede estendido), edição CINEMATOGRÁFICA e ENGRAÇADA: punch-in alternado por frase, empurrãozinho lento,
crash zoom no rosto com faixas de cinema nas pausas dramáticas, chicote entre os vídeos. SEM música e SEM efeito
sonoro (regra de 11/dez). Pausas cortadas pela energia (o "s" do fim fica), as dramáticas ficam curtas mas ficam.

    /usr/bin/python3 novo2027.py --frame 3 10 20       # out/frames_novo2027.jpg
    /usr/bin/python3 novo2027.py                       # out/novo2027_{legendado,sem_legenda}.mp4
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
from motor import W, H, FPS, ease, seg, out_back, logo_card, cola, folha, ffmpeg, emoji  # noqa: E402
from base import texto  # noqa: E402

BR = os.path.join(ROOT, "brutos", "dez28")
A = os.path.join(ROOT, "assets", "novo2027")
OUT = os.path.join(ROOT, "out")
ROSTO = os.path.join(ROOT, "assets", "modelos", "yunet.onnx")
TR = json.load(open(os.path.join(BR, "transc_medium.json")))

MARROM, PETROLEO, AMARELO, BRANCO, LARANJA, VERDE = (63, 36, 18), (28, 124, 150), (255, 199, 31), (250, 250, 250), \
    (244, 136, 37), (46, 160, 90)
GRADE = "hqdn3d=1.5:1.5:3:3,unsharp=5:5:0.35:5:5:0.0,eq=contrast=1.04:saturation=1.02:gamma=1.01"
VOZ = ("highpass=f=80,afftdn=nr=10:nf=-48,equalizer=f=250:t=q:w=1.2:g=-2,equalizer=f=3200:t=q:w=1.4:g=1.5,"
       "acompressor=threshold=-20dB:ratio=2.5:attack=6:release=140:makeup=2dB")

# arquivo, ini, fim (bruto), instante em que ela APONTA pra cima (caixa cai), foto, nome, até quando a caixa fica,
# pausas dramáticas [(fim da palavra antes, começo da palavra depois, quanto da pausa fica)]
VIDEOS = [
    dict(src="062638", a=0.40, b=7.75),
    dict(src="062844", a=0.0, b=17.0, aponta=4.05, foto="harmonies", nome="HARMONIES", sai=8.9,
         drama=[(9.5, 0.3), (15.2, 0.35)]),
    dict(src="063122", a=0.45, b=18.45, aponta=3.0, foto="coup", nome="COUP", sai=7.9,
         drama=[(16.6, 0.35)], fora=[(4.30, 9.50)], zoom=[(12.70, 1.3), (17.42, 1.7)]),
    dict(src="063338", a=0.50, b=11.55, aponta=2.8, foto="next-station-london", nome="NEXT STATION LONDON", sai=8.6,
         zoom=[(8.74, 1.35)], fora=[(4.92, 5.62)], inteiro=[(8.6, 11.55)]),
    dict(src="063428", a=2.15, b=13.45, aponta=6.4, foto="throw-throw-burrito", nome="THROW THROW BURRITO", sai=10.9,
         drama=[(11.3, 0.3)], fora=[(5.16, 5.98)]),
    dict(src="063610", a=0.0, b=8.55, aponta=1.4, foto="high-society", nome="HIGH SOCIETY", sai=6.6),
    dict(src="063832", a=0.0, b=14.75, aponta=2.4, foto="passaporte-mundo", nome="PASSAPORTE MUNDO", sai=7.6,
         drama=[(12.0, 0.3), (13.1, 0.2), (13.6, 0.2)], zoom=[(9.80, 1.25), (12.56, 1.6), (13.96, 1.8)], inteiro=[(8.5, 14.75)],
         fusos=9.88),
    dict(src="064107", a=9.15, b=22.74, bio=18.02),
]
FINAL = 2.6
VEL = 1.2               # fala e imagem 1,2x (pedido: no máximo 1 minuto)
PAUSA = 0.09
CHICOTE = 0.16          # meia transição (s) entre vídeos
DESCE = 380             # quanto a imagem desce quando a caixa cai do alto

CORRIGE = {"duke": "Duque", "cartel": "carta", "fuso": "fusos", "-horários?": "horários?", "e...": "e...",
           "dó": "dó"}


def nq(d):
    return max(1, round(d * FPS))


# ---------------------------------------------------------------- energia → pedaços (pausas cortadas)
@lru_cache(None)
def pcm(src):
    r = subprocess.run([ffmpeg(), "-loglevel", "error", "-i", os.path.join(BR, src + ".mp4"), "-vn", "-ac", "1",
                        "-ar", "44100", "-f", "s16le", "-"], capture_output=True)
    return np.frombuffer(r.stdout, np.int16).astype(np.float64) / 32768


@lru_cache(None)
def envelope(src):
    x = pcm(src)
    h = 441
    n = len(x) // h
    fr = x[:n * h].reshape(n, h)
    db = 20 * np.log10(np.sqrt((fr ** 2).mean(1)) + 1e-9)
    alto = np.diff(fr, axis=1)          # agudos grosseiros: chiado do "s"
    dbh = 20 * np.log10(np.sqrt((alto ** 2).mean(1)) + 1e-9)
    return db, dbh


def ativo(src, t):
    db, dbh = envelope(src)
    i = min(len(db) - 1, max(0, int(t * 100)))
    piso = np.percentile(db, 8)
    pisoh = np.percentile(dbh, 8)
    return db[i] > piso + 12 or dbh[i] > pisoh + 14


def silencios(src, a, b, thr=20, minimo=0.25):
    db, dbh = envelope(src)
    act = (db > np.percentile(db, 8) + thr) | (dbh > np.percentile(dbh, 8) + thr + 4)
    i0, i1 = int(a * 100), min(len(db), int(b * 100))
    runs, s = [], None
    for i in range(i0, i1 + 1):
        if i < i1 and not act[i]:
            s = i if s is None else s
        else:
            if s is not None and (i - s) / 100 >= minimo:
                runs.append((s / 100, i / 100))
            s = None
    return runs


@lru_cache(None)
def espectro(src):
    """por bloco de 10 ms: fração da energia em 80–1000 Hz (voz) e acima de 4,5 kHz (chiado do 's')."""
    x = pcm(src)
    h, n = 441, 1024
    m = (len(x) - n) // h
    fr = np.lib.stride_tricks.sliding_window_view(x, n)[::h][:m] * np.hanning(n)
    p = np.abs(np.fft.rfft(fr, axis=1)) ** 2
    f = np.fft.rfftfreq(n, 1 / 44100)
    tot = p[:, f > 60].sum(1) + 1e-12
    return p[:, (f > 80) & (f < 1000)].sum(1) / tot, p[:, f > 4500].sum(1) / tot


def sem_respiro(src, a, b):
    """avança o começo enquanto for respiração (som sem grave e sem chiado agudo), até 0,5 s."""
    db, _ = envelope(src)
    gr, ag = espectro(src)
    piso = np.percentile(db, 8)
    t = a
    while t < min(b - 0.1, a + 0.5):
        i = int(t * 100)
        if i >= len(gr):
            break
        voz = db[i] > piso + 20 and (gr[i] > 0.35 or ag[i] > 0.5)
        if voz:
            break
        t += 0.01
    return max(a, t - 0.04)


def pedacos(v):
    """Pausa (energia baixa ≥ 0,18 s) vira PAUSA s: ficam 2/3 depois da fala e 1/3 antes da próxima.
    Nas pausas DRAMÁTICAS (`drama`: um instante dentro da pausa, quanto fica) fica mais. Respiração no começo de
    cada pedaço sai; trechos em `fora` (frases que saíram pra caber em 1 minuto) também."""
    out, ini = [], v["a"]
    inicios = [w["s"] for w in TR[v["src"]] if v["a"] - 0.05 <= w["s"] < v["b"]]
    for s0, s1 in silencios(v["src"], v["a"], v["b"], minimo=0.18):
        dentro = [x for x in inicios if s0 + 0.05 < x < s1]       # palavra falada baixinho: não corta
        if dentro:
            s1 = max(s0, min(dentro) - 0.05)
        fica = next((k for x, k in v.get("drama", []) if s0 - 0.05 <= x <= s1 + 0.05), PAUSA)
        if any(i0 <= s0 and s1 <= i1 for i0, i1 in v.get("inteiro", [])) and s1 < v["b"] - 0.02:
            continue                               # frase que ele pediu inteira: pausa natural fica
        if s0 <= v["a"] + 0.1:                     # silêncio no começo: começa na fala
            ini = max(ini, s1 - 0.04)
            continue
        if s1 >= v["b"] - 0.02:
            out.append((ini, min(v["b"], s0 + (0.3 if v.get("inteiro") else 0.12))))
            ini = None
            break
        if s1 - s0 <= fica + 0.02:
            continue
        out.append((ini, s0 + fica * 2 / 3))
        ini = s1 - fica / 3
    if ini is not None:
        out.append((ini, v["b"]))
    for f0, f1 in v.get("fora", []):
        novo = []
        for a, b in out:
            if b <= f0 or a >= f1:
                novo.append((a, b))
                continue
            if a < f0:
                novo.append((a, f0))
            if b > f1:
                novo.append((f1, b))
        out = novo
    out = [(sem_respiro(v["src"], a, b), b) for a, b in out]
    return [(a, b) for a, b in out if b - a > 0.15]


def linha():
    tl, t = [], 0.0
    for k, v in enumerate(VIDEOS):
        for j, (a, b) in enumerate(pedacos(v)):
            n = nq((b - a) / VEL)
            tl.append(dict(k=k, j=j, src=v["src"], a=a, b=a + n * VEL / FPS, n=n, t0=t, t1=t + n / FPS))
            t += n / FPS
    return tl, t


TL, T_FIM = linha()
DUR = T_FIM + FINAL


def ped(t):
    return next((p for p in TL if p["t0"] <= t < p["t1"] - 1e-9), TL[-1])


def v_tempo(k, raw):
    """tempo do bruto → tempo no vídeo (o pedaço que contém, ou o começo do seguinte)."""
    for p in TL:
        if p["k"] == k and raw < p["b"]:
            return p["t0"] + max(0.0, raw - p["a"]) / VEL
    return max(p["t1"] for p in TL if p["k"] == k)


def bruto(p, t):
    return p["a"] + (t - p["t0"]) * VEL


# ---------------------------------------------------------------- rosto (YuNet, mediana por vídeo)
_CACHE = os.path.join(OUT, "_novo2027_rosto.json")


@lru_cache(None)
def rostos():
    if os.path.exists(_CACHE):
        return json.load(open(_CACHE))
    import cv2
    det = cv2.FaceDetectorYN.create(ROSTO, "", (W, H), 0.7)
    res = {}
    for v in VIDEOS:
        pr = subprocess.Popen([ffmpeg(), "-loglevel", "error", "-ss", str(v["a"]), "-to", str(v["b"]), "-i",
                               os.path.join(BR, v["src"] + ".mp4"), "-vf", f"fps=4,scale={W}:{H}", "-an", "-f",
                               "rawvideo", "-pix_fmt", "bgr24", "-"], stdout=subprocess.PIPE)
        trilha = []
        k = 0
        while True:
            buf = pr.stdout.read(W * H * 3)
            if len(buf) < W * H * 3:
                break
            fr = np.frombuffer(buf, np.uint8).reshape(H, W, 3)
            _, f = det.detect(fr)
            if f is not None and len(f):
                x, y, w, h = f[0][:4]
                trilha.append((v["a"] + k / 4, float(x + w / 2), float(y + h * 0.45), float(h)))
            k += 1
        pr.wait()
        res[v["src"]] = trilha
    json.dump(res, open(_CACHE, "w"))
    return res


def rosto(src, raw):
    tr = rostos()[src]
    ts = np.array([r[0] for r in tr])
    i = np.argsort(np.abs(ts - raw))[:5]
    return tuple(float(np.median([tr[j][c] for j in i])) for c in (1, 2, 3))


# ---------------------------------------------------------------- câmera
def caixa_u(k, t):
    """0 → 1 enquanto a caixa está no alto (a imagem desce DESCE px)."""
    v = VIDEOS[k]
    if "aponta" not in v:
        return 0.0
    t_in, t_out = v_tempo(k, v["aponta"]), v_tempo(k, v["sai"])
    return ease(seg(t, t_in - 0.05, t_in + 0.3)) * (1 - ease(seg(t, t_out, t_out + 0.3)))


def camera(p, t):
    """(zoom, centro x, centro y no bruto, descida, cinema 0..1)."""
    k = p["k"]
    v = VIDEOS[k]
    raw = bruto(p, t)
    z, cx, cy = 1.0, W / 2, H / 2                      # sem punch-in nem empurrão (pedido dele)
    cine = 0.0
    for t_raw, zz in v.get("zoom", []):                 # crash zoom no rosto
        tz = v_tempo(k, t_raw)
        if t >= tz - 0.02 and raw >= t_raw - 0.05:
            gx, gy, _ = rosto(p["src"], t_raw)          # rosto FIXO no zoom: nada de tremidinha
            u = ease(seg(t, tz, tz + 0.22))
            z = 1.0 + (zz - 1.0) * u
            cx, cy = W / 2 + (gx - W / 2) * u, H / 2 + (gy - 40 - H / 2) * u
            cine = ease(seg(t, tz, tz + 0.2))
    d = caixa_u(k, t)
    if d > 0:
        z = z + (1.0 - z) * d
        cx, cy = cx + (W / 2 - cx) * d, cy + (H / 2 - cy) * d
    cw, ch = W / z, H / z
    cx = min(max(cx, cw / 2), W - cw / 2)
    cy = min(max(cy, ch / 2), H - ch / 2)
    return z, cx, cy, d * DESCE, cine


def enquadra(fr, z, cx, cy, desce):
    im = Image.fromarray(fr)
    if z != 1.0 or cx != W / 2 or cy != H / 2:
        cw, ch = W / z, H / z
        im = im.transform((W, H), Image.EXTENT, (cx - cw / 2, cy - ch / 2, cx + cw / 2, cy + ch / 2), Image.BICUBIC)
    if desce > 0.5:
        d = int(round(desce))
        topo = im.crop((0, 0, W, d)).transpose(Image.FLIP_TOP_BOTTOM).filter(ImageFilter.GaussianBlur(18))
        topo = Image.blend(topo, Image.new("RGB", topo.size, (150, 152, 152)), 0.25)
        novo = Image.new("RGB", (W, H))
        novo.paste(im.crop((0, 0, W, H - d)), (0, d))
        novo.paste(topo, (0, 0))
        # emenda suave
        m = Image.linear_gradient("L").resize((W, 60)).transpose(Image.FLIP_TOP_BOTTOM)
        faixa = im.crop((0, 0, W, 60))
        novo.paste(faixa, (0, d), Image.eval(m, lambda x: 255 - x))
        im = novo
    return im


def chicote(im, t):
    """borrão de chicote entre um vídeo e outro."""
    for p in TL:
        if p["j"] != 0 or p["k"] == 0:
            continue
        u = (t - p["t0"]) / CHICOTE
        if -1 <= u < 1:
            s = 1 - abs(u)
            dx = int(s * 260 * (1 if u < 0 else -1))
            a = np.asarray(im).astype(np.float32)
            k = max(1, int(s * 60))
            ker = np.ones(k) / k
            a = np.apply_along_axis(lambda r: np.convolve(r, ker, mode="same"), 1, a[::2, ::2])
            im2 = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).resize((W, H))
            return Image.fromarray(np.roll(np.asarray(im2), dx, 1))
    return im


VINHETA = None


def acabamento(im, cine):
    global VINHETA
    if VINHETA is None:
        yy, xx = np.mgrid[0:H, 0:W]
        r = np.sqrt(((xx - W / 2) / (W * 0.62)) ** 2 + ((yy - H / 2) / (H * 0.62)) ** 2)
        VINHETA = np.clip(1 - 0.28 * np.clip(r - 0.55, 0, 1) ** 1.5, 0, 1)[..., None]
    a = np.asarray(im).astype(np.float32)
    if cine > 0:                                     # cinema: mais contraste, menos cor, vinheta forte
        lum = a.mean(2, keepdims=True)
        a = a * (1 - 0.25 * cine) + lum * 0.25 * cine
        a = (a - 128) * (1 + 0.12 * cine) + 128
    a = a * (VINHETA ** (1 + 1.5 * cine))
    im = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))
    if cine > 0:
        barra = int(150 * cine)
        d = ImageDraw.Draw(im)
        d.rectangle((0, 0, W, barra), fill=(0, 0, 0))
        d.rectangle((0, H - barra, W, H), fill=(0, 0, 0))
    return im


# ---------------------------------------------------------------- textos
def pop(u):
    if u < 0:
        return 0
    if u < 0.12:
        return 1.3 - 0.3 * ease(u / 0.12)
    return 1 + 0.05 * np.exp(-(u - 0.12) / 0.06) * np.cos((u - 0.12) * 55)


@lru_cache(None)
def poster(arq, s=500):
    im = Image.open(os.path.join(A, arq + ".jpg")).convert("RGB").resize((s, s), Image.LANCZOS)
    b = 14
    out = Image.new("RGBA", (s + 2 * b + 16, s + 2 * b + 16), (0, 0, 0, 0))
    d = ImageDraw.Draw(out)
    d.rounded_rectangle((16, 16, s + 2 * b + 15, s + 2 * b + 15), radius=36, fill=MARROM)
    d.rounded_rectangle((0, 0, s + 2 * b, s + 2 * b), radius=36, fill=BRANCO, outline=MARROM, width=6)
    m = Image.new("L", (s, s), 0)
    ImageDraw.Draw(m).rounded_rectangle((0, 0, s - 1, s - 1), radius=24, fill=255)
    out.paste(im, (b, b), m)
    return out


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
def tx(txt, s, cor):
    return texto(txt, "lilita", s, cor, MARROM, 6, 5, MARROM)


def palavras(k):
    v = VIDEOS[k]
    out = []
    for w in TR[v["src"]]:
        if not (v["a"] - 0.05 <= w["s"] < v["b"]):
            continue
        txt = w["w"].strip()
        limpo = txt.lower().strip(".,")
        txt = CORRIGE.get(txt.lower(), CORRIGE.get(limpo, txt))
        if txt.lower() == "-horários?":
            txt = "horários?"
        if v["src"] == "063832" and w["s"] > 13.9 and txt.lower() in ("faz", "bem."):   # ela diz "Não sei."
            if txt.lower() == "faz":
                out.append((w["s"], w["e"] + 0.2, "sei."))
            continue
        out.append((w["s"], w["e"], txt))
    # "fuso -horários" → "fusos horários"
    return [(s, e, "fusos" if t == "fuso" else t) for s, e, t in out]


@lru_cache(None)
def blocos(k):
    bl, atual = [], []
    for w in palavras(k):
        atual.append(w)
        if len(atual) == 3 or re.search(r"[.,!?]$", w[2]):
            bl.append(atual)
            atual = []
    if atual:
        bl.append(atual)
    return bl


def legenda(img, p, t, y):
    raw = bruto(p, t)
    for bl in blocos(p["k"]):
        if bl[0][0] - 0.05 <= raw < bl[-1][1] + 0.25:
            ims = [tx(w[2].upper(), 72, AMARELO if w[0] <= raw else BRANCO) for w in bl]
            tw = sum(i.width for i in ims) - 4 * (len(ims) - 1)
            x = (W - tw) / 2
            for i in ims:
                img.alpha_composite(i, (int(x), int(y - i.height / 2)))
                x += i.width - 4
            return


def overlay(t, leg=True):
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    if t >= T_FIM:
        tela_final(img, t - T_FIM)
        return img
    p = ped(t)
    k = p["k"]
    v = VIDEOS[k]
    _, _, _, desce, cine = camera(p, t)
    if cine < 0.5:
        img.alpha_composite(logo_card(150), (W - 186, 46 + int(desce * 0.0)))
    if "aponta" in v:
        t_in, t_out = v_tempo(k, v["aponta"]), v_tempo(k, v["sai"])
        if t_in - 0.05 <= t < t_out + 0.3:
            cai = ease(seg(t, t_in - 0.05, t_in + 0.28))
            sobe = ease(seg(t, t_out, t_out + 0.3))
            y = -400 + (215 + 400) * out_back(seg(t, t_in - 0.05, t_in + 0.32)) - 700 * sobe
            rot = (-4, 3)[k % 2] + 6 * math.sin((t - t_in) * 2.2) * math.exp(-(t - t_in) * 0.6) * (cai > 0.99)
            cola(img, poster(v["foto"], 420), W / 2, y + 50, rot=rot)
            cola(img, pilula(v["nome"], 52, LARANJA), W / 2, y + 300, rot=-rot * 0.6,
                 sc=pop(t - t_in - 0.25) if t > t_in + 0.25 else 0)
    if "fusos" in v:
        tf = v_tempo(k, v["fusos"])
        if tf <= t < v_tempo(k, 11.30):
            cola(img, pilula("11 FUSOS HORÁRIOS!", 62, PETROLEO), W / 2, 1340, rot=-3, sc=pop(t - tf))
            cola(img, emoji("🌍", 120), W / 2 + 380, 1230, rot=10, sc=pop(t - tf - 0.1))
            cola(img, emoji("🕐", 96), W / 2 - 390, 1240, rot=-12, sc=pop(t - tf - 0.15))
    if "bio" in v:
        tb = v_tempo(k, v["bio"])
        if t >= tb:
            cola(img, pilula("LINK NA BIO · @SUAVEZ_BG", 58, VERDE), W / 2, 1250, rot=-2, sc=pop(t - tb))
        tk = v_tempo(k, 21.90)
        if t >= tk:
            cola(img, emoji("😘", 170), 820, 700, rot=12, sc=pop(t - tk))
    if leg:
        legenda(img, p, t, 1450 if cine < 0.5 else 1500)
    return img


def tela_final(img, lt):
    cola(img, logo_card(330), W / 2, 230, sc=out_back(seg(lt, 0.0, 0.4)))
    fotos = [v["foto"] for v in VIDEOS if "foto" in v]
    pos = [(W / 2 - 330, 590), (W / 2, 590), (W / 2 + 330, 590), (W / 2 - 330, 900), (W / 2, 900), (W / 2 + 330, 900)]
    for j, (fo, (x, y)) in enumerate(zip(fotos, pos)):
        cola(img, poster(fo, 260), x, y, rot=(-4, 3, -2, 4, -3, 2)[j], sc=out_back(seg(lt, 0.1 + 0.06 * j, 0.4 + 0.06 * j)))
    v = ease(seg(lt, 0.6, 1.0))
    linhas = [("QUAL VAI SER A SUA\nNOVA PERSONALIDADE?", "lilita", 66, AMARELO),
              ("COMENTA AQUI!", "lilita", 54, BRANCO),
              ("ALUGUE POR 5 OU 7 DIAS · RETIRE EM MAUÁ\nOU RECEBA EM CASA · LINK NA BIO", "figtree", 38, BRANCO)]
    ys = [1180, 1320, 1450]
    for (txt, fn, s, cor), y in zip(linhas, ys):
        cola(img, texto(txt, fn, s, cor, MARROM, 6 if fn == "lilita" else 3, 5 if fn == "lilita" else 3, MARROM,
                        entre=1.15), W / 2, y, alpha=v)


# ---------------------------------------------------------------- vídeo
def ler(src, a, n):
    pr = subprocess.Popen([ffmpeg(), "-loglevel", "error", "-ss", f"{a:.3f}", "-i", os.path.join(BR, src + ".mp4"),
                           "-frames:v", str(n), "-vf", f"setpts=PTS/{VEL},fps={FPS},scale={W}:{H},{GRADE}", "-an", "-f", "rawvideo",
                           "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
    k, ult = 0, None
    while k < n:
        buf = pr.stdout.read(W * H * 3)
        if len(buf) < W * H * 3:
            break
        ult = np.frombuffer(buf, np.uint8).reshape(H, W, 3)
        yield ult
        k += 1
    while k < n:
        yield ult
        k += 1
    pr.stdout.close()
    pr.wait()


def compoe(fr, p, t):
    z, cx, cy, desce, cine = camera(p, t)
    im = enquadra(fr, z, cx, cy, desce)
    im = chicote(im, t)
    return acabamento(im, cine)


FUNDO_FINAL = None


def quadros():
    global FUNDO_FINAL
    ultimo = None
    for p in TL:
        for i, fr in enumerate(ler(p["src"], p["a"], p["n"])):
            t = p["t0"] + i / FPS
            ultimo = compoe(fr, p, t)
            yield ultimo
    base = ultimo.filter(ImageFilter.GaussianBlur(22))
    FUNDO_FINAL = Image.blend(base, Image.new("RGB", (W, H), PETROLEO), 0.8)
    for _ in range(round(FINAL * FPS) + 2):
        yield FUNDO_FINAL


def audio(path):
    sr = 44100
    total = np.zeros(int(DUR * sr) + sr)
    for p in TL:
        r = subprocess.run([ffmpeg(), "-loglevel", "error", "-ss", f"{p['a']:.3f}", "-t", f"{p['n'] * VEL / FPS + 0.08:.3f}",
                            "-i", os.path.join(BR, p["src"] + ".mp4"), "-vn", "-ac", "1", "-ar", "44100", "-af", VOZ + f",atempo={VEL}",
                            "-f", "s16le", "-"], capture_output=True)
        x = np.frombuffer(r.stdout, np.int16).astype(np.float64) / 32768
        x = x[:round(p["n"] / FPS * sr)].copy()
        f = int(0.012 * sr)
        x[:f] *= np.linspace(0, 1, len(x[:f]))
        x[-f:] *= np.linspace(1, 0, len(x[-f:]))
        i0 = round(p["t0"] * sr)
        total[i0:i0 + len(x)] += x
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


def render(saidas, wav):
    procs = {}
    for leg, saida in saidas.items():
        procs[leg] = subprocess.Popen([ffmpeg(), "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s",
                                       f"{W}x{H}", "-framerate", str(FPS), "-i", "-", "-i", wav, "-c:v", "libx264", "-crf",
                                       "19", "-preset", "medium", "-tune", "film", "-pix_fmt", "yuv420p", "-c:a", "aac",
                                       "-b:a", "192k", "-shortest", "-movflags", "+faststart", saida],
                                      stdin=subprocess.PIPE)
    for n, fr in enumerate(quadros()):
        t = n / FPS
        if t >= DUR:
            break
        for leg, pr in procs.items():
            im = fr.convert("RGBA")
            im.alpha_composite(overlay(t, leg))
            pr.stdin.write(im.convert("RGB").tobytes())
    for leg, pr in procs.items():
        pr.stdin.close()
        pr.wait()
        print("ok", saidas[leg], os.path.getsize(saidas[leg]) // 1024 ** 2, "MB", round(DUR, 1), "s", flush=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--frame", type=float, nargs="*")
    ap.add_argument("--pedacos", action="store_true")
    a = ap.parse_args()
    os.makedirs(OUT, exist_ok=True)
    if a.pedacos:
        for p in TL:
            print(p["k"], p["src"], f"{p['a']:.2f}-{p['b']:.2f}", f"t={p['t0']:.2f}")
        print("fim", round(T_FIM, 2), "dur", round(DUR, 2))
        return
    rostos()
    if a.frame:
        ims = []
        for t in a.frame:
            if t >= T_FIM:
                im = Image.new("RGB", (W, H), PETROLEO).convert("RGBA")
            else:
                p = ped(t)
                fr = next(iter(ler(p["src"], bruto(p, t), 1)))
                im = compoe(fr, p, t).convert("RGBA")
            im.alpha_composite(overlay(t))
            ims.append(im.convert("RGB"))
        folha(ims, os.path.join(OUT, "frames_novo2027.jpg"))
        return
    wav = os.path.join(OUT, "novo2027.wav")
    audio(wav)
    render({True: os.path.join(OUT, "novo2027_legendado.mp4"), False: os.path.join(OUT, "novo2027_sem_legenda.mp4")}, wav)


if __name__ == "__main__":
    main()
