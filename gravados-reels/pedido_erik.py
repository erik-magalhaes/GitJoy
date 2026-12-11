#!/usr/bin/env python3
"""Reels "VAMOS SEPARAR UM PEDIDO COMIGO" (Erik, 11/dez/2026), na linha do pedidos.py (Jéssica, 19/out).
Brutos em brutos/dez11/ (fora do git; câmera da FRENTE = espelhado → hflip em tudo):
  061047 = ele na mesa ("Vamos separar um pedido comigo" e depois olhando o computador = o pedido chegando)
  061245 = pegando Hitster Lado B, King of Tokyo Duel, Clank! Catacombs e UNO Flip! nas estantes
  061405 = pondo tudo na sacola
Valores de 7 dias = site novo (suavez.rejoy.com.br) em 11/dez; preço de loja do Clank = loja oficial Galápagos.

    python3 pedido_erik.py --frame 1 5 12 30    # out/frames_pedido_erik.jpg
    python3 pedido_erik.py                      # out/pedido_erik.mp4
"""
import argparse
import json
import os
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
import som  # noqa: E402
from base import texto  # noqa: E402

BR = os.path.join(ROOT, "brutos", "dez11")
A = os.path.join(ROOT, "assets", "pedido")
OUT = os.path.join(ROOT, "out")
MARROM, PETROLEO, LARANJA, AMARELO, BRANCO = (63, 36, 18), (28, 124, 150), (244, 136, 37), (255, 199, 31), (250, 250, 250)
VERDE, ROSA, VERM = (46, 160, 90), (219, 39, 119), (206, 38, 44)
GRADE = "hflip,hqdn3d=1.5:1.5:3:3,unsharp=5:5:0.35:5:5:0.0,eq=contrast=1.02:saturation=1.03"
VOZ = "highpass=f=80,afftdn=nr=8:nf=-48,equalizer=f=250:t=q:w=1.2:g=-2,equalizer=f=3200:t=q:w=1.4:g=1.5"
INTRO = ("061047", 0.0, 2.35)            # "Vamos separar um pedido comigo" (só o ÁUDIO: ele colado na câmera)
INTRO_IMG = 3.0                          # imagem do gancho = ele sentado, de longe (pedido dele: sem close no rosto)
CHEGOU = ("061047", 5.4, 11.4, 2.5)       # ele no computador: o pedido chegando
CAM = "061245"
# (nome, arquivo, ficha, 7 dias, procura a→b, mostra b→c)
JOGOS = [
    ("Hitster Lado B", "hitster_lado_b", "2 a 10 jogadores · 30 min · 16+", 29.99, 1.2, 4.4, 7.0),
    ("King of Tokyo Duel", "king_of_tokyo_duel", "2 jogadores · 20 min · 8+", 29.99, 7.5, 11.3, 12.45),
    ("Clank! Catacombs", "clank_catacombs", "2 a 4 jogadores · 90 min · 13+", 44.99, 14.3, 20.3, 24.3),
    ("UNO Flip!", "uno_flip", "2 a 10 jogadores · 30 min · 7+", 14.99, 32.3, 37.4, 39.3),
]
VEL = {"procura": 4.0, "mostra": 1.15}
SACOLA = ("061405", 1.3, 18.3, 2.0)
TOTAL, COMENTA, FINAL = 4.6, 3.0, 4.0
LOJA_CLANK = "R$ 499,99"


def brl(v):
    return "R$ " + f"{v:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")


def nq(t0, d):
    return round((t0 + d) * FPS) - round(t0 * FPS)


