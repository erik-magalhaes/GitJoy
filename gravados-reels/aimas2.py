#!/usr/bin/env python3
"""Reels "AI, MAS…" 2 (Erik, 23/dez/2026), mesmo formato do aimas.py: reclamação com voz de chato → resposta com um
jogo. Brutos em brutos/dez23/ (fora do git; câmera de TRÁS, não espelhar; celular de lado → o ffmpeg desgira).
Ele segura a caixa do EMBLEMS com o microfone rosa espetado em cima (é o "microfone"): na resposta a FOTO DO SITE
entra com um "PÁ!" EM CIMA DA CAIXA (o rosa é rastreado por cor, o rosto pelo YuNet) e a cobre até o fim da fala.

Pedidos dele: DINÂMICO (cada fala tem 2–3 planos com zoom diferente, corte seco + soquinho de zoom no PÁ) e
ESCONDER A BAGUNÇA: a janela da câmera nunca passa de x 935 (sacolas, casaco e cadeira à direita da estante) e
nem de y 1800 (chão). Sem trilha; o PÁ é o do 1º vídeo (pedido dele em 13/dez).

Falas (última tentativa boa; cortes medidos pela energia, não pelo Whisper):
  1 parado → Throw Throw Burrito (111655; ele repete o nome 4 vezes: fica a 4ª)
  2 sempre perco → Marvel United (111013, sem o "Marvel United." solto do meio)
  3 só eu e o mozão → Drácula vs Van Helsing (111013, 2ª resposta)
  4 todo jogo é igual War e Banco Imobiliário → Unicorn Fever (111320)
  5 ninguém tem paciência pra regra → Trio (111458, 2ª tentativa)
  6 não tenho onde guardar → aluga com a gente (111530) + "O link tá na bio!" (111601)

    /usr/bin/python3 aimas2.py --frame 1 5 12      # out/frames_aimas2.jpg
    /usr/bin/python3 aimas2.py                     # out/aimas2.mp4
"""
import argparse
import json
import os
import subprocess
import sys
from functools import lru_cache

import numpy as np
from PIL import Image, ImageFilter

ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ROOT)
import aimas as A1  # noqa: E402  (peças do 1º vídeo)
from motor import emoji  # noqa: E402
from aimas import W, H, FPS, ease, seg, out_back, logo_card, cola, folha, ffmpeg, texto  # noqa: E402

BR = os.path.join(ROOT, "brutos", "dez23")
OUT = os.path.join(ROOT, "out")
MARROM, PETROLEO, AMARELO, BRANCO, VERDE = A1.MARROM, A1.PETROLEO, A1.AMARELO, A1.BRANCO, A1.VERDE
ROSTO = A1.ROSTO

# texto da reclamação, pedaços [(arquivo, ini, fim)], instante (bruto, no pedaço da resposta) do nome = PÁ, foto, zoom
FALAS = [
    dict(q="AI, MAS JOGO DE TABULEIRO É MUITO PARADO!", p=[("111655", 7.18, 9.08), ("111655", 17.40, 21.25), ("111655", 21.25, 21.57, 0.15, "burrito")],
         pa=17.45, foto="throw-throw-burrito", sai=20.90, aberto=20.70),      # 21,0–22,1: joga o burrito na câmera
    dict(q="AI, MAS EU SEMPRE PERCO!", p=[("111013", 115.98, 117.84), ("111013", 120.47, 124.52)],
         pa=120.50, foto="marvel-united"),
    dict(q="AI, MAS AQUI EM CASA É SÓ EU E O MOZÃO!", p=[("111013", 42.88, 45.18), ("111013", 53.83, 59.58)],
         pa=53.85, foto="dracula-vs-van-helsing"),
    dict(q="MAS TODO JOGO DE TABULEIRO É IGUAL WAR E BANCO IMOBILIÁRIO!", p=[("111320", 41.68, 44.68),
                                                                         ("111320", 50.53, 54.33),
                                                                         ("111320", 80.70, 83.45)],
         pa=50.55, foto="unicorn-fever", raiva=2),      # 3º pedaço: "fala que é igual War!" com efeito de raiva
    dict(q="AI, MAS AS PESSOAS NÃO TÊM PACIÊNCIA PRA APRENDER REGRA!", p=[("111458", 9.57, 12.10), ("111458", 15.07, 17.72)],
         pa=15.08, foto="trio"),
    dict(q="AI, MAS EU NÃO TENHO ONDE GUARDAR TANTO JOGO!", p=[("111530", 19.45, 24.50), ("111601", 2.80, 3.85)],
         pa=22.30, foto=None, bio=3.15),
]
FINAL = 3.4
JANELA = (30, 935, 1800)        # esquerda, direita e pé da área que pode aparecer (o resto é bagunça)


