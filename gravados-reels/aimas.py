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
    ("AI, MAS JOGO DE TABULEIRO\nDEMORA DEMAIS!", "094520", 3.07, 5.15, 8.05, "telma", "TELMA", 1.0),
    ("AI, MAS É MUITO DIFÍCIL\nDE APRENDER!", "094520", 40.35, 42.98, 45.98, "hitster", "HITSTER", 1.07),
    ("AI, MAS JOGO DE TABULEIRO\nÉ COISA DE CRIANÇA!", "094520", 139.85, 141.97, 145.45, "dead-by-daylight-the-board-game",
     "DEAD BY DAYLIGHT", 1.0),
    ("AI, MAS LÁ EM CASA SÓ\nJOGA EM DUAS PESSOAS!", "094520", 178.03, 180.08, 184.05, "dracula-vs-van-helsing",
     "DRÁCULA VS VAN HELSING", 1.0),
    ("AI, MAS AQUI EM CASA\nÉ MUITA GENTE!", "094929", 33.38, 35.38, 38.85, "say-my-name", "SAY MY NAME", 1.07),
    ("AI, MAS JOGO DE TABULEIRO\nÉ MUITO CARO!", "094929", 87.35, 89.95, 95.9, None, None, 1.0),
]
# o que o Whisper (medium) errou: palavra → texto ("" = some)
CORRIGE = {"hitster": "Hitster", "delight": "Daylight", "dracula": "Drácula", "grille": "Girl", "r": "", ",99": "",
           "$12": "R$ 12,99", "99": ""}
FIX = {("094520", 5.22): "Telma", ("094520", 5.32): ""}      # "Até uma," = Telma
FINAL = 3.2
# "PÁ!" (tempo do bruto) além do começo da resposta: no "caro", o logo entra no "Sua Vez" e o preço no "R$"
PA_CARO = (91.7, 93.98)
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


