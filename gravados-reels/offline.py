#!/usr/bin/env python3
"""Resposta ao Reels da @offlineestamos (Mari e Marigo: "os jogos de tabuleiro me tiraram de um burnout"), 16/dez/2026.
O Erik fala no improviso, sentado na frente da estante, com um microfone rosa na mão (câmera de trás, sem espelhar).
Brutos em brutos/dez16/ (fora do git): 115508 (10 min, o take completo, 120 q/s), 115255 (a frase da infância),
114939 e 115200 (tentativas). O trecho da Mari é a gravação de tela dele (brutos/dez15/ref.mp4, 1080x2340, com a
interface do Instagram: recorto só o vídeo).

Pedido dele: 3 versões curtas ("ninguém assiste vídeo grande") com o principal: ansiedade, ser introspectivo,
The Resistance e os eventos gratuitos (Joga Mauá e Joga Junto Mauá). Sem a Jéssica, sem música.
Cortes secos nas pausas (energia), alternando aberto / punch-in, legenda palavra a palavra.

    python3 offline.py --v 1 --frame 3 20 40     # out/frames_offline.jpg
    python3 offline.py --v 1                     # out/offline_v1.mp4  (v1 ~1 min, v2 ~1:30, v3 ~2 min)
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

BR = os.path.join(ROOT, "brutos", "dez16")
REF = os.path.join(ROOT, "brutos", "dez15", "ref.mp4")
OUT = os.path.join(ROOT, "out")
MARROM, PETROLEO, LARANJA, AMARELO, BRANCO = (63, 36, 18), (28, 124, 150), (244, 136, 37), (255, 199, 31), (250, 250, 250)
VERDE = (46, 160, 90)
GRADE = "hqdn3d=1.5:1.5:3:3,unsharp=5:5:0.3:5:5:0.0,eq=contrast=1.02:saturation=1.03"
VOZ = "highpass=f=80,afftdn=nr=8:nf=-48,equalizer=f=250:t=q:w=1.2:g=-2,equalizer=f=3200:t=q:w=1.4:g=1.5"
SR = 44100
TR = json.load(open(os.path.join(BR, "transc.json")))

# trechos: (nome, arquivo, início da 1ª palavra, início da última palavra) — tempos do Whisper (medium) no bruto.
# "MARI" = o vídeo dela (tempos dentro do ref.mp4).
T = {
    "oi": ("115508", 12.94, 16.12, 16.75),   # (4º = fim máximo: depois vem só respiração)          # Oi pessoal, eu queria falar com vocês sobre esse vídeo aqui.
    "mari_curta": ("MARI", [(6.15, 9.45), (20.25, 24.45)]),   # ...me tiraram de um burnout / ...vamos jogar? E pegava um jogo!
    "mari_longa": ("MARI", [(6.15, 9.45), (13.15, 24.45)]),
    "quem": ("115508", 19.68, 23.76),        # Esse vídeo foi feito pelo pessoal do Offline Estamos, que é a Mari e o Marigo,
    "quem_curto": ("115508", 19.68, 21.94),  # Esse vídeo foi feito pelo pessoal do Offline Estamos,
    "triplex": ("115508", 30.86, 32.00),     # ele alugou um triplex na minha cabeça
    "sobre": ("115508", 35.24, 40.92),       # eu queria falar um pouco sobre como jogos de tabuleiro conseguem ajudar a gente a sair de um momento ruim
    "suavez": ("115508", 58.06, 65.46),      # Bom, a Sua Vez hoje é uma loja de locação... nasceu em 2019... Noite dos Jogos,
    "dificil": ("115508", 79.60, 85.74),     # era um momento complicado da minha vida, profissional, financeira, enfim, eu tava num momento difícil
    "usei": ("115508", 86.44, 90.02),        # e usei a criação de conteúdo de jogos de tabuleiro para
    "conectar": ("115508", 96.02, 99.38),    # me mostrar e conectar com algumas pessoas.
    "cem": ("115508", 99.84, 105.02),        # acho que quando a gente fala de jogo de tabuleiro a gente tá falando 100% de conexão...
    "ansiedade": ("115508", 122.08, 127.86),  # eu sou uma pessoa que tem ansiedade, sou extremamente introspectivo e diversos momentos eu me senti sozinho,
    "volta": ("115508", 130.24, 131.18),     # mesmo com as pessoas em volta.
    "direcao": ("115508", 137.90, 140.04),   # E jogos de tabuleiro ajudaram muito a entender um direcionamento,
    "sozinho": ("115508", 140.92, 143.56),   # mesmo que eu esteja jogando sozinho, que é uma opção,
    "comigo": ("115508", 145.22, 146.66),    # eu estou me conectando comigo mesmo,
    "tela": ("115508", 147.86, 148.80),      # eu tô conseguindo sair da tela,
    "crise": ("115508", 155.56, 161.42),     # então eu não tô tendo uma crise de ansiedade, eu tô calculando ... meus próximos turnos.
    "infancia": ("115255", 71.58, 92.16),    # Existe uma frase que diz que excessos da vida adulta são faltas... como tempo de qualidade,
    "uniao": ("115255", 99.32, 102.48),      # união, tempo fora de tela, conversa.
    "certo": ("115508", 199.62, 206.18),     # eu costumo dizer que não existe quem não gosta... existe quem ainda não encontrou o jogo certo.
    "coracao": ("115508", 239.42, 241.92),   # Tem um jogo que é o do coração, que é o The Resistance.
    "horas": ("115508", 246.20, 247.32),     # Porque a gente passou horas jogando ele,
    "epoca": ("115508", 248.00, 255.90),     # nessa mesma época em que tudo era extremamente difícil, ... tão negativo com tudo,
    "perto": ("115508", 257.68, 260.02),     # era o The Resistance que me ajudava a estar perto de outras pessoas.
    "saideira": ("115508", 261.20, 270.94),  # Então quando a gente falava só mais uma, saideira, e chegava às 4 da manhã...
    "salvou": ("115508", 272.32, 273.88),    # isso com certeza me salvou algumas vezes.
    "eventos": ("115508", 466.38, 469.76),   # existem em Mauá hoje, que é a nossa cidade, dois eventos gratuitos,
    "nomes": ("115508", 485.52, 487.48),     # o Joga Mauá e o Joga Junto Mauá,
    "sabado": ("115508", 490.10, 494.20),    # a gente geralmente tá sempre lá no Joga Junto Mauá, todo segundo sábado do mês,
    "momento": ("115508", 507.18, 511.94),   # então se você tá num momento difícil, quer ter uma conexão maior, ... quer conhecer gente nova,
    "valido": ("115508", 512.78, 513.36),    # meu, super válido,
    "gratis": ("115508", 515.22, 516.10),    # e de forma gratuita.
    "salvam": ("115508", 559.34, 563.94),    # Jogos salvam, hobbies salvam, tenham hobbies, saiam do automático,
    "conectem": ("115508", 565.64, 569.82),  # se conectem com as pessoas, busquem outras pessoas,
    "terapia": ("115508", 570.62, 573.16),   # busquem conexão, busquem terapia, exercício físico.
    "beijo": ("115508", 594.50, 596.02),     # É isso, beijo!
    # ---- modo CONVERSA (16/dez, ele achou as versões 1–3 "muito picadas, não dá sensação de conversa"):
    # poucos blocos LONGOS da fala corrida; dentro do bloco só sai pausa muito longa (com fusão de 4 quadros)
    "c_triplex": ("115508", 30.66, 40.92),      # mas ele alugou um triplex na minha cabeça... sair de um momento ruim
    "c_ansiedade": ("115508", 122.08, 162.94),  # eu sou uma pessoa que tem ansiedade... nos meus próximos passos.
    "c_resistance": ("115508", 239.42, 273.88),  # Tem um jogo que é o do coração... me salvou algumas vezes.
    "c_eventos": ("115508", 466.38, 494.20),    # existem em Mauá hoje... dois eventos gratuitos... todo segundo sábado do mês,
    "c_momento": ("115508", 507.18, 516.10),    # então se você tá num momento difícil... e de forma gratuita.
    "c_fecho": ("115508", 559.34, 573.16),      # Jogos salvam, hobbies salvam... busquem terapia, exercício físico,
}
# versão 6 (a 2 refeita, 16/dez): sem o "Oi pessoal", blocos corridos (sem pular entre frases soltas), sem repetir
# "The Resistance", e ele PARADO (quadro congelado) enquanto o vídeo da Mari roda
T.update({
    "g_quem": ("115508", 19.68, 21.94),        # Esse vídeo foi feito pelo pessoal do Offline Estamos,
    "g_triplex": ("115508", 30.66, 40.92),     # mas ele alugou um triplex na minha cabeça... sair de um momento ruim.
    "g_ans1": ("115508", 122.08, 131.18),      # Eu sou uma pessoa que tem ansiedade... mesmo com as pessoas em volta.
    "g_ans2": ("115508", 137.90, 161.42),      # E jogos de tabuleiro ajudaram muito... nos meus próximos turnos.
    "g_res1": ("115508", 239.42, 247.32),      # Tem um jogo que é o do coração... Porque a gente passou horas jogando ele,
    "g_res2": ("115508", 261.20, 273.88),      # então quando a gente falava só mais uma, saideira... me salvou algumas vezes.
    "g_eventos": ("115508", 466.38, 469.76),   # existem em Mauá hoje, que é a nossa cidade, dois eventos gratuitos,
    "g_eventos2": ("115508", 485.36, 494.20),  # que é o Joga Mauá e o Joga Junto Mauá... todo segundo sábado do mês,
    "g_momento": ("115508", 507.18, 511.94),   # então se você tá num momento difícil... quer conhecer gente nova.
    "g_fecho": ("115508", 559.34, 573.16),     # Jogos salvam, hobbies salvam... busquem terapia, exercício físico.
})
BLOCOS = {"c_triplex", "c_ansiedade", "c_resistance", "c_eventos", "c_momento", "c_fecho",
          "g_quem", "g_triplex", "g_ans1", "g_ans2", "g_res1", "g_res2", "g_eventos", "g_momento", "g_fecho"}
# enquadramento por assunto (só muda quando muda o assunto)
GRUPO = {"g_quem": 0, "g_triplex": 0, "g_ans1": 1, "g_ans2": 1, "g_res1": 2, "g_res2": 2, "g_eventos": 3, "g_eventos2": 3,
         "g_momento": 3, "g_fecho": 4, "beijo": 4}
CONGELA = {6}          # versões em que ele fica parado durante a Mari (sem câmera lenta)
VERSOES = {
    1: ["oi", "mari_curta", "quem_curto",
        "ansiedade", "volta", "direcao", "tela", "crise",
        "coracao", "saideira", "salvou",
        "eventos", "nomes",
        "salvam", "beijo"],
    2: ["oi", "mari_curta", "quem_curto", "triplex",
        "ansiedade", "volta", "direcao", "comigo", "tela", "crise",
        "coracao", "perto", "saideira", "salvou",
        "eventos", "nomes", "sabado", "momento",
        "salvam", "terapia", "beijo"],
    3: ["oi", "mari_curta", "quem", "triplex",
        "suavez", "dificil",
        "ansiedade", "volta", "direcao", "comigo", "tela", "crise",
        "infancia", "uniao",
        "coracao", "horas", "perto", "saideira", "salvou",
        "eventos", "nomes", "sabado", "momento",
        "salvam", "conectem", "terapia", "beijo"],
    4: ["oi", "mari_curta", "quem", "c_triplex", "c_ansiedade", "c_resistance", "c_eventos", "c_momento",
        "c_fecho", "beijo"],
    5: ["oi", "mari_curta", "quem_curto", "c_ansiedade", "c_resistance", "c_eventos", "c_fecho", "beijo"],
    6: ["mari_curta", "g_quem", "g_triplex", "g_ans1", "g_ans2", "g_res1", "g_res2", "g_eventos", "g_eventos2",
        "g_momento", "g_fecho", "beijo"],
}
# o que o Whisper errou (palavra → texto; "" some)
CORRIGE = {"offline": "Offline", "estamos": "Estamos", "suvaveis": "Sua Vez", "logou": "alugou", "servo": "acervo", "existem": "existem em",
           "o": None}
FIX_FRASE = [("existem Mauá", "existem em Mauá"), ("SuvaVeis", "Sua Vez"), ("jogos tabuleiro", "jogos de tabuleiro"),
             ("100 %", "100%"), ("Bom, o Sua Vez", "Bom, a Sua Vez"), ("encontrou jogo de tabuleiro certo", "encontrou o jogo certo")]
FINAL = 3.0
Y_LEG = 700          # legenda acima do boné (embaixo ficava na boca dele; o rosto fica em y≈1000–1400)
Y_PIL = 520          # pílulas (crédito, eventos) acima da legenda
RESPIRO = 0.10          # pausa que fica no lugar de uma pausa longa
PAUSA_MIN = 0.24        # pausa maior que isso vira corte


# ---------------------------------------------------------------- áudio bruto e cortes pela energia
@lru_cache(None)
def voz(src):
    """voz tratada do bruto inteiro, 44,1 kHz (cache em out/_offline_<src>.wav)."""
    os.makedirs(OUT, exist_ok=True)
    cam = os.path.join(OUT, f"_offline_{src}.wav")
    if not os.path.exists(cam):
        ent = REF if src == "MARI" else os.path.join(BR, src + ".mp4")
        af = "highpass=f=70" if src == "MARI" else VOZ
        subprocess.run([ffmpeg(), "-y", "-loglevel", "error", "-i", ent, "-vn", "-ac", "1", "-ar", str(SR), "-af", af,
                        cam], check=True)
    with wave.open(cam) as w:
        return np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float64) / 32768


@lru_cache(None)
def energia(src):
    x = voz(src)
    j = int(0.02 * SR)
    n = len(x) // j
    e = 10 * np.log10(np.mean(x[:n * j].reshape(n, j) ** 2, 1) + 1e-10)
    piso = np.percentile(e, 10)
    return e, max(piso + 13, -40.0)


def palavras_src(src):
    return [(w0, w1, w.strip()) for s in TR[src] for w0, w1, w in s["pal"]]


def limites(src, ini, ult, fim=None):
    """(a, b) do trecho: do fim da palavra anterior ao começo da próxima, apertado pela energia."""
    ws = palavras_src(src)
    i0 = min(range(len(ws)), key=lambda k: abs(ws[k][0] - ini))
    i1 = min(range(len(ws)), key=lambda k: abs(ws[k][0] - ult))
    a = max(ws[i0 - 1][1] + 0.02 if i0 > 0 else 0, ws[i0][0] - 0.45)
    b = min(ws[i1 + 1][0] - 0.06 if i1 + 1 < len(ws) else ws[i1][1] + 0.6, ws[i1][1] + 0.7)
    e, lim = energia(src)
    ja, jb = int(a / 0.02), int(b / 0.02)
    voz_ = np.where(e[ja:jb] > lim)[0]
    if len(voz_):
        a = max(a, (ja + voz_[0]) * 0.02 - 0.06)
        b = min(b, (ja + voz_[-1] + 1) * 0.02 + 0.10)
    if fim:
        b = min(b, fim)
    return a, b


def sem_pausas(src, a, b, pmin=None, resp=None):
    """intervalos [(a, b)] com as pausas longas encurtadas para RESPIRO."""
    e, lim = energia(src)
    ja, jb = int(a / 0.02), int(np.ceil(b / 0.02))
    on = e[ja:jb] > lim
    out, k0, k = [], 0, 0
    n = len(on)
    while k < n:
        if not on[k]:
            j = k
            while j < n and not on[j]:
                j += 1
            if (j - k) * 0.02 > (pmin or PAUSA_MIN) and k > 0 and j < n:
                meio = (resp or RESPIRO) / 2
                out.append((a + k0 * 0.02, a + k * 0.02 + meio))
                k0 = j - int(meio / 0.02)
            k = j
        else:
            k += 1
    out.append((a + k0 * 0.02, b))
    return [(x, y) for x, y in out if y - x > 0.05]


def nq(t0, d):
    return round((t0 + d) * FPS) - round(t0 * FPS)


def linha(v):
    """lista de planos: dict(nome, src, a, b, t0, n) — cada plano é um pedaço contínuo do bruto."""
    tl, t = [], 0.0
    for nome in VERSOES[v]:
        d = T[nome]
        if d[0] == "MARI":
            pedacos = d[1]
        else:
            a0, b0 = limites(*d)
            if tl and tl[-1]["src"] == d[0] and tl[-1]["b"] > a0 > tl[-1]["a"]:
                a0 = tl[-1]["b"]          # trecho seguido do mesmo bruto: não repete o pedaço
            if nome in BLOCOS:
                pedacos = sem_pausas(d[0], a0, b0, 0.6, 0.35)     # conversa: só pausa longa sai
            else:
                pedacos = sem_pausas(d[0], a0, b0)
        bloco = len({x["nome"] for x in tl})
        for j, (a, b) in enumerate(pedacos):
            n = nq(t, b - a)
            tl.append(dict(nome=nome, src=d[0], a=a, b=b, t0=t, n=n, t1=t + n / FPS, bloco=bloco,
                           funde=nome in BLOCOS and j > 0))
            t += n / FPS
    return tl, t


# ---------------------------------------------------------------- legenda
def corrige_txt(w):
    limpo = re.sub(r"[^\wÀ-ú%]", "", w.lower())
    if limpo in CORRIGE and CORRIGE[limpo] is not None:
        return CORRIGE[limpo] + re.sub(r"^[\wÀ-ú%]+", "", w)
    return w


@lru_cache(None)
def palavras_tl(v):
    """[(t0, t1, texto)] no tempo do vídeo, só da voz dele."""
    tl, _ = TL_V(v)
    out = []
    for p in tl:
        if p["src"] == "MARI":
            continue
        for w0, w1, w in palavras_src(p["src"]):
            if p["a"] - 0.08 <= w0 < p["b"] - 0.05:
                t0 = p["t0"] + max(0.0, w0 - p["a"])
                out.append([t0, p["t0"] + min(w1, p["b"]) - p["a"], corrige_txt(w)])
    # junta "100" + "%"; troca "o Sua Vez"
    j = []
    for w in out:
        if w[2] == "%" and j:
            j[-1][2] += "%"
            j[-1][1] = w[1]
        elif w[2].lower().startswith("vez") and len(j) >= 2 and j[-1][2] == "Sua" and j[-2][2].lower() == "o":
            j[-2][2] = "a"
            j.append(w)
        else:
            j.append(w)
    for k, w in enumerate(j):
        if w[2].lower().startswith("tabuleiro") and k > 0 and j[k - 1][2].lower() == "jogos":
            j[k - 1][2] = "jogos de"
        if w[2].startswith("Sua Vez") and k > 0 and j[k - 1][2].lower() == "o":
            j[k - 1][2] = "a"
    return j


@lru_cache(None)
def blocos(v):
    ws = palavras_tl(v)
    out, atual = [], []
    for w in ws:
        atual.append(w)
        if len(atual) == 3 or re.search(r"[.,!?]$", w[2]):
            out.append(atual)
            atual = []
    if atual:
        out.append(atual)
    return out


def legenda(img, v, t):
    for bl in blocos(v):
        if bl[0][0] - 0.05 <= t < bl[-1][1] + 0.2:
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
def pilula(txt, s, cor, fg=BRANCO):
    tx = texto(txt, "lilita", s, fg)
    im = Image.new("RGBA", (tx.width + 44, tx.height + 10), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((7, 7, im.width - 1, im.height - 1), radius=im.height // 2, fill=MARROM)
    d.rounded_rectangle((0, 0, im.width - 8, im.height - 8), radius=im.height // 2, fill=cor, outline=MARROM, width=6)
    im.alpha_composite(tx, (18, 0))
    return im


@lru_cache(None)
def caixa_resistance():
    im = Image.open(os.path.join(ROOT, "assets", "lista", "the_resistance.png")).convert("RGBA")
    return im.resize((300, round(im.height * 300 / im.width)), Image.LANCZOS)


def instante(v, nome, palavra):
    """tempo do vídeo da 1ª palavra que começa com 'palavra' dentro do trecho 'nome'."""
    tl, _ = TL_V(v)
    for p in tl:
        if p["nome"] != nome:
            continue
        for w0, w1, w in palavras_src(p["src"]):
            if p["a"] - 0.08 <= w0 < p["b"] and w.strip().lower().startswith(palavra):
                return p["t0"] + max(0.0, w0 - p["a"])
    return None


def overlay(v, t):
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    tl, tfim = TL_V(v)
    if t >= tfim:
        tela_final(img, t - tfim)
        return img
    p = next(x for x in tl if x["t0"] <= t < x["t1"] + 1e-6)
    if p["src"] == "MARI":
        cola(img, pilula("@OFFLINEESTAMOS", 44, PETROLEO), PIP_X + PW / 2 + 10, PIP_Y + PH + 70, rot=-2)
        return img
    img.alpha_composite(logo_card(150), (W - 186, 46))
    # crédito de novo quando ele fala o nome da página
    t_q = instante(v, "quem", "offline") or instante(v, "quem_curto", "offline") or instante(v, "g_quem", "offline")
    if t_q and t_q - 0.1 <= t < t_q + 3.2:
        cola(img, pilula("@OFFLINEESTAMOS", 50, PETROLEO), W / 2, Y_PIL, rot=-2, sc=out_back(seg(t, t_q - 0.1, t_q + 0.15)))
    # The Resistance
    t_r = (instante(v, "coracao", "resistance") or instante(v, "g_res1", "resistance"))
    if t_r and t_r - 0.1 <= t < t_r + 3.4:
        u = out_back(seg(t, t_r - 0.1, t_r + 0.2))
        cola(img, caixa_resistance(), 900, 1180, rot=4, sc=u)
    # eventos gratuitos
    t_m = instante(v, "nomes", "joga") or instante(v, "g_eventos2", "joga")
    if t_m and t_m - 0.1 <= t < t_m + 4.5:
        cola(img, pilula("JOGA MAUÁ", 54, LARANJA), W / 2, Y_PIL - 120, rot=-3, sc=out_back(seg(t, t_m - 0.1, t_m + 0.15)))
        t_j = instante(v, "nomes", "junto") or instante(v, "g_eventos2", "junto") or t_m + 1.0
        if t >= t_j - 0.25:
            cola(img, pilula("JOGA JUNTO MAUÁ · @JOGAJUNTOMAUA", 46, PETROLEO), W / 2, Y_PIL, rot=2,
                 sc=out_back(seg(t, t_j - 0.25, t_j)))
    t_g = instante(v, "eventos", "gratuitos") or instante(v, "g_eventos", "gratuitos")
    if t_g and t_g - 0.1 <= t < min(t_g + 2.0, (t_m or 1e9) - 0.15):
        cola(img, pilula("EVENTOS GRATUITOS EM MAUÁ", 54, VERDE), W / 2, Y_PIL, rot=-2, sc=out_back(seg(t, t_g - 0.1, t_g + 0.15)))
    t_s = instante(v, "sabado", "segundo") or instante(v, "g_eventos2", "segundo")
    if t_s and t_s - 0.1 <= t < t_s + 2.6:
        cola(img, pilula("TODO 2º SÁBADO DO MÊS", 54, VERDE), W / 2, Y_PIL, rot=-2, sc=out_back(seg(t, t_s - 0.1, t_s + 0.15)))
    legenda(img, v, t)
    return img


def tela_final(img, lt):
    cola(img, logo_card(380), W / 2, 640, sc=out_back(seg(lt, 0.0, 0.4)))
    a = ease(seg(lt, 0.3, 0.7))
    cola(img, texto("JOGOS CONECTAM.", "lilita", 96, AMARELO, MARROM, 8, 7, MARROM), W / 2, 1000, alpha=a)
    cola(img, texto("Joga Mauá · Joga Junto Mauá (@jogajuntomaua)\nResposta ao vídeo da @offlineestamos", "figtree", 40,
                    BRANCO, MARROM, 3, 3, MARROM, entre=1.35), W / 2, 1170, alpha=a)
    cola(img, texto("@SUAVEZ_BG", "lilita", 64, BRANCO, MARROM, 6, 5, MARROM), W / 2, 1340, alpha=ease(seg(lt, 0.6, 1.0)))


# ---------------------------------------------------------------- vídeo
def _pipe(ent, a, n, vf, w, h):
    p = subprocess.Popen([ffmpeg(), "-loglevel", "error", "-ss", f"{a:.3f}", "-i", ent, "-frames:v", str(n), "-vf", vf,
                          "-an", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
    k, ultimo = 0, None
    while k < n:
        buf = p.stdout.read(w * h * 3)
        if len(buf) < w * h * 3:
            break
        ultimo = np.frombuffer(buf, np.uint8).reshape(h, w, 3)
        yield ultimo
        k += 1
    while k < n and ultimo is not None:
        yield ultimo
        k += 1
    p.stdout.close()
    p.wait()


def ler(src, a, n):
    return _pipe(os.path.join(BR, src + ".mp4"), a, n, f"fps={FPS},scale={W}:{H},{GRADE}", W, H)


# vídeo da Mari em janelinha: só o Reels dela (gravação de tela 1080x2340), sem a barra de notificações, o cabeçalho
# "Reels", os ícones da direita e o nome embaixo
MARI_CROP = (0, 240, 920, 1480)          # x, y, largura, altura no ref.mp4
PW = 500
PH = round(PW * MARI_CROP[3] / MARI_CROP[2])
PIP_X, PIP_Y = 540, 150                  # canto de cima à esquerda da janelinha
# enquanto ela fala, ele continua na tela: a pausa dele depois do "vídeo aqui" em câmera lenta (bruto a 120 q/s)
FUNDO_MARI = ("115508", 19.55)           # (bruto, até onde dá pra usar: depois ele volta a falar)


def ler_mari(a, n):
    x, y, w, h = MARI_CROP
    vf = f"fps={FPS},crop={w}:{h}:{x}:{y},scale={PW}:{PH}:flags=lanczos,unsharp=5:5:0.4"
    return _pipe(REF, a, n, vf, PW, PH)


def ler_lento(src, a, n, vel):
    vf = f"setpts=PTS/{vel:.4f},fps={FPS},scale={W}:{H},{GRADE}"
    return _pipe(os.path.join(BR, src + ".mp4"), a, n, vf, W, H)


@lru_cache(None)
def moldura():
    """borda branca, cantos redondos e sombra da janelinha."""
    b = 12
    im = Image.new("RGBA", (PW + 2 * b + 20, PH + 2 * b + 20), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((14, 14, PW + 2 * b + 13, PH + 2 * b + 13), radius=34, fill=MARROM)
    d.rounded_rectangle((0, 0, PW + 2 * b, PH + 2 * b), radius=34, fill=BRANCO, outline=MARROM, width=6)
    m = Image.new("L", (PW, PH), 0)
    ImageDraw.Draw(m).rounded_rectangle((0, 0, PW - 1, PH - 1), radius=24, fill=255)
    return im, m, b


def com_mari(fundo, mari, u):
    """cola a janelinha (u = 0..1 da entrada) no quadro dele."""
    im = Image.fromarray(fundo).convert("RGBA")
    mol, m, b = moldura()
    j = mol.copy()
    j.paste(Image.fromarray(mari), (b, b), m)
    sc = out_back(u) if u < 1 else 1.0
    cola(im, j.rotate(2, resample=Image.BICUBIC, expand=True), PIP_X + j.width / 2, PIP_Y + j.height / 2, sc=sc)
    return np.asarray(im.convert("RGB"))


CENTRO = (540, 900)       # punch-in ancorado no rosto (ele fica no meio, rosto em y≈900)


def zoom_do(k, p):
    """alterna aberto / fechado a cada corte (esconde o pulo); a Mari fica inteira."""
    if p["src"] == "MARI":
        return 1.0
    if p["nome"] in GRUPO:                   # versão 6: muda só quando muda o assunto
        return 1.0 if GRUPO[p["nome"]] % 2 == 0 else 1.08
    if v_atual[0] >= 4:                      # conversa: o enquadramento só muda entre blocos
        return 1.0 if p["bloco"] % 2 == 0 else 1.08
    return 1.0 if k % 2 == 0 else 1.10


v_atual = [1]


def quadros(v):
    v_atual[0] = v
    tl, tfim = TL_V(v)
    ultimo = None
    ms = [p for p in tl if p["src"] == "MARI"]
    if ms:
        a_f = next(p["b"] for p in tl if p["nome"] == "oi" and p["t1"] <= ms[0]["t0"] + 1e-6 and
                   p["t1"] >= ms[0]["t0"] - 1e-6) if any(p["nome"] == "oi" for p in tl) else 16.5
        d_m = sum(p["n"] for p in ms) / FPS
        vel = min(1.0, (FUNDO_MARI[1] - a_f) / d_m)
        fundo_m = ler_lento(FUNDO_MARI[0], a_f, sum(p["n"] for p in ms), vel)
        if v in CONGELA:      # ele parado: o 1º quadro do que vem depois da Mari (aí é só "despausar")
            prox = next(p for p in tl if p["src"] != "MARI" and p["t0"] >= ms[-1]["t1"] - 1e-6)
            fixo = next(ler(prox["src"], prox["a"], 1))
            fundo_m = iter([fixo] * sum(p["n"] for p in ms))
        t_m0 = ms[0]["t0"]
    for k, p in enumerate(tl):
        if p["src"] == "MARI":
            for i, mari in enumerate(ler_mari(p["a"], p["n"])):
                t = p["t0"] + i / FPS
                fr = next(fundo_m)
                ultimo = fr
                yield com_mari(fr, mari, min(1.0, (t - t_m0) / 0.3))
            continue
        z = zoom_do(k, p)
        antes = ultimo
        for i, fr in enumerate(ler(p["src"], p["a"], p["n"])):
            if z != 1.0:
                cx, cy = CENTRO
                cw, ch = W / z, H / z
                x0 = min(max(cx - cw / 2, 0), W - cw)
                y0 = min(max(cy - ch / 2, 0), H - ch)
                fr = np.asarray(Image.fromarray(fr).resize((W, H), Image.BICUBIC, box=(x0, y0, x0 + cw, y0 + ch)))
            if p.get("funde") and antes is not None and i < 5:      # pausa cortada no meio do bloco: fusão curta
                u = (i + 1) / 6
                fr = (antes.astype(np.float32) * (1 - u) + fr.astype(np.float32) * u).astype(np.uint8)
            ultimo = fr
            yield fr
    base = Image.fromarray(ultimo).filter(ImageFilter.GaussianBlur(22))
    fundo = np.asarray(Image.blend(base, Image.new("RGB", (W, H), PETROLEO), 0.8))
    for _ in range(round(FINAL * FPS) + 2):
        yield fundo


def audio(v, path):
    tl, tfim = TL_V(v)
    dur = tfim + FINAL
    total = np.zeros(int(dur * SR) + SR)
    xf = int(0.012 * SR)
    for p in tl:
        x = voz(p["src"])
        i0, i1 = round(p["a"] * SR), round(p["a"] * SR) + round(p["n"] / FPS * SR)
        s = x[i0:i1].copy()
        if p["src"] == "MARI":
            s *= 0.9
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


def render(v, saida, wav):
    tl, tfim = TL_V(v)
    dur = tfim + FINAL
    p = subprocess.Popen([ffmpeg(), "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                          "-framerate", str(FPS), "-i", "-", "-i", wav, "-c:v", "libx264", "-crf", "20", "-preset", "medium",
                          "-tune", "film", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags",
                          "+faststart", saida], stdin=subprocess.PIPE)
    for n, fr in enumerate(quadros(v)):
        t = n / FPS
        if t >= dur:
            break
        im = Image.fromarray(fr).convert("RGBA")
        im.alpha_composite(overlay(v, t))
        p.stdin.write(im.convert("RGB").tobytes())
    p.stdin.close()
    p.wait()
    print("ok", saida, f"{dur:.1f} s", os.path.getsize(saida) // 1024 ** 2, "MB", flush=True)


@lru_cache(None)
def TL_V(v):
    return linha(v)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--v", type=int, default=1)
    ap.add_argument("--frame", type=float, nargs="*")
    ap.add_argument("--texto", action="store_true", help="só imprime o texto de cada versão e a duração")
    a = ap.parse_args()
    os.makedirs(OUT, exist_ok=True)
    tl, tfim = TL_V(a.v)
    if a.texto:
        print(f"v{a.v}: {tfim + FINAL:.1f} s")
        print(" ".join(w[2] for w in palavras_tl(a.v)))
        return
    if a.frame:
        alvo = {round(x * FPS): x for x in a.frame}
        ims = {}
        for n, fr in enumerate(quadros(a.v)):
            if n in alvo:
                im = Image.fromarray(fr).convert("RGBA")
                im.alpha_composite(overlay(a.v, n / FPS))
                ims[n] = im.convert("RGB")
            if len(ims) == len(alvo):
                break
        folha([ims[k] for k in sorted(ims)], os.path.join(OUT, "frames_offline.jpg"))
        return
    wav = os.path.join(OUT, f"offline_v{a.v}.wav")
    audio(a.v, wav)
    render(a.v, os.path.join(OUT, f"offline_v{a.v}.mp4"), wav)


if __name__ == "__main__":
    main()
