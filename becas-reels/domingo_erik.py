#!/usr/bin/env python3
"""DOMINGO DE JOGOS 13/12 — vídeo GRAVADO pelo Erik (7/dez/2026, roteiro meu, ele gravou sozinho na estante segurando o
Hitster; brutos `brutos/dez07/`, fora do git). Pedido dele: "corta e deixa bem dinâmico, põe as informações na tela
conforme eu falo, usa imagens que a gente não usou ainda (vídeos dos eventos, imagens de jogo)" e, MUITO importante,
**não mostrar nada que está em cima da estante** (bagunça): todo plano dele é recortado de y≥286 do bruto para baixo.

Falas (a última tentativa boa de cada; cortes pela ENERGIA, não pelo Whisper) → cobertura:
  gancho (093105) · domingo agora (093224) → guarda-chuvinhas do Beca’s · a gente ensina (093359) → 20/11 · só UNO →
  Santorini / Tikal / Dead by Daylight (nov28, nunca usados) + gente · Hitster (093654) com a caixa do prêmio · amigo
  secreto (093812) → 20/11 · preço → bolo e vitrine · data/hora/vagas · link na bio · comenta (093922) · tela final.

    /usr/bin/python3 domingo_erik.py --frame 1 5 10 ...   # out/frames_domingo_erik.jpg
    /usr/bin/python3 domingo_erik.py                      # out/domingo_erik_{legendado,sem_legenda}_final.mp4
"""
import json
import os
import subprocess
import sys
from functools import lru_cache

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageOps

import kit as K
import domingo as D
import sons as S
from tarde import E, TB, W, H, MAR, PET, LAR, AMA, BR
from motor import ffmpeg, encode, FPS
from base import final_loudness

ROOT = os.path.dirname(os.path.abspath(__file__))
BR_ = os.path.join(ROOT, "brutos")
OUT = os.path.join(ROOT, "out")
CACHE = os.path.join(OUT, "_cache_erik")
SR = 44100
VERDE = D.COR_SELO

# --- Erik: recorte abaixo do topo da estante (o topo da estante fica em y≈250 no bruto 1080x1920)
TOPO = 286
CROP_ABERTO = f"crop=920:1636:80:{TOPO}"
CROP_PERTO = f"crop=850:1511:115:{TOPO}"
GR_ERIK = "scale=1080:1920:flags=lanczos,hqdn3d=2:2:3:3,eq=contrast=1.03:saturation=1.03:gamma=1.02,unsharp=5:5:0.3"
GR_BROLL = ("scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,hqdn3d=3:3:4:4,"
            "eq=contrast=1.03:saturation=1.05:gamma=1.02,unsharp=5:5:0.35")

# --- falas: (arquivo, ini, fim, perto?, cobertura [(desde_s, clipe, t0_no_clipe, rótulo)], stickers [(palavra, ...)])
# cobertura: lista de (início relativo à fala, nome do clipe, início no clipe, rótulo no pé) — até a próxima
VEL = 1.08     # fala um pouco mais rápida (ele: "não ficou dinâmico o suficiente")
GAP = 0.06     # entre falas
# cobertura: (tempo NO BRUTO a partir do qual cobre, clipe, início no clipe, rótulo)
FALAS = [
    dict(arq="093224", a=31.35, b=35.60, pip=[(33.30, "jardim", 3.2, 1.6, "o Beca’s Café")]),
    dict(arq="093359", a=30.95, b=34.95, pip=[(31.90, "dia", 39.0, 1.3, "a mesa de jogos"), (33.40, "dia", 27.0, 1.3, "a gente ensina")]),
    dict(arq="093359", a=83.10, b=85.10),
    dict(arq="093359", a=112.45, b=115.70, pip=[(114.75, "dia", 0.0, 1.2, "gente nova")]),
    dict(arq="093654", a=3.38, b=9.45, pip=[(4.30, "santorini", 14.0, 0.8, "Santorini"), (4.95, "tikal", 16.5, 0.8, "Tikal")]),
    dict(arq="093812", a=48.95, b=54.30, pip=[(50.30, "dia", 30.0, 1.4, "dia 20/11"), (52.40, "dia", 15.0, 1.4, "mesas cheias")]),
    dict(arq="093812", a=15.70, b=20.50, pip=[(18.30, "bolo", 0.2, 1.6, "consumação no café")]),
    dict(arq="093654", a=24.62, b=28.00),
    dict(arq="093654", a=32.56, b=34.10),
    dict(arq="093654", a=43.12, b=44.40),
    dict(arq="093654", a=46.80, b=49.45),
    dict(arq="093922", a=3.12, b=7.72),
]

