#!/usr/bin/env python3
"""Vídeos GRAVADOS de 28/nov/2026: Erik e Jéssica jogando SINTONIA (brutos/nov28/204526.mp4) e F.D.P. PINTA COMO EU
PINTO (203014.mp4). Pedido: "edita legal, dinâmico, deixa a gente engraçado; as informações (cartas) MAIORES pra ler;
cuidado com os sons pra nenhum ficar estourado". 2 vídeos de cada jogo:

  encontro  Sintonia: "ENCONTRO RUIM × BOM" → "foi genérico?!", "10 anos juntos e só agora descobri"
  katniss   Sintonia: "VILÃ × HEROÍNA" → "a mãe da Katniss" (carona no filme novo de Jogos Vorazes)
  leite     F.D.P.: "churrasco vegetariano" e "tirar leite de pedra" (zoom nos desenhos)
  sereia    F.D.P.: "sereia pulando de bungee jump" e o meme do gato

Corte: só os trechos escolhidos (PLANOS), silêncio > 0,35 s vira 0,18 s (energia), punch-in alternado; cartas, pistas e
desenhos em tamanho grande no alto (parede livre); legenda por frase (texto revisado à mão, o Whisper erra muito);
som: voz com EQ leve + trilha bem baixa + 2 passadas de loudnorm LINEAR a −15,5 LUFS com pico −2 dB (nada estoura).

    /usr/bin/python3 nov28.py encontro --frame 1 5 20
    /usr/bin/python3 nov28.py encontro|katniss|leite|sereia|todos
"""
import json
import math
import os
import subprocess
import sys
import wave
from functools import lru_cache

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

ROOT = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(ROOT)
for p in ("assinatura-reels", "becas-reels", "comum"):
    sys.path.insert(0, os.path.join(REPO, p))
import estilo as E  # noqa: E402
import imageio_ffmpeg  # noqa: E402

FF = imageio_ffmpeg.get_ffmpeg_exe()
BR = os.path.join(ROOT, "brutos", "nov28")
OUT = os.path.join(ROOT, "out")
W, H, FPS, SR = 1080, 1920, 30, 44100
MAR, PET, LAR, AMA = E.MARROM, E.PETROLEO, E.LARANJA, E.AMARELO
BRANCO = (255, 255, 255)
VERM = (214, 52, 60)
ROXO = (110, 70, 170)

# ------------------------------------------------------------------------------------------------ roteiro dos 4 vídeos
SINTONIA = ("SINTONIA", "Um vê o alvo escondido e dá UMA pista.\nO outro gira o ponteiro pra chegar perto!")
FDP = ("F.D.P. PINTA COMO EU PINTO", "Tira uma carta, desenha em 30 segundos\ne o outro tem que adivinhar!")

