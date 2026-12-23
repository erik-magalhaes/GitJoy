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
from aimas import W, H, FPS, ease, seg, out_back, logo_card, cola, folha, ffmpeg, texto  # noqa: E402

BR = os.path.join(ROOT, "brutos", "dez23")
OUT = os.path.join(ROOT, "out")
MARROM, PETROLEO, AMARELO, BRANCO, VERDE = A1.MARROM, A1.PETROLEO, A1.AMARELO, A1.BRANCO, A1.VERDE
ROSTO = A1.ROSTO

# texto da reclamação, pedaços [(arquivo, ini, fim)], instante (bruto, no pedaço da resposta) do nome = PÁ, foto, zoom
FALAS = [
    dict(q="AI, MAS JOGO DE TABULEIRO É MUITO PARADO!", p=[("111655", 7.18, 9.08), ("111655", 17.40, 22.15)],
         pa=17.45, foto="throw-throw-burrito", sai=20.90, aberto=20.70),      # 21,0–22,1: joga o burrito na câmera
    dict(q="AI, MAS EU SEMPRE PERCO!", p=[("111013", 115.98, 117.84), ("111013", 120.47, 124.52)],
         pa=120.50, foto="marvel-united"),
    dict(q="AI, MAS AQUI EM CASA É SÓ EU E O MOZÃO!", p=[("111013", 42.88, 45.18), ("111013", 53.83, 59.58)],
         pa=53.85, foto="dracula-vs-van-helsing"),
    dict(q="MAS TODO JOGO DE TABULEIRO É IGUAL WAR E BANCO IMOBILIÁRIO!", p=[("111320", 41.68, 44.68),
                                                                         ("111320", 50.53, 54.33)],
         pa=50.55, foto="unicorn-fever"),
    dict(q="AI, MAS AS PESSOAS NÃO TÊM PACIÊNCIA PRA APRENDER REGRA!", p=[("111458", 9.57, 12.10), ("111458", 15.07, 17.72)],
         pa=15.08, foto="trio"),
    dict(q="AI, MAS EU NÃO TENHO ONDE GUARDAR TANTO JOGO!", p=[("111530", 19.45, 24.50), ("111601", 3.12, 4.15)],
         pa=22.30, foto=None, bio=3.15),
]
FINAL = 3.4
JANELA = (30, 935, 1800)        # esquerda, direita e pé da área que pode aparecer (o resto é bagunça)


def nq(t0, d):
    return round((t0 + d) * FPS) - round(t0 * FPS)


def linha():
    """Cada pedaço vira um plano: (fala, pedaço, arquivo, ini bruto, quadros, t0 no vídeo)."""
    tl, t = [], 0.0
    for k, f in enumerate(FALAS):
        for j, (src, a, b) in enumerate(f["p"]):
            n = nq(t, b - a)
            tl.append(dict(k=k, j=j, src=src, a=a, b=b, n=n, t0=t, t1=t + n / FPS))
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
        ts = np.arange(p["n"]) / FPS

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


# ---------------------------------------------------------------- câmera
def planos(p):
    """planos do pedaço: (início, fim, zoom de, até, alvo do rosto na tela). Muda de plano no PÁ e no meio da fala."""
    k, t0, t1 = p["k"], p["t0"], p["t1"]
    close = k % 2 == 1
    if p["j"] == 0 and not (k == 5):
        return [(t0, t1, 1.62 if close else 1.30, (1.70 if close else 1.38), 620)]
    tp = tempo_pa(k)
    if k == 5 and p["j"] == 1:                  # "o link tá na bio": bem perto e aproximando
        return [(t0, t1, 1.55, 1.85, 640)]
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


def camera(p, t):
    pl = planos(p)
    sh = next((x for x in pl if x[0] <= t < x[1]), pl[-1])
    a, b, z0, z1, yalvo = sh
    u = ease(min(1.0, max(0.0, (t - a) / max(0.3, b - a))))
    z = z0 + (z1 - z0) * u
    # rosto médio do plano (câmera parada no plano, sem seguir cada mexida)
    face, _ = rastros()[idx(p)]
    i0 = max(0, min(p["n"] - 1, round((a - p["t0"]) * FPS)))
    i1 = max(i0 + 1, min(p["n"], round((b - p["t0"]) * FPS)))
    mx, my = face[i0:i1, 0].mean(), face[i0:i1, 1].mean()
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
    return z, cx, cy


def para_tela(z, cx, cy, x, y):
    return W / 2 + z * (x - cx), H / 2 + z * (y - cy)


# ---------------------------------------------------------------- desenho
def pop(u):
    return A1.pop(u)


def na_caixa(fr, p, t):
    k = p["k"]
    tp = tempo_pa(k)
    if t < tp or (k == 5 and p["j"] == 1):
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
    z, cx, cy = camera(p, t)
    qi = aspas(f["q"])
    if k == 5 and p["j"] == 1:
        lt = t - p["t0"]
        cola(img, A1.pilula("LINK NA BIO · @SUAVEZ_BG", 58, VERDE), W / 2, 1460, rot=-2,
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


def quadros():
    ultimo = None
    for p in TL:
        for i, fr in enumerate(ler(p["src"], p["a"], p["n"])):
            t = p["t0"] + i / FPS
            fr = na_caixa(fr, p, t)
            z, cx, cy = camera(p, t)
            af = (1 / z, 0, cx - W / (2 * z), 0, 1 / z, cy - H / (2 * z))
            ultimo = np.asarray(Image.fromarray(fr).transform((W, H), Image.AFFINE, af, Image.BICUBIC))
            yield ultimo
    base = Image.fromarray(ultimo).filter(ImageFilter.GaussianBlur(20))
    fundo = np.asarray(Image.blend(base, Image.new("RGB", (W, H), PETROLEO), 0.78))
    for _ in range(round(FINAL * FPS) + 2):
        yield fundo


def audio(path):
    import wave
    sr = 44100
    total = np.zeros(int(DUR * sr) + sr)
    for p in TL:
        r = subprocess.run([ffmpeg(), "-loglevel", "error", "-ss", f"{p['a']:.3f}", "-t", f"{p['n'] / FPS:.3f}", "-i",
                            os.path.join(BR, f"20261223_{p['src']}.mp4"), "-vn", "-ac", "1", "-ar", "44100", "-af", A1.VOZ,
                            "-f", "s16le", "-"], capture_output=True)
        x = np.frombuffer(r.stdout, np.int16).astype(np.float64) / 32768
        x = x[:round(p["n"] / FPS * sr)].copy()
        f = int(0.012 * sr)
        x[:f] *= np.linspace(0, 1, f)
        x[-f:] *= np.linspace(1, 0, f)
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
            fr = next(iter(ler(p["src"], p["a"] + i / FPS, 1)))
            fr = na_caixa(fr, p, t)
            z, cx, cy = camera(p, t)
            af = (1 / z, 0, cx - W / (2 * z), 0, 1 / z, cy - H / (2 * z))
            im = Image.fromarray(fr).transform((W, H), Image.AFFINE, af, Image.BICUBIC).convert("RGBA")
            im.alpha_composite(overlay(t))
            ims.append(im.convert("RGB"))
        folha(ims, os.path.join(OUT, "frames_aimas2.jpg"))
        return
    wav = os.path.join(OUT, "aimas2.wav")
    audio(wav)
    render(os.path.join(OUT, "aimas2.mp4"), wav)


if __name__ == "__main__":
    main()