CLIPES = {  # nome → (arquivo, rotação extra)
    "jardim": "nov06/20261106_150333.mp4",
    "bolo": "nov06/20261106_151311.mp4",
    "dia": "nov20/180822.mp4",
    "santorini": "nov28/29_144011.mp4",
    "tikal": "nov28/29_145810.mp4",
    "dbd": "nov28/29_143332.mp4",
}

# legenda: o que ele FALOU (corrigido do Whisper)
TEXTOS = [
    "Domingo agora tem a Tarde de Jogos especial de Natal no Beca’s Café, e você deveria ir.",
    "No evento a gente vai levar vários jogos e a gente vai estar lá pra ensinar vocês a jogarem todos eles.",
    "Então, mesmo que você só conheça o UNO,",
    "vai conseguir conhecer vários outros jogos, além de outras pessoas também.",
    "Então, se você quer conhecer jogos novos, gente nova e até ganhar prêmios no Desafio do Hitster, você deveria "
    "aparecer por lá.",
    "Ah, e se você tá com dúvida de onde fazer seu amigo secreto, sua confraternização, o evento vai ser um ótimo "
    "local pra isso.",
    "A entrada é R$ 40 por pessoa, mais R$ 25 vira a consumação, e você se diverte a tarde inteira.",
    "O evento acontece no Beca’s Café no dia 13/12, domingo agora.",
    "Vai ser das 13h às 19h,",
    "e as vagas estão acabando.",
    "Então já chama no link da bio e garante a sua vaga.",
    "E se você vai no evento, comenta aqui embaixo que jogo você quer jogar lá, que a gente já garante pra você.",
]

TAIL = 3.6   # tela final