VIDEOS = {
    "encontro": dict(
        bruto="204526", regras=SINTONIA,
        gancho="10 ANOS JUNTOS E ELA ACHOU\nNOSSO ENCONTRO \"GENÉRICO\"?!",
        planos=[(153.6, 197.2), (208.2, 243.2)],
        cartas=[(153.6, 176.0, "ENCONTRO RUIM", "ENCONTRO BOM")],
        tags=[(165.0, 168.6, "GENÉRICO?!", VERM), (179.4, 182.0, "TEM ALGUM ADVOGADO AÍ?", PET),
              (208.4, 214.0, "A PISTA: CINEMA", ROXO), (220.6, 224.6, "10 ANOS JUNTOS... E SÓ AGORA?!", VERM),
              (240.2, 243.2, "FUI MELHOR QUE VOCÊ!", PET)],
        subs=[(154.1, 156.7, "Encontro ruim... encontro bom."),
              (158.6, 162.7, "Se falar que nosso encontro foi ruim..."),
              (165.0, 165.8, "Foi genérico."), (166.5, 168.1, "Genérico?! Nosso encontro?"),
              (171.3, 172.9, "Olha pra lá."), (177.1, 179.1, "Se falar que foi genérico, eu quero o divórcio!"),
              (184.5, 188.2, "Do jeito que eu falei, já entreguei a paçoca."), (196.1, 196.9, "Ai, Jesus."),
              (208.6, 215.4, "Encontro bom... cinema é tipo duas horas, duas horas e meia..."),
              (215.9, 217.2, "Encontro bom. Eu gosto."),
              (218.0, 220.1, "Acho que você não gosta de encontro em cinema, né?"),
              (220.8, 223.3, "10 anos juntos e só agora eu tô descobrindo!"),
              (230.5, 233.0, "Vou deixar assim: nem muito bom, nem muito ruim.")],
        pergunta="E aí, cinema é encontro bom ou ruim? Comenta!"),
    "katniss": dict(
        bruto="204526", regras=SINTONIA,
        gancho="A MÃE DA KATNISS:\nVILÃ OU HEROÍNA?",
        planos=[(25.0, 47.5), (47.5, 57.6, True), (57.6, 129.0)],   # 47,5–57,6: "deixa eu mostrar pra galera" + ele mostra
        cartas=[(25.0, 50.0, "VILÃ / VILÃO", "HEROÍNA / HERÓI")],
        tags=[(52.0, 57.6, "O ALVO SECRETO!", VERM), (68.4, 74.0, "A PISTA: A MÃE DA KATNISS", ROXO), (80.2, 82.0, "MARAVILHOSA?!", VERM),
              (116.2, 118.2, "ELA NÃO FEZ NADA!", VERM), (118.4, 121.0, "EU GOSTO DELA, TADINHA!", PET)],
        subs=[(25.4, 28.5, "Vilã e vilão, herói e heroína."), (47.7, 48.7, "Opa, deixa eu mostrar pra galera."),
              (57.7, 61.1, "Tô com Jogos Vorazes na cabeça... vou tentar ir por aí."),
              (62.4, 69.6, "Eu vou de... a mãe da Katniss."),
              (75.3, 79.3, "Eu acho ela maravilhosa. Acho que ela é muito heroína."), (80.3, 80.8, "Maravilhosa?"),
              (82.8, 88.8, "Porque apesar de ser reprimida, depois ela ajuda a Katniss..."),
              (91.6, 93.0, "Ah, mas ela tem que ajudar."), (93.6, 95.7, "Não, eu gosto dela! / Tá bom, tá bom."),
              (95.9, 102.0, "Vou botar mais ou menos aqui."), (109.8, 110.6, "Quantos pontos?"),
              (113.4, 114.7, "Ah, sou péssima."), (116.3, 117.7, "Ela não fez nada!"),
              (118.5, 120.9, "Não, eu gosto dela, tadinha!"), (121.1, 122.3, "Tadinha, meu c#*%!"),
              (127.5, 128.7, "Coloca aí se você gosta dela.")],
        pergunta="A mãe da Katniss: vilã ou heroína? Comenta!"),
    "leite": dict(
        bruto="203014", regras=FDP,
        gancho="VOCÊ ADIVINHARIA\nESSE DESENHO?",
        planos=[(50.0, 63.2), (95.2, 98.6), (102.0, 109.6), (110.6, 132.0), (179.4, 216.0)],
        desenhos=[(96.0, 109.6, 100.6, (360, 900, 720, 1270)), (111.0, 121.5, 112.3, (200, 760, 620, 1110)), (185.0, 200.0, 186.0, (380, 940, 760, 1300))],
        tags=[(50.2, 56.0, "30 SEGUNDOS PRA DESENHAR!", PET), (105.8, 109.6, "ERA: PROCURAR PELO EM OVO", ROXO), (124.4, 128.4, "ERA: CHURRASCO VEGETARIANO", ROXO),
              (179.6, 183.0, "\"VOCÊ NÃO VAI DESCOBRIR JAMAIS\"", PET), (202.8, 207.4, "ERA: TIRAR LEITE DE PEDRA", ROXO),
              (207.6, 210.6, "...ISSO ERA PRA SER UMA MAMADEIRA", VERM)],
        subs=[(50.0, 63.1, "Escolhe uma das opções: são 30 segundos pra desenhar. Vai!"),
              (95.4, 96.8, "Vou mostrar o meu desenho, então."), (104.4, 105.8, "Esse é o meu desenho."),
              (105.9, 108.0, "Ah... procurar pelo em ovo?"), (108.4, 109.4, "É isso!"),
              (116.6, 119.9, "Puxa... a cenoura tá assando?"),
              (121.4, 124.5, "Cenoura assada? Vou dar uma dica: churrasco vegetariano."),
              (125.1, 128.3, "Churrasco vegetariano... e não é nenhum ditado."), (131.2, 131.8, "Vai, pegou!"),
              (179.6, 186.5, "Você não vai descobrir isso aqui jamais. Esse é o meu desenho."),
              (191.4, 194.0, "Já vai... você vai saber o que é isso."),
              (198.3, 202.8, "Nossa, não faço ideia. / Tá bom, vai ficar sem saber."),
              (202.8, 209.9, "Tirar leite de pedra! Isso aqui era pra ser uma mamadeira."),
              (211.1, 212.4, "Gostou não?"), (214.9, 215.8, "Eu perdi minha perninha.")],
        pergunta="Qual desses desenhos você ia acertar? Comenta!"),
    "sereia": dict(
        bruto="203014", regras=FDP,
        gancho="UMA SEREIA PULANDO\nDE BUNGEE JUMP?!",
        planos=[(224.8, 265.6), (317.8, 369.0)],
        desenhos=[(319.0, 331.0, 319.6, (360, 940, 740, 1300))],
        tags=[(238.6, 243.0, "BUNGEE JUMP?!", VERM), (246.0, 249.0, "ISSO NEM EXISTE!", PET),
              (327.2, 331.8, "CASA COM GATO?", ROXO), (344.2, 348.0, "É UM MEME!", VERM),
              (348.0, 350.6, "ESSE AÍ NÃO É GATO!", PET)],
        subs=[(225.2, 226.8, "É uma sereia?"),
              (230.1, 237.4, "Pescando uma sereia? Não... O que é isso aqui? Uma vara? Não. Uma forca? Não."),
              (238.6, 248.2, "A cordinha amarrada no... Bungee jump? Uma sereia pulando de bungee jump? Isso nem existe!"),
              (250.9, 255.4, "Como se sereia existisse..."),
              (257.1, 262.2, "Nunca viu uma sereia pulando de bungee jump?"),
              (318.2, 319.7, "Isso aqui é o meu."), (324.5, 326.7, "Dá pra ver, eu consigo ver."),
              (327.3, 331.7, "Quem não tem uma casa com gato? / Casa com gato?"),
              (332.6, 334.9, "Nossa, mas esse é totalmente louco."),
              (344.3, 347.9, "É um meme! / Meme? Com gato?"),
              (348.0, 350.3, "Esse aqui não é gato, essa é a questão."),
              (351.6, 354.4, "É o coelho e um homenzinho..."), (367.7, 368.7, "Nossa, você viajou.")],
        pergunta="Sereia de bungee jump existe? Comenta!"),
    "nemo": dict(
        bruto="204526", regras=SINTONIA,
        gancho="O NEMO É INTROVERTIDO\nOU EXTROVERTIDO?",
        planos=[(405.8, 410.5), (420.6, 435.0), (444.8, 494.0), (502.0, 512.0)],  # 29/nov: sem a 1ª leitura; com a abertura
        cartas=[(405.8, 420.0, "INTROVERTIDO", "EXTROVERTIDO")],
        tags=[(421.0, 425.6, "MEMÓRIA DE PEIXE-PALHAÇO?", ROXO), (428.8, 434.0, "(ESSA ERA A DORY, NÉ?)", VERM),
              (445.0, 453.2, "A PISTA: NEMO", ROXO), (453.2, 457.0, "PIPA AVOADA!", PET), (470.8, 475.8, "HORA DA VERDADE...", VERM), (502.0, 512.0, "E O RESULTADO...", VERM)],
        subs=[(407.5, 409.0, "Introvertido e extrovertido."),
              (421.0, 424.9, "Não sei... minha memória é de peixe-palhaço."),
              (428.8, 434.1, "Peixe-palhaço tem memória boa?"),
              (445.1, 453.2, "Você falou de Dory... aí eu vou falar: o Nemo."),
              (453.2, 462.4, "O Nemo é pipa solta, pipa avoada... extrovertido!"),
              (463.2, 468.3, "Ele é bem extrovertido. Não vou virar tudo porque ele ainda é criança."),
              (477.4, 488.0, "Tem uma hora que eles só se enturmam quando o cara fala assim:"),
              (488.0, 493.0, "\"Você não vai conseguir entrar naquele cano e pegar a pedrinha...\"")],
        pergunta="E aí, o Nemo é introvertido ou extrovertido? Comenta!"),
    "lula": dict(
        bruto="203014", regras=FDP,
        gancho="QUANTO TEMPO VOCÊ LEVARIA\nPRA ACERTAR ESSE DESENHO?",
        planos=[(369.4, 438.3)],
        desenhos=[(370.4, 392.0, 371.2, (130, 790, 610, 1160))],
        tags=[(378.2, 381.4, "É O LULA?", ROXO), (385.1, 389.9, "PERDEU O DEDO!", VERM), (411.0, 412.4, "FALEI 30 COISAS!", PET),
              (417.0, 418.2, "DEDO DECAPITADO?!", VERM), (422.4, 427.0, "ERA: O MINDINHO DO LULA!", ROXO)],
        subs=[(374.4, 376.6, "Foca mais na coisa..."), (378.2, 381.2, "É o Lula? É o Lula?"),
              (382.1, 383.9, "Ele é o Lula. / Ele é o Lula?"), (385.1, 386.1, "Perdeu o dedo."),
              (387.6, 389.9, "Quatro pra cima... o dedo caiu."), (395.2, 395.8, "Desdedado."),
              (397.4, 398.2, "Presidente da República."), (398.6, 401.9, "Não. Vai diminuindo... foca nas coisas pequenas."),
              (402.8, 404.9, "Mão. Mão de quatro. Quatro dedos."), (406.2, 408.3, "Não. / Perdeu o dedo. O dedo cortado."),
              (409.1, 411.9, "Mais ou menos ali. / Do quê? Falei 30 coisas!"), (415.4, 418.0, "O dedo decepado. O dedo decapitado."),
              (418.2, 420.0, "Que dedo tá faltando? / Mindinho."), (420.5, 422.1, "Sem mindinho. / De quem?"),
              (422.5, 424.3, "Mindinho do Lula! / Isso!"), (429.9, 434.3, "O mindinho do Lula... já é bem difícil.")],
        pergunta="Você acertaria esse desenho? Comenta!"),
}
T_FIM = 3.2   # tela final


