#!/usr/bin/env python3
"""5, 4, 3, 2, 1 de NATAL com a Jéssica e a Lila no colo (gravado em 19/dez/2026; o Erik pergunta fora da câmera).

Brutos (fora do git) em artsociety-reels/brutos/dez19/: 161629 (o 5), 161721 (1ª tentativa do 4, não usada) e 161748
(do 4 ao 1). A caixa do Art Society na mesa aparece de cabeça para baixo (virada pra ela), NÃO espelhada: sem hflip.
Palavras (Whisper medium) em <bruto>_chunks.json.

Edição (pedido dele: "bem dinâmico e dar uma limpada no áudio"): pausas cortadas, fala a 1,1x, corte seco alternando
aberto / punch-in, voz limpa com o RNNoise (arnndn) + afftdn (carro, Lila de fundo). Quando a Lila liga a bicicletinha
com música (depois do Santorini), o trecho fica em PRETO E BRANCO com "erro de gravação" (ideia dele) e o som dela fica
(sem o RNNoise, que comeria a música). Cada número entra numa bolinha de Natal; as caixas oficiais caem numa fileira
embaixo quando ela fala o nome. SEM música e SEM efeitos.

    python3 natal54321.py --texto
    python3 natal54321.py --frame 1 10 40      # out/frames_natal54321.jpg
    python3 natal54321.py                      # out/natal54321.mp4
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
from motor import W, H, FPS, ease, seg, out_back, logo_card, cola, folha, ffmpeg, emoji  # noqa: E402
from base import texto  # noqa: E402

BR = os.path.join(REPO, "artsociety-reels", "brutos", "dez19")
OUT = os.path.join(ROOT, "out")
MARROM, AMARELO, BRANCO = (63, 36, 18), (255, 199, 31), (250, 250, 250)
VERMELHO, VERDE, OURO = (196, 32, 42), (24, 110, 66), (226, 178, 72)
GRADE = "hqdn3d=2:2:4:4,unsharp=5:5:0.3:5:5:0.0,eq=contrast=1.03:saturation=1.04:gamma=1.02"
RNN = os.path.join(REPO, "comum", "rnnn", "sh.rnnn")
LIMPA = (f"highpass=f=85,arnndn=m={RNN}:mix=0.92,afftdn=nr=10:nf=-45,equalizer=f=300:t=q:w=1.2:g=-2,"
         "equalizer=f=3200:t=q:w=1.4:g=2,acompressor=threshold=-20dB:ratio=2:attack=8:release=150")
LEVE = "highpass=f=80,afftdn=nr=6:nf=-45"
SR = 44100
VEL = 1.1
PAUSA, FICA = 0.28, 0.10
FINAL = 3.4
Y_LEG = 1400
FILA_Y = 1760
A, B = "161629", "161748"
AS = os.path.join(REPO, "hobby-reels", "assets", "acervo")
CX = {
    "santa": os.path.join(AS, "santa_kaos.png"),
    "say": os.path.join(AS, "say_my_name.png"),
    "art": os.path.join(AS, "art_society.png"),
    "flip": os.path.join(ROOT, "assets", "lista", "flip_7.png"),
    "hive": os.path.join(AS, "hive.png"),
    "flame": os.path.join(AS, "flamecraft.png"),
    "critter": os.path.join(AS, "critter_kitchen.png"),
    "sushi": os.path.join(REPO, "feed-sua-vez", "assets", "seu_perde", "sushi_go.png"),
    "unicorn": os.path.join(AS, "unicorn_fever.png"),
    "santorini": os.path.join(AS, "santorini.png"),
    "carca": os.path.join(ROOT, "assets", "natal54321", "carcassonne.png"),
    "clank": os.path.join(AS, "clank_a_deck_building_adventure.png"),
    "detetive": os.path.join(REPO, "feed-posts", "assets", "cl_detetive.png"),
    "vida": os.path.join(ROOT, "assets", "natal54321", "jogo_da_vida.png"),
}
# (bruto, início, fim, tipo, extras) — tipo: "q" pergunta (número), "r" resposta, "pb" erro de gravação, "x" fecho
# extras: {"cx": [(chave, prefixo da palavra)]}
TRECHOS = [
    (A, 1.30, 4.45, "gancho", {}),                                   # Amor, 5, 4, 3, 2, 1 com a neném no colo.
    (A, 5.90, 9.05, "q", {"n": 5, "q": "JOGOS PRA LEVAR\nNA CEIA DE NATAL"}),
    (A, 11.05, 14.20, "r", {"cx": [("santa", "santa")]}),           # ...o primeiro não pode faltar, que é o Santa Kaos.
    (A, 16.50, 19.15, "r", {"cx": [("say", "say")]}),               # Levaria Say My Name, que eu acho muito divertido.
    (A, 20.70, 22.20, "r", {"cx": [("art", "arts")]}),              # Levaria Art Society.
    (A, 25.50, 26.75, "r", {"cx": [("flip", "flip")]}),             # Levaria Flip 7.
    (A, 33.35, 37.20, "r", {"cx": [("hive", "hyzer")]}),            # ...um Hive pra gente jogar junto. Eu e você.
    (A, 38.70, 39.25, "r", {}),                                       # Boa!
    (B, 0.75, 4.25, "q", {"n": 4, "q": "JOGOS QUE TE\nLEMBRAM DO NATAL"}),
    (B, 13.85, 20.40, "r", {"cx": [("flame", "flavi")]}),           # Flamecraft, porque eles têm as lojinhas...
    (B, 22.55, 26.45, "r", {"cx": [("critter", "pretty")]}),        # Tem Critter Kitchen também...
    (B, 54.05, 60.70, "r", {"cx": [("sushi", "sushi")]}),           # É outro de comida também, que é Sushi Go...
    (B, 70.00, 78.95, "r", {"cx": [("unicorn", "unicorn")]}),       # Unicorn Fever...
    (B, 80.90, 83.05, "q", {"n": 3, "q": "JOGOS QUE TRAZEM\nUMA BOA LEMBRANÇA"}),
    (B, 84.40, 96.85, "r", {"cx": [("santorini", "santorini")]}),   # Santorini... foi muito legal.
    (B, 97.30, 101.80, "pb", {}),                                     # a bicicletinha da Lila tocando
    (B, 104.90, 108.10, "pb", {}),                                    # Senhora, estamos gravando!
    (B, 112.00, 113.10, "pb", {}),                                    # Obrigado.
    (B, 115.45, 120.25, "r", {"cx": [("carca", "carcass")]}),       # ...não ter no nosso acervo Carcassonne...
    (B, 123.45, 125.00, "r", {}),                                     # Precisamos ter no nosso acervo.
    (B, 127.80, 130.75, "r", {"cx": [("clank", "clank")]}),         # Acho que Clank é o meu favorito. Boa.
    (B, 131.40, 133.50, "q", {"n": 2, "q": "JOGOS QUE TE LEMBRAM\nDA INFÂNCIA"}),
    (B, 135.60, 136.60, "r", {"cx": [("detetive", "detetive")]}),
    (B, 137.90, 141.20, "r", {"cx": [("vida", "jogo")]}),           # E Jogo da Vida, não tem como não ser um desses dois.
    (B, 141.80, 143.45, "q", {"n": 1, "q": "JOGO QUE TE FAZ\nLEMBRAR DE ALGUÉM"}),
    (B, 155.10, 163.30, "r", {"cartas": "qualquer"}),                # qualquer jogo de carta... me faz lembrar meu pai.
    (B, 164.35, 168.30, "x", {}),                                     # É isso. Onde que dá pra alugar esses jogos? Sua Vez! Boa!
]
# o que ela FALOU, conferido (o Whisper errou nomes)
CORRIGE = {"anelino": "neném no", "caos": "Kaos.", "arts": "Art", "hyzer": "Hive", "flavicraft": "Flamecraft,",
           "arrozinhas": "lojinhas", "pretty": "Critter", "kidding": "Kitchen", "clanky": "Clank", "beauty": "builder,",
           "go": "Go.", "carcassone": "Carcassonne,", "cena": "acervo.", "simbora": "Senhora,", "nossa": "no nosso", "sushi": "Sushi", "natal": "Natal,",
           "ai": "aí", "eeeem": None}


# ---------------------------------------------------------------- áudio
def wav(src, cadeia, vel):
    os.makedirs(OUT, exist_ok=True)
    nome = os.path.join(OUT, f"_n54_{src}_{'l' if cadeia == LIMPA else 'v'}_{vel}.wav")
    if not os.path.exists(nome):
        af = cadeia + (f",atempo={vel}" if vel != 1 else "")
        subprocess.run([ffmpeg(), "-y", "-loglevel", "error", "-i", os.path.join(BR, src + ".mp4"), "-vn", "-ac", "1",
                        "-ar", str(SR), "-af", af, nome], check=True)
    with wave.open(nome) as w:
        return np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float64) / 32768


@lru_cache(None)
def som(src, pb):
    return wav(src, LEVE if pb else LIMPA, 1 if pb else VEL)


@lru_cache(None)
def energia(src):
    x = som(src, False)
    j = int(0.02 * SR)
    n = len(x) // j
    return 10 * np.log10(np.mean(x[:n * j].reshape(n, j) ** 2, 1) + 1e-10)


@lru_cache(None)
def palavras(src):
    out = []
    for c in json.load(open(os.path.join(BR, src + "_chunks.json"))):
        out += [(a, b, w.strip()) for a, b, w in c["pal"]]
    return out


def pedacos(src, a, b, pb):
    """tempos do BRUTO; sem as pausas longas (só fala). Trecho preto e branco vai inteiro."""
    if pb:
        return [(a, b)]
    e = energia(src)
    piso = np.percentile(e, 10)
    on = e > max(piso + 9, -45)
    for w0, w1, _ in palavras(src):                     # nunca corta dentro de uma palavra (fala baixinha)
        if w1 - w0 > 0.05:
            on[int(w0 / VEL / 0.02):int(w1 / VEL / 0.02) + 1] = True
    ja, jb = int(a / VEL / 0.02), int(b / VEL / 0.02)
    v = on[ja:jb]
    idx = np.where(v)[0]
    if not len(idx):
        return [(a, b)]
    ja2, jb2 = ja + max(0, idx[0] - 3), ja + idx[-1] + 6
    v = on[ja2:jb2]
    out, k0, k, n = [], 0, 0, len(v)
    while k < n:
        if not v[k]:
            j = k
            while j < n and not v[j]:
                j += 1
            if (j - k) * 0.02 * VEL > PAUSA and 0 < k and j < n:
                out.append((k0, k + int(FICA / 0.02)))
                k0 = j - 2
            k = j
        else:
            k += 1
    out.append((k0, n))
    return [((ja2 + x) * 0.02 * VEL, (ja2 + y) * 0.02 * VEL) for x, y in out if y - x > 3]


def nq(t0, d):
    return round((t0 + d) * FPS) - round(t0 * FPS)


@lru_cache(None)
def linha():
    tl, t = [], 0.0
    for k, (src, a, b, tipo, ex) in enumerate(TRECHOS):
        pb = tipo == "pb"
        v = 1 if pb else VEL
        for x, y in pedacos(src, a, b, pb):
            n = nq(t, (y - x) / v)
            tl.append(dict(k=k, src=src, a=x, b=y, t0=t, n=n, t1=t + n / FPS, tipo=tipo, ex=ex, v=v, corte=len(tl)))
            t += n / FPS
    return tl, t


@lru_cache(None)
def palavras_tl():
    tl, _ = linha()
    out = []
    for p in tl:
        for w0, w1, w in palavras(p["src"]):
            if p["a"] - 0.05 <= w0 < p["b"] - 0.03:
                limpo = re.sub(r"[^\wÀ-ú]", "", w.lower())
                if limpo in CORRIGE:
                    if CORRIGE[limpo] is None:
                        continue
                    w = CORRIGE[limpo]
                out.append([p["t0"] + (w0 - p["a"]) / p["v"], p["t0"] + (min(w1, p["b"]) - p["a"]) / p["v"], w, p])
    return out


def quando(k, prefixo):
    for w in palavras_tl():
        if w[3]["k"] == k and re.sub(r"[^\wÀ-ú]", "", w[2].lower()).startswith(prefixo):
            return w[0]
    for w0, w1, w in palavras(TRECHOS[k][0]):                         # pela palavra original do Whisper
        if TRECHOS[k][1] <= w0 < TRECHOS[k][2] and re.sub(r"[^\wÀ-ú]", "", w.lower()).startswith(prefixo):
            p = next(p for p in linha()[0] if p["k"] == k and p["a"] - 0.05 <= w0 < p["b"] + 0.3)
            return p["t0"] + max(0, w0 - p["a"]) / p["v"]
    return next(p["t0"] for p in linha()[0] if p["k"] == k)


@lru_cache(None)
def blocos():
    out, atual = [], []
    for w in palavras_tl():
        if w[3]["tipo"] == "pb" and not w[2].lower().startswith(("senhora", "estamos", "gravando", "obrigad")):
            continue
        atual.append(w)
        if len(atual) == 3 or re.search(r"[.,!?]$", w[2]):
            out.append(atual)
            atual = []
    if atual:
        out.append(atual)
    return out


def legenda(img, t):
    for bl in blocos():
        if bl[0][0] - 0.05 <= t < bl[-1][1] + 0.15:
            partes = [(w[2].strip(".,").upper(), AMARELO if w[0] <= t else BRANCO) for w in bl if w[2].strip(".,")]
            ims = [texto(x, "lilita", 68, cor, MARROM, 6, 5, MARROM) for x, cor in partes]
            tw = sum(i.width for i in ims) - 4 * (len(ims) - 1)
            x = (W - tw) / 2
            for i in ims:
                img.alpha_composite(i, (int(x), int(Y_LEG - i.height / 2)))
                x += i.width - 4
            return


# ---------------------------------------------------------------- peças
@lru_cache(None)
def bolinha(n, d=230):
    im = Image.new("RGBA", (d + 40, d + 140), (0, 0, 0, 0))
    g = ImageDraw.Draw(im)
    cx = (d + 40) // 2
    g.line((cx, 0, cx, 70), fill=OURO, width=5)
    g.rounded_rectangle((cx - 30, 60, cx + 30, 100), radius=8, fill=OURO, outline=MARROM, width=5)
    g.ellipse((20, 90, 20 + d, 90 + d), fill=VERMELHO, outline=MARROM, width=8)
    g.ellipse((55, 120, 105, 160), fill=(255, 255, 255, 140))
    num = texto(str(n), "lilita", 170, BRANCO, MARROM, 8, 7, MARROM)
    im.alpha_composite(num, (cx - num.width // 2, 90 + d // 2 - num.height // 2))
    return im


@lru_cache(None)
def pilula(txt, s, cor, fg=BRANCO):
    tx = texto(txt, "lilita", s, fg, entre=1.0)
    im = Image.new("RGBA", (tx.width + 54, tx.height + 26), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((7, 7, im.width - 1, im.height - 1), radius=28, fill=MARROM)
    d.rounded_rectangle((0, 0, im.width - 8, im.height - 8), radius=28, fill=cor, outline=MARROM, width=6)
    im.alpha_composite(tx, (23, 6))
    return im


@lru_cache(None)
def caixa(chave, alt):
    im = Image.open(CX[chave]).convert("RGBA")
    im = im.crop(im.getbbox())
    s = alt / im.height
    if im.width * s > alt * 1.25:
        s = alt * 1.25 / im.width
    im = im.resize((round(im.width * s), round(im.height * s)), Image.LANCZOS)
    sh = Image.new("RGBA", (im.width + 30, im.height + 30), (0, 0, 0, 0))
    m = im.split()[3].point(lambda v: int(v * 0.5))
    sh.paste(Image.new("RGBA", im.size, (0, 0, 0, 255)), (14, 18), m)
    sh = sh.filter(ImageFilter.GaussianBlur(7))
    sh.alpha_composite(im, (0, 0))
    return sh


ALT = {5: 210, 4: 250, 3: 280, 2: 320, 1: 340}


@lru_cache(None)
def secoes():
    """para cada número: (t_pergunta, t_fim, [(chave, t_entra)])."""
    tl, tfim = linha()
    qs = [k for k, x in enumerate(TRECHOS) if x[3] == "q"]
    out = {}
    for i, k in enumerate(qs):
        n = TRECHOS[k][4]["n"]
        k_fim = qs[i + 1] if i + 1 < len(qs) else len(TRECHOS) - 1
        t0 = next(p["t0"] for p in tl if p["k"] == k)
        t1 = next(p["t0"] for p in tl if p["k"] == k_fim)
        cxs = []
        for kk in range(k + 1, k_fim):
            for chave, pref in TRECHOS[kk][4].get("cx", []):
                cxs.append((chave, quando(kk, pref) - 0.05))
        out[n] = (t0, t1, cxs, k)
    return out


def secao(img, t):
    for n, (t0, t1, cxs, k) in secoes().items():
        if not (t0 <= t < t1):
            continue
        u = out_back(seg(t, t0, t0 + 0.35))
        bal = np.sin((t - t0) * 2.4) * 6 * (1 - 0.5 * ease(seg(t, t0, t0 + 2)))
        cola(img, bolinha(n), 150, 150 + 190 * u - 190 + 40, rot=bal, sc=0.6 + 0.4 * u)
        cola(img, pilula(TRECHOS[k][4]["q"], 50, VERDE), W / 2 + 60, 330, rot=-1.5,
             sc=out_back(seg(t, t0 + 0.1, t0 + 0.45)))
        if cxs:
            alt = ALT[n]
            ws = [caixa(c, alt).width for c, _ in cxs]
            gap = 14
            tot = sum(ws) + gap * (len(ws) - 1)
            esc = min(1.0, (W - 60) / tot)
            x = (W - tot * esc) / 2
            for (c, te), w in zip(cxs, ws):
                if t >= te:
                    v = ease(seg(t, te, te + 0.28))
                    y = FILA_Y + (1 - v) * 320          # sobe da borda de baixo (não passa no rosto da Lila)
                    cola(img, caixa(c, alt), x + w * esc / 2, y - alt * esc / 2 + alt / 2 * (1 - esc),
                         rot=[-4, 3, -2, 4, -3][cxs.index((c, te)) % 5], sc=esc * (0.85 + 0.15 * v))
                x += (w + gap) * esc
        if n == 1:
            k_r = next(kk for kk, x in enumerate(TRECHOS) if x[4].get("cartas"))
            tc = quando(k_r, "qualquer")
            if t >= tc:
                cola(img, emoji("🃏", 230), W / 2 - 150, FILA_Y - 60, rot=-8, sc=out_back(seg(t, tc, tc + 0.3)))
                cola(img, pilula("QUALQUER JOGO\nDE CARTAS", 50, VERMELHO), W / 2 + 140, FILA_Y - 60, rot=3,
                     sc=out_back(seg(t, tc + 0.1, tc + 0.4)))
        return


def pb_em(t):
    tl, _ = linha()
    return any(p["tipo"] == "pb" and p["t0"] <= t < p["t1"] for p in tl)


def overlay(t):
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    tl, tfim = linha()
    if t >= tfim:
        tela_final(img, t - tfim)
        return img
    img.alpha_composite(logo_card(150), (W - 186, 46))
    p = next(p for p in tl if p["t0"] <= t < p["t1"] + 1e-6)
    if p["tipo"] == "gancho":
        cola(img, pilula("5, 4, 3, 2, 1\nEDIÇÃO DE NATAL", 66, VERMELHO), W / 2, 330, rot=-2,
             sc=out_back(seg(t, 0.1, 0.45)))
    secao(img, t)
    if pb_em(t):
        t0 = min(x["t0"] for x in tl if x["tipo"] == "pb")
        if int(t * 2) % 2 == 0:
            g = ImageDraw.Draw(img)
            g.ellipse((70, 260, 110, 300), fill=(220, 30, 30))
        cola(img, texto("REC", "lilita", 56, BRANCO, (0, 0, 0), 4), 175, 282)
        cola(img, pilula("ERRO DE GRAVAÇÃO", 60, (40, 40, 40)), W / 2, 1180, rot=-4,
             sc=out_back(seg(t, t0 + 0.2, t0 + 0.5)))
        cola(img, texto("(a Lila ligou a bicicletinha)", "lilita", 44, BRANCO, (0, 0, 0), 4), W / 2, 1275,
             alpha=ease(seg(t, t0 + 0.6, t0 + 0.9)))
    if p["tipo"] == "x":
        cola(img, pilula("COMENTA O SEU\n5, 4, 3, 2, 1!", 56, VERDE), W / 2, 1180, rot=-2,
             sc=out_back(seg(t, p["t0"] - (p["t0"] - next(x["t0"] for x in tl if x["k"] == p["k"])) + 0.1,
                             next(x["t0"] for x in tl if x["k"] == p["k"]) + 0.45)))
    legenda(img, t)
    return img


def tela_final(img, lt):
    cola(img, logo_card(280), W / 2, 320, sc=out_back(seg(lt, 0.0, 0.35)))
    ch = ["santa", "say", "art", "flip", "hive", "flame", "critter", "sushi", "unicorn", "santorini", "clank"]
    for i, c in enumerate(ch):
        r, col = divmod(i, 4)
        n = 4 if r < 2 else 3
        x = W / 2 + (col - (n - 1) / 2) * 235
        y = 660 + r * 270
        cola(img, caixa(c, 200), x, y, rot=[-4, 3, -2, 4][col], sc=out_back(seg(lt, 0.1 + 0.05 * i, 0.4 + 0.05 * i)))
    a = ease(seg(lt, 0.7, 1.0))
    cola(img, texto("JOGOS DA SUA VEZ\nPRO SEU NATAL!", "lilita", 80, AMARELO, MARROM, 7, 6, MARROM, entre=1.05),
         W / 2, 1460, alpha=a)
    cola(img, pilula("RETIRE EM MAUÁ OU RECEBA EM CASA · LINK NA BIO", 36, VERMELHO), W / 2, 1610,
         alpha=ease(seg(lt, 0.9, 1.2)))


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


def ler(p):
    vf = (f"setpts=PTS/{p['v']},fps={FPS},scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},{GRADE}")
    if p["tipo"] == "pb":
        vf += ",hue=s=0,eq=contrast=1.12,vignette=PI/5"
    return _pipe(os.path.join(BR, p["src"] + ".mp4"), p["a"], p["n"], vf)


def zoom(fr, z, cy=760):
    if z == 1.0:
        return fr
    cw, ch = W / z, H / z
    x0 = (W - cw) / 2
    y0 = min(max(cy - ch / 2, 0), H - ch)
    return np.asarray(Image.fromarray(fr).resize((W, H), Image.BICUBIC, box=(x0, y0, x0 + cw, y0 + ch)))


def quadros():
    tl, tfim = linha()
    ultimo = None
    for i, p in enumerate(tl):
        z = 1.0 if i % 2 == 0 else 1.09
        if p["tipo"] == "pb":
            z = 1.0
        for fr in ler(p):
            fr = zoom(fr, z)
            ultimo = fr
            yield fr
    base = Image.fromarray(ultimo).filter(ImageFilter.GaussianBlur(26))
    fundo = np.asarray(Image.blend(base, Image.new("RGB", (W, H), VERMELHO), 0.82))
    for _ in range(round(FINAL * FPS) + 2):
        yield fundo


def audio(path):
    tl, tfim = linha()
    dur = tfim + FINAL
    total = np.zeros(int(dur * SR) + SR)
    xf = int(0.015 * SR)
    for p in tl:
        pb = p["tipo"] == "pb"
        x = som(p["src"], pb)
        i0 = round(p["a"] / p["v"] * SR)
        s = x[i0:i0 + round(p["n"] / FPS * SR)].copy()
        if pb:
            s *= 0.8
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


def render(saida, wavp):
    _, tfim = linha()
    dur = tfim + FINAL
    p = subprocess.Popen([ffmpeg(), "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                          "-framerate", str(FPS), "-i", "-", "-i", wavp, "-c:v", "libx264", "-crf", "20", "-preset",
                          "medium", "-tune", "film", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-shortest",
                          "-movflags", "+faststart", saida], stdin=subprocess.PIPE)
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
    tl, tfim = linha()
    if a.texto:
        print(f"{tfim + FINAL:.1f} s")
        for k in range(len(TRECHOS)):
            ps = [p for p in tl if p["k"] == k]
            ws = [w[2] for w in palavras_tl() if w[3]["k"] == k]
            print(f"{ps[0]['t0']:5.1f}-{ps[-1]['t1']:5.1f} {TRECHOS[k][3]:6s} {' '.join(ws)}")
        print({n: [(c, round(x, 1)) for c, x in v[2]] for n, v in secoes().items()})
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
        folha([ims[k] for k in sorted(ims)], os.path.join(OUT, "frames_natal54321.jpg"))
        return
    w = os.path.join(OUT, "natal54321.wav")
    audio(w)
    render(os.path.join(OUT, "natal54321.mp4"), w)


if __name__ == "__main__":
    main()