# ------------------------------------------------------------------ tempos
def _energia(arq):
    p = os.path.join(CACHE, f"e16_{arq}.npy")
    if not os.path.exists(p):
        os.makedirs(CACHE, exist_ok=True)
        r = subprocess.run([ffmpeg(), "-v", "error", "-i", os.path.join(BR_, "dez07", arq + ".mp4"), "-ac", "1",
                            "-ar", "16000", "-f", "f32le", "-"], capture_output=True, check=True)
        a = np.frombuffer(r.stdout, np.float32)
        a = a[:len(a) // 160 * 160].reshape(-1, 160)
        np.save(p, 20 * np.log10(np.sqrt((a ** 2).mean(1)) + 1e-9))
    return np.load(p)


def pedacos(arq, a, b, sil=-42, pre=0.03, pos=0.05):
    """Trechos com voz (10 ms); toda pausa (≥ 40 ms abaixo de −42 dB) sai: vira corte seco."""
    db = _energia(arq)
    i0, i1 = int(a * 100), int(b * 100)
    m = db[i0:i1] > sil
    runs, i = [], 0
    while i < len(m):
        if m[i]:
            j = i
            while j < len(m) and (m[j] or m[j:j + 4].any()):
                j += 1
            runs.append([i0 + i, i0 + j])
            i = j
        else:
            i += 1
    out = []
    for s0, e0 in runs:
        s1, e1 = max(a, s0 / 100 - pre), min(b, e0 / 100 + pos)
        if out and s1 - out[-1][1] < 0.05:
            out[-1][1] = e1
        elif e1 - s1 > 0.08:
            out.append([s1, e1])
    return out


def linha_do_tempo():
    t = 0.0
    tl = []
    n = 0
    for f in FALAS:
        ps = []
        for sa, sb in pedacos(f["arq"], f["a"], f["b"]):
            ps.append(dict(sa=sa, sb=sb, ini=t, dur=(sb - sa) / VEL, perto=n % 2 == 0, n=n))
            t += (sb - sa) / VEL
            n += 1
        tl.append(dict(f, ini=ps[0]["ini"], dur=t - ps[0]["ini"], ps=ps, gap=GAP))
        t += GAP
    return tl, t


def mapa(k, s):
    """Tempo do bruto (fala k) → tempo no vídeo."""
    f = TL[k]
    for p in f["ps"]:
        if s < p["sa"]:
            return p["ini"]
        if s <= p["sb"]:
            return p["ini"] + (s - p["sa"]) / VEL
    return f["ini"] + f["dur"]


TL, T_FIM = linha_do_tempo()
DUR = T_FIM + TAIL


def fala_em(t):
    for k, f in enumerate(TL):
        if t < f["ini"] + f["dur"] + f["gap"]:
            return k, f
    return len(TL) - 1, TL[-1]


# ------------------------------------------------------------------ quadros
def _extrai(pasta, arq, t0, d, vf, vel=1.0):
    if os.path.isdir(pasta) and os.listdir(pasta):
        return
    os.makedirs(pasta, exist_ok=True)
    subprocess.run([ffmpeg(), "-v", "error", "-ss", f"{t0:.3f}", "-t", f"{d * vel + 0.3:.3f}", "-i", arq, "-vf",
                    f"setpts=PTS/{vel},fps={FPS},{vf}", "-q:v", "2", os.path.join(pasta, "%04d.jpg")], check=True)
    print("cache:", os.path.basename(pasta), len(os.listdir(pasta)), flush=True)


def _pasta_p(p):
    return os.path.join(CACHE, f"p_{p['n']:03d}_{p['sa']:.2f}_{'p' if p['perto'] else 'a'}")


PIP_W, PIP_H = 330, 440


def pips(k):
    """[(início no vídeo, fim, clipe, t0, legenda, lado)] — quadrinhos pequenos por cima do vídeo dele."""
    out = []
    for j, (src, nome, t0, d, leg) in enumerate(TL[k].get("pip", [])):
        a = mapa(k, src)
        out.append((a, a + d, nome, t0, leg, (k + j) % 2))
    return out


def _pasta_pip(nome, t0, d):
    return os.path.join(CACHE, f"pip_{nome}_{t0:.2f}_{d:.2f}")


def prepara():
    for k, f in enumerate(TL):
        for p in f["ps"]:
            crop = CROP_PERTO if p["perto"] else CROP_ABERTO
            ext = GAP if p is f["ps"][-1] else 0
            _extrai(_pasta_p(p), os.path.join(BR_, "dez07", f["arq"] + ".mp4"), p["sa"], p["dur"] + ext,
                    f"{crop},{GR_ERIK}", VEL)
        for a, b, nome, t0, _, _ in pips(k):
            _extrai(_pasta_pip(nome, t0, b - a), os.path.join(BR_, CLIPES[nome]), t0, b - a,
                    f"scale={PIP_W}:{PIP_H}:force_original_aspect_ratio=increase,crop={PIP_W}:{PIP_H},"
                    "hqdn3d=2:2:3:3,eq=contrast=1.03:saturation=1.05")


@lru_cache(maxsize=64)
def _abre(p):
    return Image.open(p).convert("RGBA")


def _q(pasta, u):
    n = len(os.listdir(pasta))
    return _abre(os.path.join(pasta, f"{max(0, min(n - 1, int(u * FPS))) + 1:04d}.jpg")).copy()


def base_fala(k, f, t):
    p = f["ps"][0]
    for q in f["ps"]:
        if t >= q["ini"]:
            p = q
    return _q(_pasta_p(p), t - p["ini"]), None, False


# ------------------------------------------------------------------ peças
@lru_cache(None)
def _moldura(leg):
    w, h = PIP_W + 32, PIP_H + 96
    m = Image.new("RGBA", (w + 24, h + 24), (0, 0, 0, 0))
    sh = Image.new("RGBA", m.size, (0, 0, 0, 0))
    ImageDraw.Draw(sh).rounded_rectangle((16, 18, w + 16, h + 18), 14, fill=(30, 18, 10, 120))
    m.alpha_composite(sh.filter(ImageFilter.GaussianBlur(8)))
    ImageDraw.Draw(m).rounded_rectangle((8, 8, w + 8, h + 8), 14, fill=(255, 252, 245, 255))
    if leg:
        f = E.lilita(38)
        ImageDraw.Draw(m).text((8 + w / 2, 8 + PIP_H + 16 + 40), leg, font=f, fill=MAR, anchor="mm")
    return m


def pip(img, quadro_, leg, lado, u, falta):
    """Polaroide pequena no alto (esquerda ou direita), entra e sai com um pulinho."""
    m = _moldura(leg).copy()
    m.alpha_composite(quadro_.convert("RGBA"), (24, 24))
    esc = min(1.0, u / 0.18, falta / 0.15)
    esc = max(0.0, esc)
    if esc <= 0:
        return
    s = 0.6 + 0.4 * (1 - (1 - esc) ** 3) if esc < 1 else 1.0
    x = 205 if lado == 0 else W - 205
    E.cola(img, m, x, 590, -5 if lado == 0 else 5, s * 0.92, min(1.0, esc * 1.5))



@lru_cache(None)
def caixa_lucha(h=330):
    im = Image.open(os.path.join(ROOT, "..", "promo", "assets", "premio", "1_2_3_lucha.png")).convert("RGBA")
    im = im.crop(im.getbbox())
    return im.resize((int(im.width * h / im.height), h), Image.LANCZOS)


@lru_cache(None)
def caixa_hitster(h=330):
    p = os.path.join(ROOT, "..", "promo", "assets", "spoiler")
    arqs = [a for a in os.listdir(p) if "hitster" in a.lower()] if os.path.isdir(p) else []
    return None if not arqs else E.jogo(os.path.join(p, sorted(arqs)[0]), h)


def palavra_t(k, palavra):
    """Tempo (no vídeo) da 1ª palavra que começa com `palavra` na fala k (numeração antiga: 1 = "domingo agora")."""
    f = TL[k - 1]
    for w in PALAVRAS.get(f["arq"], []):
        if f["a"] - 0.1 <= w["s"] <= f["b"] and w["w"].strip().lower().startswith(palavra.lower()):
            return mapa(k - 1, w["s"])
    return f["ini"] + 0.3


PALAVRAS = json.load(open(os.path.join(BR_, "dez07", "transc.json")))


def stickers(img, t, k, f, cob):
    """Informações na tela no momento em que ele fala."""
    u0 = f["ini"]
    if k == 1:
        K.poe(img, E.pilula("DOMINGO, 13/12", 56, AMA, MAR, fonte_titulo=True), W / 2, 1060, t, 0.05, 2)
        K.poe(img, K.titulo("TARDE DE JOGOS", 104, LAR), W / 2, 1180, t, palavra_t(1, "tarde"), -2)
        K.poe(img, D.selo_fim_de_ano(42), 330, 1300, t, palavra_t(1, "especial"), -3)
        K.poe(img, K.etiqueta("NO BECA’S CAFÉ", 52, PET, BR), 760, 1310, t, palavra_t(1, "becas"), 3)
    elif k == 2:
        K.poe(img, K.etiqueta("A GENTE LEVA OS JOGOS", 54, AMA, MAR), W / 2, 1150, t, palavra_t(2, "levar"), -2)
        K.poe(img, K.etiqueta("E ENSINA TODOS ELES!", 54, BR, MAR), W / 2, 1260, t, palavra_t(2, "ensinar"), 2)
    elif k == 3:
        K.poe(img, K.titulo("SÓ CONHECE\nO UNO?", 120, AMA), W / 2, 1330, t, palavra_t(3, "mesmo"), -2)
    elif k == 4:
        pass   # ele entra com a pilha de jogos: a cena fala por si
    elif k == 5:
        t_d = palavra_t(5, "desafio")
        if t < t_d:
            K.poe(img, K.etiqueta("JOGOS NOVOS", 54, BR, MAR), 300, 1150, t, palavra_t(5, "jogos"), -3)
            K.poe(img, K.etiqueta("GENTE NOVA", 54, BR, MAR), 780, 1260, t, palavra_t(5, "gente"), 3)
        else:
            K.escurece(img, 950, 1450, 120)
            K.poe(img, K.titulo("DESAFIO\nHITSTER", 112, AMA), W / 2, 1090, t, t_d, -2)
            t_p = palavra_t(5, "prêmios")
            K.poe(img, E.pilula("VALENDO PRÊMIO!", 46, VERDE, BR, fonte_titulo=True), 360, 1340, t, t_p, -4)
            K.poe(img, caixa_lucha(240), 820, 1330, t, t_p + 0.1, 6)
    elif k == 6:
        K.poe(img, K.etiqueta("AMIGO SECRETO?", 62, AMA, MAR), W / 2, 1120, t, palavra_t(6, "amigo"), -3)
        K.poe(img, K.etiqueta("CONFRA DA TURMA?", 62, BR, MAR), W / 2, 1240, t, palavra_t(6, "confraterniza"), 3)
        K.poe(img, E.pilula("FAZ NA MESA DE JOGOS!", 46, VERDE, BR, fonte_titulo=True), W / 2, 1370, t,
              palavra_t(6, "ótimo"), -1)
    elif k == 7:
        K.poe(img, K.titulo("R$ 40", 190, AMA), W / 2, 1060, t, palavra_t(7, "40") - 0.05, -2)
        K.poe(img, E.pilula("R$ 25 VIRAM CONSUMAÇÃO NO CAFÉ", 42, BR, MAR, fonte_titulo=True), W / 2, 1230, t,
              palavra_t(7, "25") - 0.05, 2)
        K.poe(img, E.pilula("+ JOGOS E MONITORIA", 40, VERDE, BR, fonte_titulo=True), W / 2, 1335, t,
              palavra_t(7, "diverte"), -1)
    elif 8 <= k <= 10:
        t9, t10 = TL[8]["ini"], TL[9]["ini"]
        K.poe(img, E.pilula("BECA’S CAFÉ · RUA SOROCABA, 35 · MAUÁ", 36, BR, MAR, fonte_titulo=True), W / 2, 1325, t,
              palavra_t(8, "becas"), -1)
        K.poe(img, K.titulo("DOMINGO, 13/12", 96, AMA), W / 2, 1235, t, palavra_t(8, "13"), -2)
        K.poe(img, K.etiqueta("DAS 13H ÀS 19H", 50, PET, BR), W / 2, 1395, t, t9 + 0.2, 2)
        K.poe(img, K.etiqueta("AS VAGAS ESTÃO ACABANDO!", 48, (206, 38, 44), BR), W / 2, 1460, t, t10 + 0.05, -2)
    elif k == 11:
        K.poe(img, K.titulo("GARANTA\nSUA VAGA!", 128, AMA), W / 2, 1120, t, palavra_t(11, "garante"), -2)
        K.poe(img, E.pilula("LINK NA BIO", 52, PET, BR, fonte_titulo=True), W / 2, 1330, t, palavra_t(11, "link"), 2)
    elif k == 12:
        K.poe(img, K.etiqueta("COMENTA AQUI:", 56, BR, MAR), W / 2, 1110, t, palavra_t(12, "comenta"), -2)
        K.poe(img, K.titulo("QUE JOGO VOCÊ\nQUER JOGAR?", 104, AMA), W / 2, 1250, t, palavra_t(12, "jogo"), 2)


@lru_cache(None)
def _luzes(fase):
    return D._luzes(fase)


def rotulo_jogo(img, rot, t, t0):
    K.poe(img, E.pilula(rot, 50, AMA, MAR, fonte_titulo=True), W / 2, 330, t, t0, -2)


# legenda palavra a palavra (grupos de até 3 palavras, a falada em amarelo)
def _palavras_fala(k):
    f = TL[k]
    ws = [w for w in PALAVRAS.get(f["arq"], []) if f["a"] - 0.1 <= w["s"] < f["b"]]
    txt = TEXTOS[k].split()
    if not ws:
        return []
    if len(ws) == len(txt):
        ts = [(w["s"], w["e"]) for w in ws]
    else:
        s0, s1 = max(ws[0]["s"], f["a"]), min(ws[-1]["e"], f["b"] - 0.05)
        tot = sum(len(x) for x in txt)
        ts, acc = [], 0
        for x in txt:
            a = s0 + (s1 - s0) * acc / tot
            acc += len(x)
            ts.append((a, s0 + (s1 - s0) * acc / tot))
    return [(x, mapa(k, a), mapa(k, b)) for x, (a, b) in zip(txt, ts)]


@lru_cache(None)
def grupos():
    gs = []
    for k in range(len(TL)):
        ps = _palavras_fala(k)
        g = []
        for p in ps:
            g.append(p)
            if len(g) == 3 or p[0][-1] in ",.?!":
                gs.append(g)
                g = []
        if g:
            gs.append(g)
    return gs


@lru_cache(None)
def _leg_img(chave):
    palavras, ativa = chave
    f = E.lilita(66)
    tmp = ImageDraw.Draw(Image.new("RGBA", (10, 10)))
    esp = 18
    larg = [tmp.textlength(p, font=f) for p in palavras]
    tw = sum(larg) + esp * (len(palavras) - 1)
    im = Image.new("RGBA", (int(tw) + 40, 110), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    x = 20
    for i, p in enumerate(palavras):
        d.text((x, 55), p, font=f, fill=AMA if i == ativa else BR, anchor="lm", stroke_width=7, stroke_fill=MAR)
        x += larg[i] + esp
    if im.width > 1000:
        im = im.resize((1000, int(im.height * 1000 / im.width)), Image.LANCZOS)
    return im


def legenda(img, t):
    for g in grupos():
        if g[0][1] - 0.05 <= t < max(g[-1][2] + 0.15, g[0][1] + 0.3):
            ativa = 0
            for i, (_, a, _) in enumerate(g):
                if t >= a:
                    ativa = i
            im = _leg_img((tuple(p[0] for p in g), ativa))
            img.alpha_composite(im, (int(W / 2 - im.width / 2), 1500))
            return


# ------------------------------------------------------------------ tela final
def final(img, t):
    u = t - T_FIM
    img.alpha_composite(D.fundo(u + 3))
    K.poe(img, TB.parceria(100), W / 2, 330, t, T_FIM + 0.05)
    K.poe(img, K.titulo("DOMINGO DE JOGOS", 104, LAR), W / 2, 490, t, T_FIM + 0.15, -2)
    K.poe(img, D.card(), W / 2, 900, t, T_FIM + 0.35, 1)
    K.poe(img, E.pilula("RESERVE PELO LINK NA BIO", 46, PET, BR, fonte_titulo=True), W / 2, 1290, t,
          T_FIM + 0.7, -1)
    K.poe(img, E.pilula("Comenta: que jogo você quer jogar?", 40, BR, MAR), W / 2, 1400, t, T_FIM + 0.9, 1)
    K.poe(img, E.pilula("@suavez_bg", 36, AMA, MAR, fonte_titulo=True), W / 2, 1520, t, T_FIM + 1.1)


def quadro(t, leg=True):
    img = Image.new("RGBA", (W, H), (0, 0, 0, 255))
    if t >= T_FIM:
        final(img, t)
        return img.convert("RGB")
    k, f = fala_em(t)
    base, _, cob = base_fala(k, f, t)
    img.alpha_composite(base)
    for a, b, nome, t0, leg, lado in pips(k):
        if a <= t < b:
            pip(img, _q(_pasta_pip(nome, t0, b - a), t - a), leg, lado, t - a, b - t)
    # pisca-pisca no alto e logo no canto
    img.alpha_composite(_luzes(int(t * 2.5) % 2), (0, 0))
    lg = K.logo(150)
    img.alpha_composite(lg, (W - 185, 150))
    stickers(img, t, k + 1, f, cob)
    if leg:
        legenda(img, t)
    return img.convert("RGB")


def render_leg(fi):
    return quadro(fi / FPS, True).tobytes()


def render_sem(fi):
    return quadro(fi / FPS, False).tobytes()


# ------------------------------------------------------------------ som
VOZ = ("highpass=f=80,afftdn=nr=10:nf=-45:tn=1,equalizer=f=250:t=q:w=1:g=-2,equalizer=f=3200:t=q:w=1:g=2,"
       "acompressor=threshold=-20dB:ratio=2.5:attack=6:release=140:makeup=2dB")


def _wav(arq, a, d):
    p = os.path.join(CACHE, f"voz_{arq}_{a:.2f}_{d:.2f}_{VEL}.f32")
    if not os.path.exists(p):
        r = subprocess.run([ffmpeg(), "-v", "error", "-ss", f"{a:.3f}", "-t", f"{d:.3f}", "-i",
                            os.path.join(BR_, "dez07", arq + ".mp4"), "-af", VOZ + f",atempo={VEL}", "-ac", "1",
                            "-ar", str(SR),
                            "-f", "f32le", "-"], capture_output=True, check=True)
        open(p, "wb").write(r.stdout)
    return np.frombuffer(open(p, "rb").read(), np.float32).copy()


def nivel(x):
    v = x[np.abs(x) > 0.01]
    return float(np.sqrt((v ** 2).mean())) if len(v) else 0.1


def audio():
    n = int(DUR * SR) + SR
    voz = np.zeros(n, np.float32)
    for f in TL:
        g = 0.12 / nivel(_wav(f["arq"], f["a"], f["b"] - f["a"]))   # ganho FIXO por fala (sem bombear)
        for p in f["ps"]:
            x = _wav(f["arq"], p["sa"], p["sb"] - p["sa"]) * g
            fd = int(0.008 * SR)
            x[:fd] *= np.linspace(0, 1, fd)
            x[-fd:] *= np.linspace(1, 0, fd)
            i = int(p["ini"] * SR)
            voz[i:i + len(x)] += x[: n - i]
    mus = S.musica_pop(DUR + 1, 0.0)[:n]
    mus = np.pad(mus, (0, max(0, n - len(mus))))[:n].astype(np.float32)
    # ducking: a trilha abaixa onde há voz
    env = np.convolve((np.abs(voz) > 0.01).astype(np.float32), np.ones(int(0.25 * SR)) / int(0.25 * SR), "same")
    env = np.clip(env * 4, 0, 1)
    g = 0.16 - 0.11 * env
    i_fim = int(T_FIM * SR)
    g[i_fim:] = 0.30
    mix = voz + mus * g
    fx = np.zeros(n, np.float32)
    S.add(fx, S.estouro(), T_FIM + 0.3, 0.5)
    mix = mix + fx
    sem = voz.copy()
    pk = max(np.abs(mix).max(), 1e-6)
    return mix / pk * 0.9, sem / max(np.abs(sem).max(), 1e-6) * 0.9


def grava(path, x):
    import wave
    w = wave.open(path, "wb")
    w.setnchannels(1)
    w.setsampwidth(2)
    w.setframerate(SR)
    w.writeframes((np.clip(x, -1, 1) * 32767).astype(np.int16).tobytes())
    w.close()


def main():
    os.makedirs(OUT, exist_ok=True)
    prepara()
    if "--frame" in sys.argv:
        ts = [float(x) for x in sys.argv[sys.argv.index("--frame") + 1:]]
        K.folha([quadro(x) for x in ts], os.path.join(OUT, "frames_domingo_erik.jpg"))
        return
    mix, _ = audio()
    wav = os.path.join(CACHE, "mix.wav")
    grava(wav, mix)
    n = int(round(DUR * FPS))
    for nome, fn in (("legendado", render_leg), ("sem_legenda", render_sem)):
        base = os.path.join(OUT, f"domingo_erik_{nome}.mp4")
        encode(base, fn, list(range(n)), wav)
        final_loudness(base, base.replace(".mp4", "_final.mp4"))
    print("ok", round(DUR, 1))


if __name__ == "__main__":
    main()