# ------------------------------------------------------------------------------------------------ corte por energia
@lru_cache(None)
def audio_bruto(nome):
    raw = subprocess.run([FF, "-v", "error", "-i", os.path.join(BR, nome + ".mp4"), "-ac", "1", "-ar", str(SR),
                          "-f", "f32le", "-"], capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.float32)


def trechos(nome, planos, gap_max=0.22, gap_novo=0.08):
    """Dentro de cada plano, encolhe as pausas longas (sem voz) para gap_novo."""
    a = audio_bruto(nome)
    hop = int(SR * 0.02)
    out = []
    for pl in planos:
        p0, p1 = pl[0], pl[1]
        if len(pl) > 2 and pl[2]:          # trecho inteiro (sem cortar pausas)
            out.append((p0, p1))
            continue
        seg = a[int(p0 * SR):int(p1 * SR)]
        n = len(seg) // hop
        rms = np.sqrt((seg[:n * hop].reshape(n, hop) ** 2).mean(1) + 1e-12)
        db = 20 * np.log10(rms)
        piso = np.percentile(db, 15)
        voz = db > max(piso + 9, -48)
        voz = np.convolve(voz, np.ones(9), "same") > 0   # 0,18 s de folga
        i = 0
        cur = p0
        while i < n:
            if not voz[i]:
                j = i
                while j < n and not voz[j]:
                    j += 1
                dur = (j - i) * 0.02
                if dur > gap_max and i > 0 and j < n:
                    meio = p0 + i * 0.02 + gap_novo / 2
                    out.append((cur, meio))
                    cur = p0 + j * 0.02 - gap_novo / 2
                i = j
            else:
                i += 1
        out.append((cur, p1))
    return [(s0, s1) for s0, s1 in out if s1 - s0 > 0.08]


def mapa(ks):
    """Lista (src0, src1, out0)."""
    m, t = [], 0.0
    for s0, s1 in ks:
        m.append((s0, s1, t))
        t += s1 - s0
    return m, t