def linha():
    tl, t, mk = [], 0.0, {"jogos": []}
    n = nq(t, INTRO[2] - INTRO[1])
    tl.append(dict(src=INTRO[0], a=INTRO_IMG, vel=1.0, n=n))
    t += n / FPS
    mk["chegou"] = t
    n = nq(t, (CHEGOU[2] - CHEGOU[1]) / CHEGOU[3])
    tl.append(dict(src=CHEGOU[0], a=CHEGOU[1], vel=CHEGOU[3], n=n))
    t += n / FPS
    mk["cam"] = t
    for nome, arq, fi, preco, a, b, c in JOGOS:
        j = {"nome": nome, "arq": arq, "ficha": fi, "preco": preco}
        for tipo, x, y in (("procura", a, b), ("mostra", b, c)):
            n = nq(t, (y - x) / VEL[tipo])
            tl.append(dict(src=CAM, a=x, vel=VEL[tipo], n=n))
            j[tipo] = t
            t += n / FPS
        j["pronto"] = t
        mk["jogos"].append(j)
    mk["sacola"] = t
    n = nq(t, (SACOLA[2] - SACOLA[1]) / SACOLA[3])
    tl.append(dict(src=SACOLA[0], a=SACOLA[1], vel=SACOLA[3], n=n))
    t += n / FPS
    mk["total"] = t
    mk["comenta"] = t + TOTAL
    mk["final"] = t + TOTAL + COMENTA
    return tl, mk, mk["final"] + FINAL


TL, M, DUR = linha()
SOMA = sum(j[3] for j in JOGOS)


