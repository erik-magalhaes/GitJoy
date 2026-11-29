#!/usr/bin/env python3
"""ASMR do Flamecraft Edição Deluxe (28/nov/2026): bruto de 3:11 (Drive de brutos, 20261128_123749 → brutos/asmr.mp4,
fora do git) guardando o jogo na caixa. Pedido dele: cortes estratégicos para ficar menor, mantendo os barulhinhos
(peça caindo no insert, moeda, carta) — sem trilha, sem texto, só o som da gravação.
Cada corte começa/termina no ponto mais quieto perto da borda escolhida (som sem estalo) + fade de 25 ms.

    python3 asmr.py      # out/asmr_flamecraft_final.mp4 e out/chat/asmr_flamecraft.mp4
    python3 asmr.py --curto   # versão de ~30 s → *_curto
"""
import os
import subprocess as sp
import sys

import numpy as np
import scipy.io.wavfile as w

CAPA = 1.5           # segundos da capa parada no começo
ZOOM = 1.18          # pedido dele: "um pouco mais perto" da caixa
CENTRO = (520, 1000)  # a caixa fica um pouco à esquerda e abaixo do meio do quadro
ROOT = os.path.dirname(os.path.abspath(__file__))
BRUTO = os.path.join(ROOT, "brutos", "asmr.mp4")
OUT = os.path.join(ROOT, "out")

# 2ª rodada (pedido dele): dos dragões, SÓ o instante de cada um caindo no insert (todos os barulhos); das cartas,
# nada de mostrar/virar: só pegar e pôr na caixa com o "toc".
DRAGOES = [12.26, 12.43, 13.19, 14.23, 15.54, 15.72, 17.57, 19.09, 20.27, 20.65, 22.70, 22.86, 25.77, 26.88,
           30.41, 30.84, 31.84, 33.78, 35.86, 36.30, 40.31, 41.08, 43.39, 44.93, 46.81, 46.98]  # picos de agudo (peça batendo); 43.39 = azul-claro (pico fraco, pedido dele)
ANTES, DEPOIS = 0.5, 0.35  # a mão descendo + o som


def junta(ts):
    out = []
    for t in ts:
        a, b = t - ANTES, t + DEPOIS
        if out and a - out[-1][1] < 0.3:
            out[-1] = (out[-1][0], b, 0.06)
        else:
            out.append((a, b, 0.06))
    return out


CORTES = [(1.5, 5.0, 0.25)]           # abre a caixa
CORTES += junta(DRAGOES)               # dragõezinhos caindo no insert
CORTES += [  # (início, fim, raio para achar o ponto quieto)
    (52.4, 53.7, 0.08),    # carta clara no lugar
    (56.9, 58.5, 0.08),    # cartas roxas
    (59.3, 60.45, 0.08),   # cartas amarelas
    (64.9, 66.6, 0.08),    # cartas azuis
    (84.8, 89.2, 0.25),    # moedas caindo no compartimento
    (99.2, 101.3, 0.08),   # cartas verdes
    (109.6, 110.7, 0.08),  # cartas de loja
    (115.0, 116.1, 0.08),
    (119.9, 120.9, 0.08),  # cartas lilás
    (125.8, 127.0, 0.08),
    (127.6, 131.6, 0.25),  # organizador de plástico
    (136.8, 140.2, 0.25),  # peças no organizador
    (157.0, 159.6, 0.25),  # organizador na caixa
    (161.0, 166.0, 0.25),  # tapete de neoprene
    (175.5, 179.0, 0.25),  # tapete enrolado
    (182.0, 186.0, 0.25),  # tampas
    (187.5, 191.0, 0.25),  # caixa fechada
]