def src2out(m, ts):
    for s0, s1, o in m:
        if ts < s1:
            return o + max(0.0, ts - s0)
    s0, s1, o = m[-1]
    return o + (s1 - s0)


# ------------------------------------------------------------------------------------------------ cabelo do Erik
# Pedido dele: "tira esses fios malucos". Os fios que escapam da silhueta da cabeça contra a parede clara são apagados
# (abertura morfológica da silhueta + inpaint com a parede), só acima da linha dos olhos e fora do rosto.
@lru_cache(None)
def rostos(nome):
    """Rosto do Erik (o da direita) a 5 q/s no vídeo todo; cache em out/_rostos_<nome>.json."""
    import cv2
    arq = os.path.join(OUT, f"_rostos_{nome}.json")
    if os.path.exists(arq):
        return {float(k): v for k, v in json.load(open(arq)).items()}
    cas = cv2.CascadeClassifier(cv2.data.haarcascades + "haarcascade_frontalface_default.xml")
    pr = subprocess.Popen([FF, "-v", "error", "-i", os.path.join(BR, nome + ".mp4"), "-vf", "fps=5,scale=540:960",
                           "-f", "rawvideo", "-pix_fmt", "gray", "-"], stdout=subprocess.PIPE)
    res, i = {}, 0
    while True:
        raw = pr.stdout.read(540 * 960)
        if len(raw) < 540 * 960:
            break
        g = np.frombuffer(raw, np.uint8).reshape(960, 540)
        fs = [f for f in cas.detectMultiScale(g, 1.1, 5, minSize=(60, 60)) if f[0] + f[2] / 2 > 270]
        if len(fs):
            x, y, w, h = max(fs, key=lambda f: f[2])
            res[round(i / 5, 2)] = [int(x * 2), int(y * 2), int(w * 2), int(h * 2)]
        i += 1
    json.dump(res, open(arq, "w"))
    return res


def rosto_em(nome, t):
    r = rostos(nome)
    ks = sorted(r)
    if not ks:
        return None
    import bisect
    i = bisect.bisect_left(ks, t)
    viz = [k for k in ks[max(0, i - 2):i + 2] if abs(k - t) <= 1.5]
    if not viz:
        return None
    a = [k for k in viz if k <= t]
    b = [k for k in viz if k >= t]
    if a and b and a[-1] != b[0]:
        u = (t - a[-1]) / (b[0] - a[-1])
        return [r[a[-1]][j] * (1 - u) + r[b[0]][j] * u for j in range(4)]
    return r[min(viz, key=lambda k: abs(k - t))]


CABELO = False  # 29/nov: ele achou o efeito ruim → desligado


def cabelo(img, nome, t):
    if not CABELO:
        return img
    import cv2
    f = rosto_em(nome, t)
    if f is None:
        return img
    x, y, w, h = f
    arr = np.asarray(img)[:, :, ::-1].copy()
    x0, x1 = max(0, int(x - 0.6 * w)), min(W, int(x + w * 1.6))
    y0, y1 = max(0, int(y - 0.95 * h)), min(H, int(y + 0.45 * h))
    if x1 - x0 < 50 or y1 - y0 < 50:
        return img
    roi = arr[y0:y1, x0:x1]
    L = cv2.GaussianBlur(cv2.cvtColor(roi, cv2.COLOR_BGR2LAB)[:, :, 0].astype(np.float32), (3, 3), 0)
    topo = np.percentile(L[:max(4, int(0.12 * h))], 70, axis=0)
    cab = (L < topo[None, :] - 13).astype(np.uint8)
    n_, lab, st, _ = cv2.connectedComponentsWithStats(cab)
    if n_ > 1:
        cab = (lab == 1 + np.argmax(st[1:, cv2.CC_STAT_AREA])).astype(np.uint8)
    k = int(w * 0.17) | 1
    lisa = cv2.morphologyEx(cab, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k, k)))
    tirar = (cab > 0) & (lisa == 0)
    yy, xx = np.mgrid[0:roi.shape[0], 0:roi.shape[1]]
    cx, cy = (x + w / 2) - x0, (y + h / 2) - y0
    tirar &= ~((((xx - cx) / (0.58 * w)) ** 2 + ((yy - cy) / (0.62 * h)) ** 2) < 1)
    tirar &= yy < cy + 0.1 * h
    if not tirar.any():
        return img
    m = cv2.dilate(tirar.astype(np.uint8) * 255, np.ones((7, 7), np.uint8))
    pint = cv2.inpaint(roi, m, 6, cv2.INPAINT_TELEA).astype(np.float32)
    a = cv2.GaussianBlur(m.astype(np.float32) / 255, (9, 9), 0)[..., None]
    arr[y0:y1, x0:x1] = (roi * (1 - a) + pint * a).astype(np.uint8)
    return Image.fromarray(arr[:, :, ::-1])


