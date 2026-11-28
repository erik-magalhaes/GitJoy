#!/usr/bin/env python3
"""ASMR do Flamecraft Edição Deluxe (28/nov/2026): bruto de 3:11 (Drive de brutos, 20261128_123749 → brutos/asmr.mp4,
fora do git) guardando o jogo na caixa. Pedido dele: cortes estratégicos para ficar menor, mantendo os barulhinhos
(peça caindo no insert, moeda, carta) — sem trilha, sem texto, só o som da gravação.
Cada corte começa/termina no ponto mais quieto perto da borda escolhida (som sem estalo) + fade de 25 ms.

    python3 asmr.py      # out/asmr_flamecraft_final.mp4 e out/chat/asmr_flamecraft.mp4
"""
import os
import subprocess as sp

import numpy as np
import scipy.io.wavfile as w

ZOOM = 1.18          # pedido dele: "um pouco mais perto" da caixa
CENTRO = (520, 1000)  # a caixa fica um pouco à esquerda e abaixo do meio do quadro
ROOT = os.path.dirname(os.path.abspath(__file__))
BRUTO = os.path.join(ROOT, "brutos", "asmr.mp4")
OUT = os.path.join(ROOT, "out")

CORTES = [  # (início, fim) no bruto
    (1.5, 5.0),      # abre a caixa
    (12.2, 14.8),    # primeiros dragõezinhos no insert
    (29.5, 31.4),    # mão cheia de peças
    (46.3, 48.0),    # insert das peças completo
    (49.5, 51.6),    # cartas
    (54.6, 56.8),    # cartas roxas
    (60.9, 63.6),    # cartas azuis
    (72.0, 75.5),    # moedas saindo do saquinho
    (84.8, 89.2),    # moedas caindo no compartimento
    (97.2, 99.8),    # cartas verdes no lugar
    (119.0, 121.8),  # cartas de loja
    (127.6, 131.6),  # organizador de plástico
    (136.8, 140.2),  # peças no organizador
    (144.0, 148.0),
    (157.0, 159.6),  # organizador na caixa
    (161.0, 166.0),  # tapete de neoprene
    (175.5, 179.0),  # tapete enrolado
    (180.8, 186.0),  # tampas
    (187.5, 191.0),  # caixa fechada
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


def main():
    os.makedirs(os.path.join(OUT, "chat"), exist_ok=True)
    e = energia()
    cortes = [(quieto(e, a), quieto(e, b)) for a, b in CORTES]
    print("duração", round(sum(b - a for a, b in cortes), 1), "s")
    lista = os.path.join(OUT, "cortes.txt")
    with open(lista, "w") as f:
        for k, (a, b) in enumerate(cortes):  # um corte por vez (os 19 juntos num filtro estouram a memória)
            d = b - a
            c = os.path.join(OUT, f"corte_{k:02d}.mkv")
            sp.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{a:.3f}", "-i", BRUTO, "-t", f"{d:.3f}",
                    "-vf", zoom(), "-af", f"afade=t=in:d=0.025,afade=t=out:st={d - 0.025:.3f}:d=0.025", "-c:v", "libx264", "-crf", "14",
                    "-preset", "fast", "-pix_fmt", "yuv420p", "-r", "30", "-c:a", "pcm_s16le", "-ar", "48000", c],
                   check=True)
            f.write(f"file '{c}'\n")
    tmp = os.path.join(OUT, "asmr_tmp.mkv")
    sp.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", lista, "-c", "copy", tmp], check=True)
    # loudness (−15,5 LUFS, pico −2)
    r = sp.run(["ffmpeg", "-hide_banner", "-i", tmp, "-af", "loudnorm=I=-15.5:TP=-2:LRA=11:print_format=json",
                "-f", "null", "-"], capture_output=True, text=True).stderr
    import json
    m = json.loads(r[r.rindex("{"):r.rindex("}") + 1])
    # os estalos das peças já batem 0 dBFS no bruto (−23 LUFS): compressão leve + limitador rápido → ≈ −18 LUFS
    # (mais alto que isso amassa o "clique" do ASMR)
    ln = "acompressor=threshold=-30dB:ratio=3:attack=0.5:release=60,volume=17dB,alimiter=limit=0.6:attack=0.3:release=30:level=false"
    final = os.path.join(OUT, "asmr_flamecraft_final.mp4")
    sp.run(["ffmpeg", "-v", "error", "-y", "-i", tmp, "-af", ln + ",aresample=48000", "-c:v", "libx264", "-crf", "17",
            "-preset", "slow", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", final],
           check=True)
    # versão para o chat (< 30 MB)
    dur = sum(b - a for a, b in cortes)
    kbps = int(28 * 8192 / dur) - 200
    chat = os.path.join(OUT, "chat", "asmr_flamecraft.mp4")
    for p in (1, 2):
        sp.run(["ffmpeg", "-v", "error", "-y", "-i", final, "-c:v", "libx264", "-b:v", f"{kbps}k", "-preset", "slow",
                "-pass", str(p), "-passlogfile", os.path.join(OUT, "x264"), "-pix_fmt", "yuv420p"]
               + (["-an", "-f", "null", os.devnull] if p == 1 else ["-c:a", "aac", "-b:a", "160k", "-movflags",
                                                                    "+faststart", chat]), check=True)
    print(final, chat)


if __name__ == "__main__":
    main()