def linha():
    tl, t = [], 0.0
    for k, (q, src, a, c, b, foto, nome, z) in enumerate(FALAS):
        n = nq(t, b - a)
        tl.append(dict(k=k, src=src, a=a, n=n, t0=t, tc=t + (c - a), t1=t + n / FPS, z=z))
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
        chave = f"{p['src']}_{p['a']:.2f}_{p['n']}"
        if chave not in cache:
            cache[chave] = _rosto_track(p["src"], p["a"], p["n"] / FPS + 0.2)
        pts = np.array(cache[chave])
        ts = np.arange(p["n"]) / FPS
        cols = [np.interp(ts, pts[:, 0], pts[:, c]) for c in (1, 2, 3)]
        # suaviza (~0,6 s) para a câmera não tremer
        k = 19
        ker = np.ones(k) / k
        cols = [np.convolve(np.pad(c, k // 2, mode="edge"), ker, mode="valid") for c in cols]
        out[p["k"]] = np.stack(cols, 1)
    os.makedirs(OUT, exist_ok=True)
    json.dump(cache, open(_CACHE, "w"))
    return out


def pas(p):
    """Instantes (tempo do vídeo) dos 'PÁ!' deste trecho."""
    q, src, a, c, b, foto, *_ = FALAS[p["k"]]
    if foto:
        return [p["tc"]]
    return [p["t0"] + (x - a) for x in PA_CARO]


def planos(p):
    """Planos do trecho: (início, fim, zoom de, zoom até, giro em graus, rosto em y). Cortes secos entre eles."""
    k, t0, tc, t1 = p["k"], p["t0"], p["tc"], p["t1"]
    sg = 1 if k % 2 == 0 else -1
    d = t1 - tc
    a, b = tc + 0.42 * d, tc + 0.72 * d
    return [
        (t0, tc, 1.10, 1.30, -1.8 * sg, 520),          # reclamação: aproxima devagar, meio torto
        (tc, a, 1.55, 1.66, 1.2 * sg, 420),            # resposta: punch-in (com o PÁ)
        (a, b, 1.85, 1.97, -2.2 * sg, 520),            # close no rosto
        (b, t1 + 1, 1.50, 1.40, 0.6 * sg, 430),        # abre um pouco
    ]


def camera(p, t):
    """(zoom, giro, centro x, centro y, rosto x, rosto y, largura do rosto) do quadro bruto."""
    i = min(p["n"] - 1, max(0, round((t - p["t0"]) * FPS)))
    fx, fy, fw = rastros()[p["k"]][i]
    for (pa_, pb, z0, z1, g, yalvo) in planos(p):
        if pa_ <= t < pb:
            u = ease(min(1.0, (t - pa_) / max(0.3, pb - pa_)))
            z = z0 + (z1 - z0) * u
            break
    dx = dy = 0.0
    for tp in pas(p):
        u = t - tp
        if 0 <= u < 0.22:            # tranco do PÁ: zoom que volta + tremidinha
            e = np.exp(-u / 0.06)
            z *= 1 + 0.05 * e
            dx += 14 * e * np.sin(u * 140)
            dy += 9 * e * np.cos(u * 170)
    zc = z * (1 + 1.25 * abs(np.sin(np.radians(g))))   # margem para o giro não mostrar borda
    cw, ch = W / zc, H / zc
    cx = min(max(fx + dx, cw / 2), W - cw / 2)
    cy = min(max(fy + (H / 2 - yalvo) / z + dy, ch / 2), H - ch / 2)
    return z, g, cx, cy, fx, fy, fw


def mao(p):
    """Onde entra o pôster (coordenadas da tela): na altura das mãos, na frente do corpo."""
    t = p["tc"]
    z, g, cx, cy, fx, fy, fw = camera(p, t + 0.3)
    hx, hy = fx, fy + 2.75 * fw
    X = min(max(W / 2 + (hx - cx) * z, 400), W - 400)
    Y = min(max(H / 2 + (hy - cy) * z, 1190), 1230)
    return X, Y


def rosto_tela(p, t):
    """y do rosto e do queixo na tela (sentado, o rosto fica baixo)."""
    z, g, cx, cy, fx, fy, fw = camera(p, t)
    sy = H / 2 + (fy - cy) * z
    return sy, sy + 0.62 * fw * z, sy - 0.9 * fw * z


def overlay(t):
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    if t >= T_FIM:
        tela_final(img, t - T_FIM)
        return img
    img.alpha_composite(logo_card(150), (W - 186, 46))
    p = next(x for x in TL if x["t0"] <= t < x["t1"] + 1e-6)
    q, src, a, c, b, foto, nome, z = FALAS[p["k"]]
    lt = t - p["t0"]
    # a reclamação fica escrita entre aspas o trecho todo (como na referência)
    sy, queixo, topo = rosto_tela(p, t)
    ya = Y_ASPAS if sy < 640 else max(330, topo - 110)       # sentado: a frase vai pra cima da cabeça
    cola(img, aspas_img(q), W / 2, ya, sc=out_back(seg(lt, 0.0, 0.18)))
    X, Y = mao(p)
    tps = pas(p)
    if foto:
        if t >= tps[0]:
            u = t - tps[0]
            sc = 1.35 - 0.35 * ease(min(1, u / 0.1)) if u < 0.1 else 1 + 0.04 * np.exp(-(u - 0.1) / 0.05) * np.cos((u - 0.1) * 60)
            r = (-4, 3)[p["k"] % 2]
            cola(img, poster(foto, 430), X, Y, rot=r, sc=sc)
            cola(img, pilula(nome, 56, (VERM, PETROLEO, LARANJA)[p["k"] % 3]), X, Y + 265, rot=-r / 2, sc=sc)
    else:
        for n_, tp in enumerate(tps):
            if t >= tp:
                u = t - tp
                sc = 1.35 - 0.35 * ease(min(1, u / 0.1)) if u < 0.1 else 1 + 0.04 * np.exp(-(u - 0.1) / 0.05) * np.cos((u - 0.1) * 60)
                if n_ == 0:
                    cola(img, logo_card(380), X, Y - 40, sc=sc)
                else:
                    cola(img, pilula("ALUGUE A PARTIR DE R$ 12,99", 56, VERDE), W / 2, Y + 190, rot=-2, sc=sc)
    if t >= p["tc"]:
        legenda(img, p, t)
    return img


@lru_cache(None)
def aspas_img(q):
    txt = "“" + q.replace("\n", " ").capitalize() + "”"
    # quebra em 2 linhas equilibradas
    pal = txt.split()
    melhor = min(range(1, len(pal)), key=lambda k: abs(len(" ".join(pal[:k])) - len(" ".join(pal[k:]))))
    txt = " ".join(pal[:melhor]) + "\n" + " ".join(pal[melhor:])
    return texto(txt, "lilita", 70, AMARELO, MARROM, 7, 0, MARROM, entre=1.0)


VERDE = (46, 160, 90)


def tela_final(img, lt):
    cola(img, logo_card(380), W / 2, 260, sc=out_back(seg(lt, 0.0, 0.4)))
    fotos = [f for f in (x[5] for x in FALAS) if f]
    for k, f in enumerate(fotos):
        fila = 3 if k < 3 else len(fotos) - 3
        x = W / 2 + ((k % 3) - (fila - 1) / 2) * 310
        y = 700 + (k // 3) * 330
        cola(img, poster(f, 270), x, y, rot=(-4, 3, -2, 4, -3, 2)[k], sc=out_back(seg(lt, 0.1 + 0.07 * k, 0.4 + 0.07 * k)))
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


def quadros():
    ultimo = None
    for p in TL:
        for i, fr in enumerate(ler(p["src"], p["a"], p["n"])):
            t = p["t0"] + i / FPS
            z, g, cx, cy, *_ = camera(p, t)
            zc = z * (1 + 1.25 * abs(np.sin(np.radians(g))))
            co, si = np.cos(np.radians(g)) / zc, np.sin(np.radians(g)) / zc
            af = (co, -si, cx - co * W / 2 + si * H / 2, si, co, cy - si * W / 2 - co * H / 2)
            im = Image.fromarray(fr).transform((W, H), Image.AFFINE, af, Image.BICUBIC)
            ultimo = np.asarray(im)
            yield ultimo
    base = Image.fromarray(ultimo).filter(ImageFilter.GaussianBlur(20))
    fundo = np.asarray(Image.blend(base, Image.new("RGB", (W, H), PETROLEO), 0.78))
    for _ in range(round(FINAL * FPS) + 2):
        yield fundo


def som_pa(sr=44100):
    """'PÁ!': estalo de palma/tapa (ruído filtrado curtinho) + pancada grave."""
    rng = np.random.default_rng(7)
    n = int(0.22 * sr)
    t = np.arange(n) / sr
    ru = rng.standard_normal(n)
    ru = np.convolve(ru, [1, -0.85], mode="same")           # mais agudo
    estalo = ru * np.exp(-t / 0.018)
    grave = np.sin(2 * np.pi * (95 - 40 * t) * t) * np.exp(-t / 0.06)
    x = 0.55 * estalo / np.abs(estalo).max() + 0.6 * grave
    return x / np.abs(x).max()


# ---------------------------------------------------------------- áudio
def audio(path):
    sr = 44100
    total = np.zeros(int(DUR * sr) + sr)
    for p in TL:
        q, src, a, c, b, *_ = FALAS[p["k"]]
        r = subprocess.run([ffmpeg(), "-loglevel", "error", "-ss", f"{a:.3f}", "-t", f"{p['n'] / FPS:.3f}", "-i",
                            os.path.join(BR, src + ".mp4"), "-vn", "-ac", "1", "-ar", "44100", "-af", VOZ, "-f", "s16le", "-"],
                           capture_output=True)
        x = np.frombuffer(r.stdout, np.int16).astype(np.float64) / 32768
        f = int(0.015 * sr)
        x[:f] *= np.linspace(0, 1, f)
        x[-f:] *= np.linspace(1, 0, f)
        i0 = round(p["t0"] * sr)
        total[i0:i0 + len(x)] += x
    pa = som_pa(sr)
    for p in TL:
        for tp in pas(p):
            i0 = round(tp * sr)
            total[i0:i0 + len(pa)] += 0.5 * pa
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