# ------------------------------------------------------------------------------------------------ luz roxa (REJEITADA 29/nov: "ficou ruim"; não usada)
# Parede clara vira roxo/magenta com brilho no alto à direita (cara de quarto com LED), sombras levemente roxas,
# luz de recorte magenta pela direita e vinheta. A pele fica natural (só a parede clara e pouco saturada muda).
@lru_cache(None)
def _luz_fixos():
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    gx, gy = xx / W, yy / H
    c1, c2, c3 = np.array([0.33, 0.24, 0.42]), np.array([0.56, 0.40, 0.70]), np.array([0.86, 0.66, 0.86])
    k = np.clip(0.55 * gx + 0.25 * (1 - gy), 0, 1)[..., None]
    cor = c1 * (1 - k) + c2 * k
    brilho = np.exp(-(((xx - W * 0.78) / (W * 0.35)) ** 2 + ((yy - H * 0.18) / (H * 0.18)) ** 2))[..., None]
    cor = (cor * (1 - 0.5 * brilho) + c3 * 0.5 * brilho).astype(np.float32)
    alto = np.clip((1150 - yy) / 250, 0, 1).astype(np.float32)
    rim = (np.clip((xx - W * 0.55) / (W * 0.45), 0, 1)[..., None] ** 2 * np.array([0.05, 0.0, 0.06])).astype(np.float32)
    vin = np.clip(1 - 0.22 * (((xx - W / 2) / (W * 0.75)) ** 2 + ((yy - H * 0.45) / (H * 0.75)) ** 2), 0.6, 1)
    return cor, alto, rim, vin[..., None].astype(np.float32)


def luz_roxa(img):
    import cv2
    rgb = np.asarray(img.convert("RGB"))
    cor, alto, rim, vin = _luz_fixos()
    f = rgb.astype(np.float32) / 255
    hsv = cv2.cvtColor(rgb, cv2.COLOR_RGB2HSV)
    S, V = hsv[..., 1].astype(np.float32) / 255, hsv[..., 2].astype(np.float32) / 255
    parede = np.clip((V - 0.55) / 0.2, 0, 1) * np.clip((0.28 - S) / 0.15, 0, 1) * alto
    parede = cv2.GaussianBlur(parede, (0, 0), 3)[..., None]
    lum = f.mean(2, keepdims=True)
    parede = parede * 0.78                                   # mantém um pouco da parede real (menos artificial)
    out = f * (1 - parede) + cor * (0.62 + 0.5 * lum) * parede
    out = np.clip((out - 0.5) * 1.04 + 0.5, 0, 1)
    out += (1 - out.mean(2, keepdims=True)) ** 2 * np.array([0.03, 0.0, 0.048], np.float32)
    out[..., 0] *= 1.02
    out = np.clip(out + rim * (1 - parede), 0, 1) * vin
    return Image.fromarray((out * 255).astype(np.uint8))


# ------------------------------------------------------------------------------------------------ peças gráficas
def centro(img, im, cx, cy):
    img.alpha_composite(im, (int(cx - im.width / 2), int(cy - im.height / 2)))