# ---------------------------------------------------------------- peças gráficas
def titulo(txt, s, cor=BRANCO, entre=1.05):
    return texto(txt, "lilita", s, cor, MARROM, max(6, s // 11), max(5, s // 13), MARROM, entre=entre)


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
def caixa(arq, h):
    im = Image.open(os.path.join(A, arq + ".png")).convert("RGBA")
    im = im.crop(im.getbbox())
    s = h / im.height
    if im.width * s > h * 1.05:
        s = h * 1.05 / im.width
    im = im.resize((int(im.width * s), int(im.height * s)), Image.LANCZOS)
    o = max(6, int(im.height * 0.04))
    out = Image.new("RGBA", (im.width + o, im.height + o), (0, 0, 0, 0))
    sh = Image.new("RGBA", im.size, MARROM + (255,))
    sh.putalpha(im.getchannel("A").point(lambda v: int(v * 0.85)))
    out.alpha_composite(sh, (o, o))
    out.alpha_composite(im)
    return out


@lru_cache(None)
def cartao_jogo(k):
    """Cartão: caixa oficial + nome + ficha do site + preço de 7 dias."""
    j = M["jogos"][k]
    cx = caixa(j["arq"], 230)
    t1 = texto(j["nome"].upper(), "lilita", 64, MARROM)
    t2 = texto(j["ficha"], "figtree", 36, PETROLEO)
    t3 = pilula(f"7 dias: {brl(j['preco'])}", 46, AMARELO, MARROM)
    tw = max(t1.width, t2.width, t3.width)
    w = cx.width + tw + 90
    h = max(cx.height, t1.height + t2.height + t3.height + 10) + 40
    im = Image.new("RGBA", (w + 12, h + 12), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((12, 12, w + 11, h + 11), radius=34, fill=MARROM)
    d.rounded_rectangle((0, 0, w, h), radius=34, fill=BRANCO, outline=MARROM, width=7)
    im.alpha_composite(cx, (24, (h - cx.height) // 2))
    x = cx.width + 50
    y = (h - (t1.height + t2.height + t3.height - 10)) // 2
    im.alpha_composite(t1, (x, y))
    im.alpha_composite(t2, (x + 2, y + t1.height - 12))
    im.alpha_composite(t3, (x, y + t1.height + t2.height - 6))
    return im


def check(d, x, y, s, cor):
    d.line([(x, y + s * 0.5), (x + s * 0.38, y + s * 0.88), (x + s, y + s * 0.05)], fill=cor, width=max(4, int(s / 5)),
           joint="curve")


def lista(img, t):
    """Comanda do pedido no canto: os 4 jogos (? até aparecer), ✓ quando ele pega."""
    if t < M["cam"] or t >= M["total"] + 0.3:
        return
    w, h, top = 560, 374, 40
    im = Image.new("RGBA", (w + 12, h + top + 12), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((12, top + 12, w + 11, top + h + 11), radius=30, fill=MARROM)
    d.rounded_rectangle((0, top, w, top + h), radius=30, fill=BRANCO, outline=MARROM, width=6)
    cola(im, pilula("PEDIDO DE HOJE", 44, LARANJA), w / 2, top + 4)
    for k, j in enumerate(M["jogos"]):
        y = top + 66 + k * 74
        feito = t >= j["pronto"]
        visto = t >= j["mostra"] + 0.3
        d.rounded_rectangle((22, y, 70, y + 48), radius=10, fill=VERDE if feito else BRANCO, outline=MARROM, width=5)
        if feito:
            u = ease(seg(t, j["pronto"], j["pronto"] + 0.25))
            if u > 0.05:
                check(d, 30, y + 6, 34 * u + 0.1, BRANCO)
        nome = j["nome"] if visto else "?"
        tx = texto(nome, "figtree", 40, MARROM if visto else (170, 150, 135))
        im.alpha_composite(tx, (84, int(y + 24 - tx.height / 2)))
    ent = out_back(seg(t, M["cam"], M["cam"] + 0.35))
    sai = ease(seg(t, M["total"] - 0.1, M["total"] + 0.3))
    cola(img, im, 34 + im.width / 2, 120 + im.height / 2 - 600 * sai, rot=-2, sc=ent)


def notificacao(img, t):
    """Pedido chegando (ele no computador): card de notificação descendo."""
    lt = t - M["chegou"]
    w, h = 900, 190
    im = Image.new("RGBA", (w + 12, h + 12), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((12, 12, w + 11, h + 11), radius=36, fill=MARROM)
    d.rounded_rectangle((0, 0, w, h), radius=36, fill=BRANCO, outline=MARROM, width=6)
    lg = logo_card(130)
    im.alpha_composite(lg, (24, (h - lg.height) // 2))
    im.alpha_composite(texto("NOVO PEDIDO!", "lilita", 62, LARANJA), (190, 26))
    im.alpha_composite(texto("4 jogos · 7 dias de jogo", "figtree", 36, MARROM), (192, 106))
    u = out_back(seg(lt, 0.2, 0.55))
    cola(img, im, W / 2, 230 + 400 * 0 - 260 * (1 - u), sc=1.0, alpha=min(1, u * 1.5))


def overlay(t):
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    if t >= M["final"]:
        tela_final(img, t - M["final"])
        return img
    if t < M["total"]:
        img.alpha_composite(logo_card(150), (W - 186, 46))
    if t < M["chegou"]:
        cola(img, titulo("VAMOS SEPARAR\nUM PEDIDO COMIGO?", 96), W / 2, 1440, rot=-2, sc=out_back(seg(t, 0.15, 0.5)))
        return img
    if t < M["cam"]:
        notificacao(img, t)
        return img
    lista(img, t)
    for k, j in enumerate(M["jogos"]):
        if j["mostra"] + 0.3 <= t < j["pronto"] + 0.25:
            u = out_back(seg(t, j["mostra"] + 0.3, j["mostra"] + 0.6)) * (1 - ease(seg(t, j["pronto"] - 0.05, j["pronto"] + 0.25)))
            cola(img, cartao_jogo(k), W / 2, 1450, rot=-2 if k % 2 else 2, sc=u)
    if M["sacola"] <= t < M["total"]:
        lt = t - M["sacola"]
        cola(img, titulo("TUDO NA SACOLA!", 100, AMARELO), W / 2, 1500, rot=-3, sc=out_back(seg(lt, 0.4, 0.8)))
    if M["total"] <= t < M["comenta"]:
        total(img, t - M["total"])
    if M["comenta"] <= t < M["final"]:
        lt = t - M["comenta"]
        cola(img, titulo("QUE JOGO VOCÊ\nCOLOCARIA NESSE\nPEDIDO?", 100), W / 2, 820, rot=-2, sc=out_back(seg(lt, 0.0, 0.4)))
        cola(img, pilula("Comenta aqui!", 72, ROSA), W / 2, 1130, rot=3, sc=out_back(seg(lt, 0.35, 0.7)))
    return img


def total(img, lt):
    """Cupom do pedido: os 3 jogos com o preço de 7 dias e o total."""
    w, h = 900, 880
    im = Image.new("RGBA", (w + 14, h + 14), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((14, 14, w + 13, h + 13), radius=36, fill=MARROM)
    d.rounded_rectangle((0, 0, w, h), radius=36, fill=(255, 250, 238), outline=MARROM, width=7)
    d.rounded_rectangle((0, 0, w, 120), radius=36, fill=LARANJA, outline=MARROM, width=7)
    d.rectangle((7, 80, w - 7, 117), fill=LARANJA)
    d.line((0, 120, w, 120), fill=MARROM, width=7)
    tt = texto("PEDIDO PRONTO!", "lilita", 70, BRANCO, MARROM, 5, 4, MARROM)
    im.alpha_composite(tt, ((w - tt.width) // 2, 14))
    for k, j in enumerate(M["jogos"]):
        y = 160 + k * 120
        v = ease(seg(lt, 0.3 + 0.25 * k, 0.55 + 0.25 * k))
        if v <= 0:
            continue
        cx = caixa(j["arq"], 96)
        im.alpha_composite(cx, (40, y))
        n = texto(j["nome"], "lilita", 50, MARROM)
        im.alpha_composite(n, (40 + 120, int(y + 48 - n.height / 2)))
        p = texto(brl(j["preco"]), "lilita", 50, PETROLEO)
        im.alpha_composite(p, (w - 40 - p.width, int(y + 48 - p.height / 2)))
    if lt > 1.4:
        for x in range(40, w - 40, 26):
            d.line((x, 655, x + 14, 655), fill=MARROM, width=4)
        t1 = texto("TOTAL · 7 DIAS", "lilita", 58, MARROM)
        t2 = texto(brl(SOMA), "lilita", 84, VERDE, MARROM, 5, 4, MARROM)
        im.alpha_composite(t1, (40, 690))
        im.alpha_composite(t2, (w - 40 - t2.width, 672))
        n = texto(f"Só o Clank! Catacombs custa {LOJA_CLANK} na loja 😱".replace(" 😱", ""), "figtree", 34, MARROM)
        im.alpha_composite(n, ((w - n.width) // 2, 800))
    cola(img, im, W / 2, 860, rot=-1.5, sc=out_back(seg(lt, 0.0, 0.35)))


def tela_final(img, lt):
    cola(img, logo_card(380), W / 2, 250, sc=out_back(seg(lt, 0.0, 0.4)))
    for k, j in enumerate(M["jogos"]):
        cola(img, caixa(j["arq"], 300), 160 + k * 253, 680, rot=(-5, 3, -2, 5)[k], sc=out_back(seg(lt, 0.12 + 0.08 * k, 0.45 + 0.08 * k)))
    v = ease(seg(lt, 0.6, 1.0))
    linhas = [("ALUGUE POR 5 OU 7 DIAS", "lilita", 74, AMARELO),
              ("RETIRE EM MAUÁ OU RECEBA EM CASA", "figtree", 46, BRANCO),
              ("LINK NA BIO · @SUAVEZ_BG", "lilita", 62, BRANCO)]
    for j, (txt, f, s, cor) in enumerate(linhas):
        cola(img, texto(txt, f, s, cor, MARROM, 6 if f == "lilita" else 3, 5 if f == "lilita" else 3, MARROM, entre=1.2),
             W / 2, 1120 + j * 140, alpha=v)


# ---------------------------------------------------------------- vídeo
def ler(src, a, n, vel):
    p = subprocess.Popen([ffmpeg(), "-loglevel", "error", "-ss", f"{a:.3f}", "-i", os.path.join(BR, src + ".mp4"),
                          "-frames:v", str(n), "-vf", f"setpts=PTS/{vel},fps={FPS},scale={W}:{H},{GRADE}", "-an", "-f",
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
        for fr in ler(p["src"], p["a"], p["n"], p["vel"]):
            ultimo = fr
            yield fr
    base = Image.fromarray(ultimo).filter(ImageFilter.GaussianBlur(20))
    meio = np.asarray(Image.blend(base, Image.new("RGB", (W, H), PETROLEO), 0.45))
    for _ in range(round((TOTAL + COMENTA) * FPS)):
        yield meio
    fundo = np.asarray(Image.blend(base, Image.new("RGB", (W, H), PETROLEO), 0.78))
    for _ in range(round(FINAL * FPS) + 2):
        yield fundo


# ---------------------------------------------------------------- áudio
def cues():
    c = [(0.15, "pop", 0.5), (M["chegou"] + 0.2, "ding", 0.6), (M["cam"], "whoosh", 0.45)]
    for j in M["jogos"]:
        c += [(j["procura"], "whoosh", 0.35), (j["mostra"] + 0.3, "pop", 0.5), (j["pronto"], "ding", 0.55)]
    c += [(M["sacola"] + 0.4, "pop", 0.5), (M["total"], "whoosh", 0.4)]
    c += [(M["total"] + 0.3 + 0.25 * k, "pop", 0.45) for k in range(4)]
    c += [(M["total"] + 1.4, "chime", 0.55), (M["comenta"], "whoosh", 0.4), (M["comenta"] + 0.35, "pop", 0.5),
          (M["final"], "whoosh", 0.4), (M["final"] + 0.5, "chime", 0.5)]
    return c


def audio(path):
    sr = 44100
    src, a, b = INTRO
    r = subprocess.run([ffmpeg(), "-loglevel", "error", "-ss", f"{a:.3f}", "-t", f"{b - a:.3f}", "-i", os.path.join(BR, src + ".mp4"),
                        "-vn", "-ac", "1", "-ar", "44100", "-af", VOZ, "-f", "s16le", "-"], capture_output=True)
    x = np.frombuffer(r.stdout, np.int16).astype(np.float64) / 32768
    q = int(0.03 * sr)
    e = np.sqrt(np.convolve(x ** 2, np.ones(q) / q, "same"))
    x = x * 10 ** (-20 / 20) / (np.sqrt((x[e > e.max() * 0.12] ** 2).mean()) + 1e-9)
    f = int(0.02 * sr)
    # respiração antes do "Vamos" (0,15–0,57 s do bruto): silêncio + subida de 30 ms até a voz (0,58 s)
    c0, c1 = int((0.55 - a) * sr), int((0.58 - a) * sr)
    x[:c0] = 0
    x[c0:c1] *= np.linspace(0, 1, c1 - c0)
    x[-f:] *= np.linspace(1, 0, f)
    vp = os.path.join(OUT, "pedido_erik_voz.wav")
    with wave.open(vp, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(sr)
        w.writeframes((np.clip(x, -1, 1) * 32767).astype(np.int16).tobytes())
    # 11/dez, ele: "tira essas musiquinhas, deixa sem música" → só a voz do gancho (sem trilha e sem efeitos)
    som.build(path, DUR, (), musica=None, voz=[(vp, 0.0)], fx_ganho=0.0, duck=0.6, musica_ganho=0.0, satura=False)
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
    print(f"duração {DUR:.1f} s", {k: round(v, 1) for k, v in M.items() if k != "jogos"})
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
        folha([ims[k] for k in sorted(ims)], os.path.join(OUT, "frames_pedido_erik.jpg"))
        return
    wav = os.path.join(OUT, "pedido_erik.wav")
    audio(wav)
    render(os.path.join(OUT, "pedido_erik.mp4"), wav)


if __name__ == "__main__":
    main()