TREME = 0.3                     # depois do burrito bater: quadro parado tremendo, aí corta


def nq(t0, d):
    return round((t0 + d) * FPS) - round(t0 * FPS)


def linha():
    """Cada pedaço vira um plano: (fala, pedaço, arquivo, ini bruto, quadros, t0 no vídeo)."""
    tl, t = [], 0.0
    for k, f in enumerate(FALAS):
        for j, (src, a, b, *ex) in enumerate(f["p"]):
            vel = ex[0] if ex else 1.0              # < 1 = câmera lenta
            n = nq(t, (b - a) / vel + (TREME if len(ex) > 1 else 0))
            tl.append(dict(k=k, j=j, src=src, a=a, b=b, n=n, t0=t, t1=t + n / FPS, vel=vel, lento=ex[1] if ex else None))
            t += n / FPS
    return tl, t


TL, T_FIM = linha()
DUR = T_FIM + FINAL


def ped(t):
    return next((p for p in TL if p["t0"] <= t < p["t1"] + 1e-6), TL[-1])


@lru_cache(None)
def tempo_pa(k):
    """instante do PÁ no vídeo (o pedaço da fala que contém o tempo bruto do nome)."""
    f = FALAS[k]
    p = next(x for x in TL if x["k"] == k and x["a"] <= f["pa"] < x["b"])
    return p["t0"] + f["pa"] - p["a"]


# ---------------------------------------------------------------- rastreio (rosto + microfone rosa)
_CACHE = os.path.join(OUT, "_aimas2_rastro.json")


def _rastreia(src, a, b):
    import cv2
    det = cv2.FaceDetectorYN.create(ROSTO, "", (540, 960), 0.6)
    r = subprocess.run([ffmpeg(), "-loglevel", "error", "-ss", f"{a:.3f}", "-t", f"{b - a + 0.2:.3f}", "-i",
                        os.path.join(BR, f"20261223_{src}.mp4"), "-vf", "fps=10,scale=540:960", "-f", "rawvideo",
                        "-pix_fmt", "bgr24", "-"], capture_output=True)
    fr = np.frombuffer(r.stdout, np.uint8).reshape(-1, 960, 540, 3)
    out = []
    for i, g in enumerate(fr):
        g = np.ascontiguousarray(g)
        _, fc = det.detect(g)
        face = None
        if fc is not None:
            x, y, w, h = max(fc, key=lambda v: v[2])[:4]
            if w > 25:
                face = (float(x + w / 2) * 2, float(y + h / 2) * 2, float(w) * 2)
        rosa = None
        hsv = cv2.cvtColor(g, cv2.COLOR_BGR2HSV)
        m = ((hsv[..., 0] >= 158) & (hsv[..., 0] <= 178) & (hsv[..., 1] > 140) & (hsv[..., 2] > 150)).astype(np.uint8)
        if face:
            fx, fy, fw = (v / 2 for v in face)
            zona = np.zeros_like(m)
            zona[int(max(0, fy - 0.3 * fw)):int(min(960, fy + 5 * fw)), int(max(0, fx - 3 * fw)):int(min(540, fx + 3.5 * fw))] = 1
            m &= zona
        n, lab, st, cen = cv2.connectedComponentsWithStats(m)
        if n > 1:
            j = 1 + int(np.argmax(st[1:, cv2.CC_STAT_AREA]))
            if st[j, cv2.CC_STAT_AREA] >= 25:
                rosa = (float(cen[j][0]) * 2, float(st[j, cv2.CC_STAT_TOP]) * 2,
                        float(st[j, cv2.CC_STAT_TOP] + st[j, cv2.CC_STAT_HEIGHT]) * 2)
        out.append((i / 10, face, rosa))
    return out