@lru_cache(None)
def carta_espectro(esq, dir_):
    """A carta do Sintonia GRANDE: os dois extremos com seta."""
    w, h = 980, 250
    c = E.bloco(w, h, (255, 250, 238), raio=36, ow=8, sombra=14).copy()
    d = ImageDraw.Draw(c)
    d.rounded_rectangle((24, 24, w / 2 - 6, h - 24), 26, fill=(244, 136, 37))
    d.rounded_rectangle((w / 2 + 6, 24, w - 24, h - 24), 26, fill=(28, 124, 150))
    for x0, x1, txt in ((24, w / 2 - 6, esq), (w / 2 + 6, w - 24, dir_)):
        f = E.lilita(64)
        while d.textlength(txt, font=f) > (x1 - x0) - 50:
            f = E.lilita(f.size - 2)
        d.text(((x0 + x1) / 2, h / 2), txt, font=f, fill=BRANCO, anchor="mm", stroke_width=4, stroke_fill=MAR)
    d.polygon([(w / 2 - 34, h / 2), (w / 2 - 6, h / 2 - 26), (w / 2 - 6, h / 2 + 26)], fill=MAR)
    d.polygon([(w / 2 + 34, h / 2), (w / 2 + 6, h / 2 - 26), (w / 2 + 6, h / 2 + 26)], fill=MAR)
    sel = E.pilula("A CARTA", 34, MAR, BRANCO, fonte_titulo=True)
    out = Image.new("RGBA", (w + 20, h + sel.height // 2 + 20), (0, 0, 0, 0))
    out.alpha_composite(c, (10, sel.height // 2))
    out.alpha_composite(sel, ((out.width - sel.width) // 2, 0))
    return out


@lru_cache(None)
def tag(txt, cor):
    f = E.lilita(66)
    d = ImageDraw.Draw(Image.new("L", (1, 1)))
    while d.textlength(txt, font=f) > 940:
        f = E.lilita(f.size - 2)
    return E.pilula(txt, f.size, cor, BRANCO, fonte_titulo=True)


@lru_cache(None)
def caixa_regras(titulo, txt):
    tx = E.texto(txt, 44, MAR, 800, larg_max=920, entre=1.15)
    w, h = 980, tx.height + 150
    c = E.bloco(w, h, (255, 250, 238), raio=36, ow=8, sombra=14).copy()
    d = ImageDraw.Draw(c)
    f = E.lilita(60)
    while d.textlength(titulo, font=f) > w - 80:
        f = E.lilita(f.size - 2)
    d.text((w / 2, 62), titulo, font=f, fill=LAR, anchor="mm", stroke_width=4, stroke_fill=MAR)
    c.alpha_composite(tx, ((w - tx.width) // 2, 112))
    return c


@lru_cache(None)
def gancho_img(txt):
    return E.titulo(txt, 88, AMA, larg_max=1000)


@lru_cache(None)
def legenda(txt):
    f = E.lilita(54)
    d = ImageDraw.Draw(Image.new("L", (1, 1)))
    palavras, linhas, cur = txt.split(), [], ""
    for p in palavras:
        t = (cur + " " + p).strip()
        if d.textlength(t, font=f) > 940 and cur:
            linhas.append(cur)
            cur = p
        else:
            cur = t
    linhas.append(cur)
    linhas = linhas[-3:]
    lh = 66
    im = Image.new("RGBA", (W, lh * len(linhas) + 30), (0, 0, 0, 0))
    dd = ImageDraw.Draw(im)
    for k, l in enumerate(linhas):
        dd.text((W / 2, 15 + lh * k + lh / 2), l, font=f, fill=BRANCO, anchor="mm", stroke_width=7, stroke_fill=(20, 12, 8))
    return im


@lru_cache(None)
def desenho_zoom(nome, t, box):
    """Recorte do desenho num quadro parado, ampliado numa moldura branca (pedido: 'deixa ele maiorzão')."""
    raw = subprocess.run([FF, "-v", "error", "-ss", str(t), "-i", os.path.join(BR, nome + ".mp4"), "-frames:v", "1",
                          "-vf", f"scale={W}:{H}", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                         capture_output=True, check=True).stdout
    im = Image.frombytes("RGB", (W, H), raw).crop(box)
    k = 640 / im.width
    im = im.resize((640, int(im.height * k)), Image.LANCZOS).filter(ImageFilter.UnsharpMask(2, 80, 3))
    m = 22
    p = Image.new("RGBA", (im.width + 2 * m, im.height + 2 * m + 70), (255, 255, 255, 255))
    p.paste(im, (m, m))
    d = ImageDraw.Draw(p)
    d.rectangle((0, 0, p.width - 1, p.height - 1), outline=MAR, width=6)
    d.text((p.width / 2, im.height + m + 36), "O DESENHO:", font=E.lilita(46), fill=MAR, anchor="mm")
    sh = Image.new("RGBA", (p.width + 24, p.height + 24), (0, 0, 0, 0))
    ImageDraw.Draw(sh).rectangle((14, 16, p.width + 14, p.height + 16), fill=MAR + (170,))
    sh = sh.filter(ImageFilter.GaussianBlur(5))
    sh.alpha_composite(p)
    return sh.rotate(-2, expand=True, resample=Image.BICUBIC)


@lru_cache(None)
def logo():
    return E.logo(150)


def surge(t, t0, d=0.22):
    if t < t0:
        return 0.0, 0.0
    u = min(1.0, (t - t0) / d)
    s = 1 + 0.25 * math.sin(math.pi * u) * (1 - u) if u < 1 else 1.0
    return min(1.0, u * 2.5), 0.6 + 0.4 * u if u < 1 else s


def poe(img, im, cx, cy, t, t0, rot=0.0):
    a, s = surge(t, t0)
    if a <= 0:
        return
    E.cola(img, im, cx, cy, rot, s, a)


# ------------------------------------------------------------------------------------------------ render
def zoom_plano(img, k, ts, cfg):
    """Punch-in alternado por pedaço (ancorado no alto, onde estão os rostos)."""
    z = (1.0, 1.09, 1.03, 1.14)[k % 4]
    if z == 1.0:
        return img
    w, h = W / z, H / z
    x0, y0 = (W - w) / 2, (H - h) * 0.35
    return img.resize((W, H), Image.BICUBIC, box=(x0, y0, x0 + w, y0 + h))


def compor(img, ts, t, cfg, m, dur):
    ov = []
    if t < 3.0:   # gancho já no 1º quadro
        centro(img, gancho_img(cfg["gancho"]), W / 2, 270)
    elif t < 7.5 and not any(a <= ts < b for a, b, *_ in cfg.get("desenhos", [])):
        poe(img, caixa_regras(*cfg["regras"]), W / 2, 300, t, 3.0, -1)
    for a, b, esq, dir_ in cfg.get("cartas", []):
        if a <= ts < b and t >= 7.5:
            poe(img, carta_espectro(esq, dir_), W / 2, 260, t, max(7.5, src2out(m, a)))
    for a, b, tsrc, box in cfg.get("desenhos", []):
        if a <= ts < b:
            poe(img, desenho_zoom(cfg["bruto"], tsrc, box), W / 2, 420, t, src2out(m, a), -2)
    for a, b, txt, cor in cfg.get("tags", []):
        if a <= ts < b:
            poe(img, tag(txt, cor), W / 2, 1270, t, src2out(m, a), (-2, 2)[int(a) % 2])
    for a, b, txt in cfg.get("subs", []):
        if a - 0.1 <= ts < b + 0.35:
            lg = legenda(txt)
            img.alpha_composite(lg, (0, 1560 - lg.height // 2))
            break
    img.alpha_composite(logo(), (W - 180, 40))
    return img


def tela_final(base, t, t0, cfg):
    img = base.filter(ImageFilter.GaussianBlur(18)).convert("RGBA")
    img.alpha_composite(Image.new("RGBA", (W, H), (20, 12, 8, 150)))
    poe(img, E.titulo(cfg["pergunta"].replace("? ", "?\n"), 80, AMA, larg_max=980), W / 2, 700, t, t0)
    poe(img, E.logo(320), W / 2, 1120, t, t0 + 0.25)
    poe(img, E.pilula("@suavez_bg · jogos de tabuleiro em Mauá e ABC", 36, BRANCO, MAR, fonte_titulo=True),
        W / 2, 1360, t, t0 + 0.45)
    return img


def render(nome):
    cfg = VIDEOS[nome]
    ks = trechos(cfg["bruto"], cfg["planos"])
    m, dur = mapa(ks)
    total = dur + T_FIM
    os.makedirs(OUT, exist_ok=True)
    wav = os.path.join(OUT, f"nov28_{nome}.wav")
    som(cfg, ks, m, dur, total, wav)
    vid = os.path.join(OUT, f"nov28_{nome}_bruto.mp4")
    wr = subprocess.Popen([FF, "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r",
                           str(FPS), "-i", "-", "-i", wav, "-map", "0:v", "-map", "1:a", "-c:v", "libx264", "-crf", "19",
                           "-preset", "medium", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-shortest",
                           "-movflags", "+faststart", vid], stdin=subprocess.PIPE)
    fi = 0
    ultimo = None
    vf = (f"scale={W}:{H},fps={FPS},hqdn3d=2:2:3:3,eq=contrast=1.03:saturation=1.04:gamma=1.02,"
          "unsharp=5:5:0.35")
    for k, (s0, s1, o) in enumerate(m):
        n_alvo = int(round((o + s1 - s0) * FPS)) - fi
        if n_alvo <= 0:
            continue
        rd = subprocess.Popen([FF, "-v", "error", "-ss", f"{s0:.3f}", "-t", f"{s1 - s0 + 0.2:.3f}", "-i",
                               os.path.join(BR, cfg["bruto"] + ".mp4"), "-vf", vf, "-f", "rawvideo", "-pix_fmt",
                               "rgb24", "-"], stdout=subprocess.PIPE)
        for j in range(n_alvo):
            raw = rd.stdout.read(W * H * 3)
            if len(raw) == W * H * 3:
                ultimo = Image.frombytes("RGB", (W, H), raw)
            t = fi / FPS
            ts = s0 + j / FPS
            img = zoom_plano(cabelo(ultimo, cfg["bruto"], ts), k, ts, cfg).convert("RGBA")
            img = compor(img, ts, t, cfg, m, dur)
            wr.stdin.write(img.convert("RGB").tobytes())
            fi += 1
        rd.stdout.close()
        rd.kill()
    base = ultimo
    while fi < int(total * FPS):
        t = fi / FPS
        wr.stdin.write(tela_final(base, t, dur, cfg).convert("RGB").tobytes())
        fi += 1
    wr.stdin.close()
    wr.wait()
    final = os.path.join(OUT, f"nov28_{nome}_final.mp4")
    loudnorm(vid, final)
    print("ok", nome, round(total, 1), final)


# ------------------------------------------------------------------------------------------------ som
def pop(f=880, d=0.12):
    t = np.arange(int(SR * d)) / SR
    return np.sin(2 * np.pi * f * t * (1 + 0.6 * np.exp(-t * 30))) * np.exp(-t * 28)


def trilha(dur):
    """Base leve (pizzicato + baixo) bem baixinha: não briga com a voz."""
    import sons as S
    return S.musica_cafe(dur + 0.5)[: int(dur * SR)]


def abafa_ruidos(x, red_db=-14.0, prot=None):
    """Abaixa os barulhos do jogo (peças batendo na mesa, catraca do disco girando): som curto, forte e SEM tom
    (espectro "chato") que salta acima do nível da voz. Voz tem harmônicos (espectro com picos) e não é tocada."""
    hop, nfft = 441, 1024                      # 10 ms
    n = (len(x) - nfft) // hop
    if n <= 0:
        return x
    idx = np.arange(nfft)[None, :] + hop * np.arange(n)[:, None]
    fr = x[idx] * np.hanning(nfft)
    mag = np.abs(np.fft.rfft(fr, axis=1))[:, 8:370] + 1e-9          # ~350 Hz a 16 kHz
    plano = np.exp(np.mean(np.log(mag), 1)) / np.mean(mag, 1)        # 1 = ruído, 0 = tom
    agudo = mag[:, 70:].sum(1) / mag.sum(1)                          # parte acima de ~3 kHz
    db = 20 * np.log10(np.sqrt((fr ** 2).mean(1)) + 1e-9)
    base = np.array([np.median(db[max(0, i - 50):i + 50]) for i in range(n)])
    ruido = (plano > 0.32) & (agudo > 0.35) & (db > base + 5)
    ruido = np.convolve(ruido, np.ones(5), "same") > 0                # +-20 ms em volta
    g = np.where(ruido, 10 ** (red_db / 20), 1.0)
    if prot is not None:                                             # dentro de palavra: só um pouquinho
        pf = np.interp(hop * np.arange(n) + nfft / 2, np.arange(len(prot)) * hop, prot.astype(float)) > 0.5
        g = np.where(ruido & pf, 10 ** (-4 / 20), g)
    g = np.convolve(g, np.ones(4) / 4, "same")                         # sem degrau
    gs = np.interp(np.arange(len(x)), hop * np.arange(n) + nfft / 2, g)
    return (x * gs).astype(np.float32)


@lru_cache(None)
def fonte_limpa(nome):
    """Áudio do bruto com os barulhos do jogo abaixados (palavras do Whisper protegidas)."""
    dst = os.path.join(OUT, f"_limpo_{nome}.wav")
    if os.path.exists(dst):
        return dst
    a = audio_bruto(nome).copy()
    prot = np.zeros(len(a) // 441 + 1, bool)
    j = json.load(open(os.path.join(BR, "medium.json")))
    for k, segs in j.items():
        if k.startswith(nome):
            for sg in segs:
                for p0, p1, _ in sg["pal"]:
                    prot[int(p0 * 100):int(p1 * 100) + 1] = True
    y = abafa_ruidos(a, prot=prot)
    with wave.open(dst, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes((np.clip(y, -1, 1) * 32767).astype(np.int16).tobytes())
    return dst


def som(cfg, ks, m, dur, total, wav):
    # voz: os mesmos trechos do bruto, com fade de 8 ms em cada emenda, EQ leve
    tmp = wav.replace(".wav", "_voz.wav")
    partes = []
    for k, (s0, s1) in enumerate(ks):
        partes.append(f"[0:a]atrim={s0:.3f}:{s1:.3f},asetpts=PTS-STARTPTS,afade=t=in:d=0.008,"
                      f"afade=t=out:st={max(0, s1 - s0 - 0.008):.3f}:d=0.008[a{k}]")
    graf = ";".join(partes) + ";" + "".join(f"[a{k}]" for k in range(len(ks))) + \
        f"concat=n={len(ks)}:v=0:a=1,highpass=f=80,afftdn=nr=8:nf=-45,equalizer=f=300:t=q:w=1:g=-2," \
        f"equalizer=f=3200:t=q:w=1:g=1.5,acompressor=threshold=-22dB:ratio=2:attack=10:release=150[v]"
    src = fonte_limpa(cfg["bruto"])
    subprocess.run([FF, "-v", "error", "-y", "-i", src, "-filter_complex", graf,
                    "-map", "[v]", "-ac", "1", "-ar", str(SR), tmp], check=True)
    with wave.open(tmp) as w:
        voz = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32) / 32768
    n = int(total * SR)
    voz = np.pad(voz, (0, max(0, n - len(voz))))[:n]
    rv = np.sqrt(np.mean(voz[voz != 0] ** 2) + 1e-12)
    mus = trilha(total)
    mus = np.pad(mus, (0, max(0, n - len(mus))))[:n]
    mus = mus / (np.sqrt(np.mean(mus ** 2)) + 1e-9) * rv * 0.16        # ~16 dB abaixo da voz
    env = np.convolve(np.abs(voz), np.ones(int(SR * 0.3)) / (SR * 0.3), "same")
    duck = 1 - 0.55 * np.clip(env / (rv * 0.7), 0, 1)
    fim0 = int(dur * SR)
    duck[fim0:] = 2.2                                                    # trilha sobe na tela final
    mix = voz + mus * duck
    fx = np.zeros(n)
    tempos = [src2out(m, a) for a, *_ in cfg.get("tags", [])] + [src2out(m, a) for a, *_ in cfg.get("desenhos", [])]
    tempos += [3.0, dur]
    for t0 in tempos:
        i = int(t0 * SR)
        p = pop(1100 if t0 != dur else 660)
        fx[i:i + len(p)] += p[: max(0, min(len(p), n - i))]
    mix += fx * rv * 0.5
    mix[-int(0.6 * SR):] *= np.linspace(1, 0, int(0.6 * SR))
    mix = mix / max(1.0, np.abs(mix).max() / 0.9)
    st = np.repeat((mix * 32767).astype(np.int16)[:, None], 2, 1)
    with wave.open(wav, "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(st.tobytes())


def loudnorm(src, dst, alvo=-15.5, tp=-2.0):
    r = subprocess.run([FF, "-hide_banner", "-i", src, "-af", f"loudnorm=I={alvo}:TP={tp}:LRA=11:print_format=json",
                        "-f", "null", "-"], capture_output=True, text=True).stderr
    j = json.loads(r[r.rindex("{"):r.rindex("}") + 1])
    af = (f"loudnorm=I={alvo}:TP={tp}:LRA=11:linear=true:measured_I={j['input_i']}:measured_TP={j['input_tp']}:"
          f"measured_LRA={j['input_lra']}:measured_thresh={j['input_thresh']}:offset={j['target_offset']},"
          f"alimiter=limit={10 ** (tp / 20):.3f}:level=false")
    subprocess.run([FF, "-v", "error", "-y", "-i", src, "-c:v", "copy", "-af", af, "-ar", str(SR), "-c:a", "aac",
                    "-b:a", "192k", "-movflags", "+faststart", dst], check=True)


def frames(nome, ts_out):
    cfg = VIDEOS[nome]
    ks = trechos(cfg["bruto"], cfg["planos"])
    m, dur = mapa(ks)
    ims = []
    for t in ts_out:
        if t >= dur:
            k, s0 = len(m) - 1, m[-1][1] - 0.05
        else:
            k = max(i for i, x in enumerate(m) if x[2] <= t)
            s0 = m[k][0] + (t - m[k][2])
        raw = subprocess.run([FF, "-v", "error", "-ss", f"{s0:.3f}", "-i", os.path.join(BR, cfg["bruto"] + ".mp4"),
                              "-frames:v", "1", "-vf", f"scale={W}:{H}", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                             capture_output=True).stdout
        base = cabelo(Image.frombytes("RGB", (W, H), raw), cfg["bruto"], s0)
        if t >= dur:
            ims.append(tela_final(base, t, dur, cfg).convert("RGB"))
        else:
            ims.append(compor(zoom_plano(base, k, s0, cfg).convert("RGBA"), s0, t, cfg, m, dur).convert("RGB"))
    sh = Image.new("RGB", (len(ims) * 360, 640))
    for i, im in enumerate(ims):
        sh.paste(im.resize((360, 640)), (i * 360, 0))
    sh.save(os.path.join(OUT, f"frames_nov28_{nome}.jpg"), quality=85)
    print("dur", round(dur, 1), "+", T_FIM)


if __name__ == "__main__":
    a = sys.argv[1:]
    nomes = list(VIDEOS) if a[0] == "todos" else [a[0]]
    if "--frame" in a:
        frames(a[0], [float(x) for x in a[a.index("--frame") + 1:]])
    else:
        for nm in nomes:
            render(nm)