def zoom():
    w, h = round(1080 / ZOOM / 2) * 2, round(1920 / ZOOM / 2) * 2
    x = min(max(0, CENTRO[0] - w // 2), 1080 - w)
    y = min(max(0, CENTRO[1] - h // 2), 1920 - h)
    return f"crop={w}:{h}:{x}:{y},scale=1080:1920:flags=lanczos,setsar=1"


def energia():
    wav = os.path.join(OUT, "audio.wav")
    if not os.path.exists(wav):
        sp.run(["ffmpeg", "-v", "error", "-y", "-i", BRUTO, "-ac", "1", "-ar", "44100", wav], check=True)
    sr, a = w.read(wav)
    a = a.astype(np.float32) / 32768
    win = int(sr * 0.01)
    n = len(a) // win
    return 20 * np.log10(np.sqrt((a[:n * win].reshape(n, win) ** 2).mean(1)) + 1e-9)


def quieto(e, t, raio=0.25):
    i0, i1 = max(0, int((t - raio) * 100)), min(len(e) - 1, int((t + raio) * 100))
    sm = np.convolve(e, np.ones(5) / 5, "same")
    return (i0 + int(np.argmin(sm[i0:i1 + 1]))) / 100


# versão CURTA (~30 s, pedido dela: "você assistiria?"): só os barulhos mais gostosos, no ritmo
CURTO = "--curto" in sys.argv
if CURTO:
    CORTES = [(1.5, 3.6, 0.15)]  # abre a caixa
    CORTES += junta([12.26, 15.54, 22.70, 25.77, 33.78, 40.31, 43.39, 44.93, 46.81])  # 9 dragões (com o azul-claro)
    CORTES += [
        (52.4, 53.7, 0.08),    # carta clara
        (56.9, 58.5, 0.08),    # roxas
        (64.9, 66.6, 0.08),    # azuis
        (86.4, 89.2, 0.15),    # moedas tilintando
        (99.2, 101.3, 0.08),   # verdes
        (157.0, 159.6, 0.15),  # organizador na caixa
        (176.0, 178.6, 0.15),  # tapete enrolado
        (183.0, 186.0, 0.15),  # tampas
        (187.5, 189.6, 0.15),  # caixa fechada
    ]
NOME = "asmr_flamecraft_curto" if CURTO else "asmr_flamecraft"


def disfarca_pele(ent, sai, W=1080, H=1920):
    """Passa cada quadro pelo filtro de pele (pele.py: alergia na mão); a capa parada (1º 1,5 s) fica como está."""
    from multiprocessing import Pool
    import pele
    dec = sp.Popen(["ffmpeg", "-v", "error", "-i", ent, "-f", "rawvideo", "-pix_fmt", "bgr24", "-"], stdout=sp.PIPE)
    enc = sp.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", "30",
                    "-i", "-", "-i", ent, "-map", "0:v", "-map", "1:a", "-c:v", "libx264", "-crf", "14", "-preset", "fast",
                    "-pix_fmt", "yuv420p", "-c:a", "copy", sai], stdin=sp.PIPE)
    n_capa = int(CAPA * 30)

    def quadros():
        k = 0
        while True:
            b = dec.stdout.read(W * H * 3)
            if len(b) < W * H * 3:
                return
            yield k, b
            k += 1

    with Pool(3) as pool:
        for b in pool.imap(_pele_quadro, ((k, b, n_capa, W, H) for k, b in quadros()), chunksize=4):
            enc.stdin.write(b)
    enc.stdin.close()
    enc.wait()
    dec.wait()


def _pele_quadro(arg):
    import numpy as np
    import pele
    k, b, n_capa, W, H = arg
    if k < n_capa:
        return b
    return pele.filtra(np.frombuffer(b, np.uint8).reshape(H, W, 3).copy()).tobytes()


def main():
    os.makedirs(os.path.join(OUT, "chat"), exist_ok=True)
    e = energia()
    cortes = [(quieto(e, a, r), quieto(e, b, r)) for a, b, r in CORTES]
    print("duração", round(sum(b - a for a, b in cortes), 1), "s")
    lista = os.path.join(OUT, "cortes.txt")
    # abertura: 1,5 s da capa parada (capa.py), sem som (pedido dela: "pra entender o que tá acontecendo")
    import capa
    png = os.path.join(OUT, "capa_asmr.png")
    capa.capa().save(png)
    abre = os.path.join(OUT, "corte_capa.mkv")
    sp.run(["ffmpeg", "-v", "error", "-y", "-loop", "1", "-framerate", "30", "-t", str(CAPA), "-i", png,
            "-f", "lavfi", "-t", str(CAPA), "-i", "anullsrc=r=48000:cl=stereo", "-c:v", "libx264", "-crf", "14",
            "-preset", "fast", "-pix_fmt", "yuv420p", "-r", "30", "-c:a", "pcm_s16le", "-shortest", abre], check=True)
    with open(lista, "w") as f:
        f.write(f"file '{abre}'\n")
        for k, (a, b) in enumerate(cortes):  # um corte por vez (os 19 juntos num filtro estouram a memória)
            d = b - a
            c = os.path.join(OUT, f"corte_{k:02d}.mkv")
            sp.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{a:.3f}", "-i", BRUTO, "-t", f"{d:.3f}",
                    "-vf", zoom(), "-af", f"afade=t=in:d=0.025,afade=t=out:st={d - 0.025:.3f}:d=0.025", "-c:v", "libx264", "-crf", "14",
                    "-preset", "fast", "-pix_fmt", "yuv420p", "-r", "30", "-c:a", "pcm_s16le", "-ar", "48000", c],
                   check=True)
            f.write(f"file '{c}'\n")
    tmp = os.path.join(OUT, "asmr_tmp.mkv")
    junto = os.path.join(OUT, "asmr_junto.mkv")
    sp.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", lista, "-c", "copy", junto], check=True)
    disfarca_pele(junto, tmp)
    # loudness (−15,5 LUFS, pico −2)
    r = sp.run(["ffmpeg", "-hide_banner", "-i", tmp, "-af", "loudnorm=I=-15.5:TP=-2:LRA=11:print_format=json",
                "-f", "null", "-"], capture_output=True, text=True).stderr
    import json
    m = json.loads(r[r.rindex("{"):r.rindex("}") + 1])
    # os estalos das peças já batem 0 dBFS no bruto (−23 LUFS): compressão leve + limitador rápido → ≈ −18 LUFS
    # (mais alto que isso amassa o "clique" do ASMR)
    ln = "acompressor=threshold=-30dB:ratio=3:attack=0.5:release=60,volume=17dB,alimiter=limit=0.6:attack=0.3:release=30:level=false"
    final = os.path.join(OUT, f"{NOME}_final.mp4")
    sp.run(["ffmpeg", "-v", "error", "-y", "-i", tmp, "-af", ln + ",aresample=48000", "-c:v", "libx264", "-crf", "17",
            "-preset", "slow", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", final],
           check=True)
    # versão para o chat (< 30 MB)
    dur = sum(b - a for a, b in cortes)
    kbps = int(27 * 8192 / (dur + CAPA)) - 200
    chat = os.path.join(OUT, "chat", f"{NOME}.mp4")
    for p in (1, 2):
        sp.run(["ffmpeg", "-v", "error", "-y", "-i", final, "-c:v", "libx264", "-b:v", f"{kbps}k", "-preset", "slow",
                "-pass", str(p), "-passlogfile", os.path.join(OUT, "x264"), "-pix_fmt", "yuv420p"]
               + (["-an", "-f", "null", os.devnull] if p == 1 else ["-c:a", "aac", "-b:a", "160k", "-movflags",
                                                                    "+faststart", chat]), check=True)
    print(final, chat)


if __name__ == "__main__":
    main()