@lru_cache(None)
def rastros():
    cache = json.load(open(_CACHE)) if os.path.exists(_CACHE) else {}
    res = {}
    for i, p in enumerate(TL):
        ch = f"{p['src']}_{p['a']:.2f}_{p['b']:.2f}"
        if ch not in cache:
            cache[ch] = _rastreia(p["src"], p["a"], p["b"])
        pts = cache[ch]
        ts = np.arange(p["n"]) / FPS * p["vel"]

        def serie(sel, ncol):
            ok = [(t, sel(v)) for t, *v in pts if sel(v) is not None]
            if not ok:
                return None
            tt = np.array([o[0] for o in ok])
            vv = np.array([o[1] for o in ok])
            cols = [np.interp(ts, tt, vv[:, c]) for c in range(ncol)]
            k = 7
            ker = np.ones(k) / k
            return np.stack([np.convolve(np.pad(c, k // 2, mode="edge"), ker, mode="valid") for c in cols], 1)

        face = serie(lambda v: v[0], 3)
        rosa = serie(lambda v: v[1], 3)
        res[i] = (face, rosa)
    os.makedirs(OUT, exist_ok=True)
    json.dump(cache, open(_CACHE, "w"))
    return res


def idx(p):
    return TL.index(p)


def rosto(p, t):
    face, _ = rastros()[idx(p)]
    i = min(p["n"] - 1, max(0, round((t - p["t0"]) * FPS)))
    return face[i]


def caixa_movel(p, t):
    """centro e tamanho da caixa do Emblems (no quadro bruto 1080x1920) no instante t."""
    face, rosa = rastros()[idx(p)]
    i = min(p["n"] - 1, max(0, round((t - p["t0"]) * FPS)))
    fx, fy, fw = face[i]
    if rosa is None:
        return fx + 0.9 * fw, fy + 2.4 * fw, 2.5 * fw
    rx, rtop, rbot = rosa[i]
    return rx, rtop + 1.05 * fw, 2.5 * fw


def caixa(p, t):
    """o pôster aparece onde a mão está no PÁ e FICA PARADO ali (pedido dele: nada de o jogo ficar se mexendo)."""
    tp = tempo_pa(p["k"])
    pp = ped(tp + 1e-4)
    return caixa_movel(pp, tp + 0.05)


@lru_cache(None)
def inclinacao(i_ped):
    """ângulo da linha dos olhos (graus) quadro a quadro, suavizado."""
    import cv2
    p = TL[i_ped]
    det = cv2.FaceDetectorYN.create(ROSTO, "", (540, 960), 0.6)
    r = subprocess.run([ffmpeg(), "-loglevel", "error", "-ss", f"{p['a']:.3f}", "-t", f"{p['b'] - p['a'] + 0.2:.3f}", "-i",
                        os.path.join(BR, f"20261223_{p['src']}.mp4"), "-vf", "fps=10,scale=540:960", "-f", "rawvideo",
                        "-pix_fmt", "bgr24", "-"], capture_output=True)
    fr = np.frombuffer(r.stdout, np.uint8).reshape(-1, 960, 540, 3)
    tt, aa = [], []
    for i, g in enumerate(fr):
        _, fc = det.detect(np.ascontiguousarray(g))
        if fc is not None:
            v = max(fc, key=lambda q: q[2])
            (x1, y1), (x2, y2) = v[4:6], v[6:8]
            tt.append(i / 10)
            aa.append(np.degrees(np.arctan2(y2 - y1, x2 - x1)))
    ts = np.arange(p["n"]) / FPS
    a = np.interp(ts, tt, aa) if tt else np.zeros(p["n"])
    k = 9
    return np.convolve(np.pad(a, k // 2, mode="edge"), np.ones(k) / k, mode="valid")


# ---------------------------------------------------------------- câmera
def planos(p):
    """planos do pedaço: (início, fim, zoom de, até, alvo do rosto na tela). Muda de plano no PÁ e no meio da fala."""
    k, t0, t1 = p["k"], p["t0"], p["t1"]
    close = k % 2 == 1
    if p["j"] == 0 and not (k == 5):
        return [(t0, t1, 1.62 if close else 1.30, (1.70 if close else 1.38), 620)]
    tp = tempo_pa(k)
    if k == 5 and p["j"] == 1:                  # "o link tá na bio": ele SOBE pro quadro, fala e corta
        return [(t0, t1, 1.22, 1.26, 760)]
    if FALAS[k].get("raiva") == p["j"]:         # vem chegando na câmera, bravo
        return [(t0, t1, 1.20, 1.32, 760)]
    pl = []
    if k == 5 and tp > t0 + 0.4:                # a reclamação do "guardar" está no mesmo pedaço da resposta
        pl.append((t0, tp, 1.62, 1.70, 620))
    f = FALAS[k]
    if "aberto" in f and p["j"] == 1:            # o arremesso do burrito: plano aberto, câmera parada
        ta = p["t0"] + f["aberto"] - p["a"]
        meio = tp + 0.55 * (ta - tp)
        return [(tp, meio, 1.28, 1.33, 600), (meio, ta, 1.42, 1.47, 600), (ta, t1, 1.20, 1.20, 700)]
    meio = tp + 0.55 * (t1 - tp)
    if t1 - tp > 2.6:
        pl += [(tp, meio, 1.28, 1.33, 600), (meio, t1, 1.42, 1.47, 600)]
    else:
        pl.append((tp, t1, 1.28, 1.34, 600))
    return pl


# burrito no quadro bruto (1080x1920) ao longo do arremesso, em fração da câmera lenta
BURRITO = [(0.0, 270, 1090), (0.46, 280, 1075), (0.68, 325, 1050), (0.81, 305, 1000), (0.89, 400, 950), (1.0, 560, 870)]


def camera(p, t):
    if p["lento"] == "burrito":                 # câmera lenta: aproxima no burrito vindo na cara
        t_bate = p["t1"] - TREME
        u = min(1.0, max(0.0, (t - p["t0"]) / (t_bate - p["t0"])))
        ant = TL[idx(p) - 1]
        z0, cx0, cy0, _ = camera(ant, ant["t1"] - 1e-3)
        bx = np.interp(u, [b[0] for b in BURRITO], [b[1] for b in BURRITO])
        by = np.interp(u, [b[0] for b in BURRITO], [b[2] for b in BURRITO])
        e = ease(u)
        z = z0 + (2.2 - z0) * e
        cx = cx0 + (bx - cx0) * min(1, e * 1.6)
        cy = cy0 + (by - cy0) * min(1, e * 1.6)
        cw, ch = W / z, H / z
        g = 0.0
        if t >= t_bate:                          # bateu: tremida forte
            k = round((t - t_bate) * FPS)
            cx += (34, -30, 26, -22, 18, -14, 10, -8, 6)[k % 9] / z
            cy += (-24, 20, -18, 14, -12, 9, -7, 5, -3)[k % 9] / z
            g = (2.5, -2.2, 1.8, -1.4, 1.0, -0.8, 0.5, -0.3, 0.2)[k % 9]
            z *= 1.04
            cw, ch = W / z, H / z
        cx = min(max(cx, cw / 2), W - cw / 2)
        cy = min(max(cy, ch / 2), H - ch / 2)
        return z, cx, cy, g
    return camera_plano(p, t, planos(p))


def camera_plano(p, t, pl):
    sh = next((x for x in pl if x[0] <= t < x[1]), pl[-1])
    a, b, z0, z1, yalvo = sh[:5]
    u = ease(min(1.0, max(0.0, (t - a) / max(0.3, b - a))))
    z = z0 + (z1 - z0) * u
    # rosto médio do plano (câmera parada no plano, sem seguir cada mexida)
    face, _ = rastros()[idx(p)]
    i0 = max(0, min(p["n"] - 1, round((a - p["t0"]) * FPS)))
    i1 = max(i0 + 1, min(p["n"], round((b - p["t0"]) * FPS)))
    mx, my = face[i0:i1, 0].mean(), face[i0:i1, 1].mean()
    giro = 0.0
    if len(sh) > 5:                                   # segue o rosto quadro a quadro e endireita pela linha dos olhos
        i = max(0, min(p["n"] - 1, round((t - p["t0"]) * FPS)))
        mx, my = face[i, 0], face[i, 1]
        giro = float(inclinacao(idx(p))[i])
    tp = tempo_pa(p["k"])
    v = t - tp
    if 0 <= v < 0.3:
        z *= 1 + 0.03 * np.exp(-v / 0.08)
    cw, ch = W / z, H / z
    cx = mx + (0.08 * cw if a >= tp else 0)          # na resposta, abre um pouco pro lado da caixa
    cy = my + (H / 2 - yalvo) / z
    esq, dir_, pe = JANELA
    cx = min(max(cx, esq + cw / 2), dir_ - cw / 2)
    cy = min(max(cy, ch / 2), min(H, pe) - ch / 2)
    return z, cx, cy, giro


def afim(z, cx, cy, g):
    """quadro bruto → tela: zoom z em volta de (cx, cy), girando g graus (endireita a cabeça)."""
    co, si = np.cos(np.radians(g)) / z, np.sin(np.radians(g)) / z
    return (co, -si, cx - co * W / 2 + si * H / 2, si, co, cy - si * W / 2 - co * H / 2)


def para_tela(z, cx, cy, x, y):
    return W / 2 + z * (x - cx), H / 2 + z * (y - cy)


# ---------------------------------------------------------------- desenho
def pop(u):
    return A1.pop(u)


def na_caixa(fr, p, t):
    k = p["k"]
    tp = tempo_pa(k)
    if t < tp or (k == 5 and p["j"] == 1) or FALAS[k].get("raiva") == p["j"]:
        return fr
    f = FALAS[k]
    im = Image.fromarray(fr).convert("RGBA")
    x, y, s = caixa(p, t)
    u = t - tp
    sc = pop(u)
    if "sai" in f:
        ts = p["t0"] + f["sai"] - p["a"]
        if t >= ts + 0.15:
            return fr
        if t >= ts:
            sc = 1 - ease((t - ts) / 0.15)
    if f["foto"]:
        cola(im, A1.poster(f["foto"], int(s)), x, y, rot=(-4, 3)[k % 2], sc=sc)
    else:
        cola(im, logo_card(int(s * 1.05)), x, y, sc=pop(u))
    return np.asarray(im.convert("RGB"))


@lru_cache(None)
def aspas(q):
    return A1.aspas_img(q)


def overlay(t):
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    if t >= T_FIM:
        tela_final(img, t - T_FIM)
        return img
    img.alpha_composite(logo_card(150), (W - 186, 46))
    p = ped(t)
    k = p["k"]
    f = FALAS[k]
    t_ini = next(x["t0"] for x in TL if x["k"] == k)
    z, cx, cy, _ = camera(p, t)
    qi = aspas(f["q"])
    if FALAS[k].get("raiva") == p["j"]:
        import math
        u = out_back(seg(t, p["t0"], p["t0"] + 0.2))
        pulsa = 1 + 0.12 * math.sin(t * 22)
        cola(img, emoji("💢", 160), 190, 430, rot=-10, sc=u * pulsa)
        cola(img, emoji("💢", 130), 890, 470, rot=12, sc=u * pulsa)
        cola(img, emoji("😡", 180), 880, 1500, rot=8, sc=u)
        return img
    if k == 5 and p["j"] == 1:
        lt = t - p["t0"]
        cola(img, A1.pilula("LINK NA BIO · @SUAVEZ_BG", 58, VERDE), W / 2, 1730, rot=-2,
             sc=pop(lt - (f["bio"] - p["a"])) if lt >= f["bio"] - p["a"] else 0)
        return img
    cola(img, qi, W / 2, 330, sc=out_back(seg(t - t_ini, 0.0, 0.18)))   # no alto: nunca bate na foto
    return img


def tela_final(img, lt):
    cola(img, logo_card(360), W / 2, 250, sc=out_back(seg(lt, 0.0, 0.4)))
    fotos = [f["foto"] for f in FALAS if f["foto"]]
    pos = [(W / 2 - 330, 610), (W / 2, 610), (W / 2 + 330, 610), (W / 2 - 165, 930), (W / 2 + 165, 930)]
    for k, (fo, (x, y)) in enumerate(zip(fotos, pos)):
        cola(img, A1.poster(fo, 270), x, y, rot=(-4, 3, -2, 4, -3)[k], sc=out_back(seg(lt, 0.1 + 0.07 * k, 0.4 + 0.07 * k)))
    v = ease(seg(lt, 0.6, 1.0))
    linhas = [("ALUGUE POR 5 OU 7 DIAS", "lilita", 70, AMARELO),
              ("RETIRE EM MAUÁ OU RECEBA EM CASA", "figtree", 44, BRANCO),
              ("LINK NA BIO · @SUAVEZ_BG", "lilita", 60, BRANCO)]
    for j, (txt, fn, s, cor) in enumerate(linhas):
        cola(img, texto(txt, fn, s, cor, MARROM, 6 if fn == "lilita" else 3, 5 if fn == "lilita" else 3, MARROM, entre=1.2),
             W / 2, 1250 + j * 130, alpha=v)


def raiva(fr, p, t):
    """tela vermelha tremendo (o mesmo efeito do tio Jair no coop_natal.py)."""
    if FALAS[p["k"]].get("raiva") != p["j"]:
        return fr
    u = ease(seg(t, p["t0"], p["t0"] + 0.15)) * (0.65 + 0.12 * np.sin(t * 18))
    f = fr.astype(np.float32)
    lum = f.mean(2, keepdims=True)
    red = np.concatenate([lum * 1.25 + 40, lum * 0.35, lum * 0.3], 2)
    fr = np.clip(f * (1 - u) + red * u, 0, 255).astype(np.uint8)
    rng = np.random.default_rng(int(t * FPS))
    dx, dy = rng.integers(-16, 17, 2)
    return np.roll(np.roll(fr, int(dx), 1), int(dy), 0)


# ---------------------------------------------------------------- vídeo
def ler(src, a, n):
    pr = subprocess.Popen([ffmpeg(), "-loglevel", "error", "-ss", f"{a:.3f}", "-i", os.path.join(BR, f"20261223_{src}.mp4"),
                           "-frames:v", str(n), "-vf", f"fps={FPS},scale={W}:{H},{A1.GRADE}", "-an", "-f", "rawvideo",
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


def ler_p(p):
    if p["vel"] == 1.0:
        yield from ler(p["src"], p["a"], p["n"])
        return
    fs = [f.astype(np.float32) for f in ler(p["src"], p["a"], nq(0, p["b"] - p["a"]) + 1)]
    for i in range(p["n"]):
        u = i * p["vel"]
        i0 = min(int(u), len(fs) - 1)
        i1 = min(i0 + 1, len(fs) - 1)
        w = u - int(u)
        yield ((1 - w) * fs[i0] + w * fs[i1]).astype(np.uint8)


def quadros():
    ultimo = None
    for p in TL:
        for i, fr in enumerate(ler_p(p)):
            t = p["t0"] + i / FPS
            fr = na_caixa(fr, p, t)
            af = afim(*camera(p, t))
            ultimo = np.asarray(Image.fromarray(fr).transform((W, H), Image.AFFINE, af, Image.BICUBIC))
            ultimo = raiva(ultimo, p, t)
            yield ultimo
    base = Image.fromarray(ultimo).filter(ImageFilter.GaussianBlur(20))
    fundo = np.asarray(Image.blend(base, Image.new("RGB", (W, H), PETROLEO), 0.78))
    for _ in range(round(FINAL * FPS) + 2):
        yield fundo


MUDO = {"111601": 3.12}          # "o link tá na bio": a voz começa em 3,15 s do bruto


def audio(path):
    import wave
    sr = 44100
    total = np.zeros(int(DUR * sr) + sr)
    for p in TL:
        lento = f",asetrate={round(44100 * p['vel'])},aresample=44100" if p["vel"] != 1.0 else ""
        r = subprocess.run([ffmpeg(), "-loglevel", "error", "-ss", f"{p['a']:.3f}", "-t", f"{(p['b'] - p['a']) if lento else p['n'] / FPS:.3f}", "-i",
                            os.path.join(BR, f"20261223_{p['src']}.mp4"), "-vn", "-ac", "1", "-ar", "44100", "-af", A1.VOZ + lento,
                            "-f", "s16le", "-"], capture_output=True)
        x = np.frombuffer(r.stdout, np.int16).astype(np.float64) / 32768
        x = x[:round(p["n"] / FPS * sr)].copy()
        f = int(0.012 * sr)
        x[:f] *= np.linspace(0, 1, f)
        x[-f:] *= np.linspace(1, 0, f)
        if p["src"] in MUDO:                     # respiração antes da 1ª palavra: silencia
            k = max(0, round((MUDO[p["src"]] - p["a"]) * sr))
            x[:k] = 0
            x[k:k + f] *= np.linspace(0, 1, len(x[k:k + f]))
        i0 = round(p["t0"] * sr)
        total[i0:i0 + len(x)] += x
    pa = A1.som_pa(sr)
    sfx = np.zeros_like(total)
    for k in range(len(FALAS)):
        tp = tempo_pa(k)
        i0 = round((tp - A1.PRE_PA) * sr)
        sfx[i0:i0 + len(pa)] += pa
        j0, j1 = round((tp - 0.02) * sr), round((tp + 0.25) * sr)
        total[j0:j1] *= 0.7
    total += 0.95 * np.percentile(np.abs(total), 99.9) * sfx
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
    pr = subprocess.Popen([ffmpeg(), "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                           "-framerate", str(FPS), "-i", "-", "-i", wav, "-c:v", "libx264", "-crf", "19", "-preset", "medium",
                           "-tune", "film", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags",
                           "+faststart", saida], stdin=subprocess.PIPE)
    for n, fr in enumerate(quadros()):
        t = n / FPS
        if t >= DUR:
            break
        im = Image.fromarray(fr).convert("RGBA")
        im.alpha_composite(overlay(t))
        pr.stdin.write(im.convert("RGB").tobytes())
    pr.stdin.close()
    pr.wait()
    print("ok", saida, os.path.getsize(saida) // 1024 ** 2, "MB", round(DUR, 1), "s", flush=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--frame", type=float, nargs="*")
    a = ap.parse_args()
    os.makedirs(OUT, exist_ok=True)
    rastros()
    if a.frame:
        ims = []
        print("duração", round(DUR, 2), "fim das falas", round(T_FIM, 2))
        for t in a.frame:
            if t >= T_FIM:
                im = Image.new("RGBA", (W, H), PETROLEO + (255,))
                im.alpha_composite(overlay(t))
                ims.append(im.convert("RGB"))
                continue
            p = ped(t)
            i = round((t - p["t0"]) * FPS)
            fr = next(iter(ler(p["src"], p["a"] + i * p["vel"] / FPS, 1)))
            fr = na_caixa(fr, p, t)
            af = afim(*camera(p, t))
            im = Image.fromarray(raiva(np.asarray(Image.fromarray(fr).transform((W, H), Image.AFFINE, af, Image.BICUBIC)), p, t)).convert("RGBA")
            im.alpha_composite(overlay(t))
            ims.append(im.convert("RGB"))
        folha(ims, os.path.join(OUT, "frames_aimas2.jpg"))
        return
    wav = os.path.join(OUT, "aimas2.wav")
    audio(wav)
    render(os.path.join(OUT, "aimas2.mp4"), wav)


if __name__ == "__main__":
    main()
