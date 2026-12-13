#!/usr/bin/env python3
"""Trend "I'm With You" (Avril Lavigne) com o UNO Flip! (Erik, 13/dez/2026). O vídeo deles já vem com a música
(brutos/dez13/avril.mp4, 1080x1920 a 15 q/s, 30,4 s): ele com UMA carta, sonhando; do outro lado jogam um +5 e,
no refrão, ele se desespera. Aqui só entra o texto da piada na parede (alto do quadro, acima do boné) e o CTA no fim.
Saída com a música original e sem som (para ele pôr a música pelo Instagram).

    python3 avril_uno.py --frame 2 18 28     # out/frames_avril.jpg
    python3 avril_uno.py                     # out/avril_uno_{com_musica,sem_som}.mp4
"""
import argparse
import os
import subprocess
import sys

import numpy as np
from PIL import Image

ROOT = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(ROOT)
sys.path.insert(0, os.path.join(REPO, "comum"))
sys.path.insert(0, os.path.join(REPO, "listas-reels"))
from motor import W, H, FPS, seg, out_back, ease, logo_card, cola, folha, ffmpeg  # noqa: E402
from base import texto  # noqa: E402

SRC = os.path.join(ROOT, "brutos", "dez13", "avril.mp4")
OUT = os.path.join(ROOT, "out")
MARROM, AMARELO, BRANCO, ROSA = (63, 36, 18), (255, 199, 31), (250, 250, 250), (219, 39, 119)
DUR = 30.4
T_MAIS5 = 16.6      # o +5 entra na mesa
T_CTA = 26.4
FIM = 28.0         # termina aqui (depois o Erik dá risada)


def titulo(txt, s, cor=BRANCO):
    return texto(txt, "lilita", s, cor, MARROM, max(6, s // 11), max(5, s // 13), MARROM, entre=1.05)


def overlay(t):
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    if t < T_MAIS5:
        cola(img, titulo("QUANDO EU TÔ COM\nUMA CARTA NO UNO...", 70), W / 2, 175, rot=-1.5, sc=out_back(seg(t, 0.1, 0.4)))
    elif t < T_CTA:
        cola(img, titulo("...E ME JOGAM\nUM +5", 84, AMARELO), W / 2, 175, rot=1.5, sc=out_back(seg(t, T_MAIS5, T_MAIS5 + 0.3)))
    else:
        lt = t - T_CTA
        v = out_back(seg(lt, 0.0, 0.35))
        cola(img, titulo("UNO FLIP! TEM NA SUA VEZ", 62, AMARELO), W / 2, 150, rot=-1.5, sc=v)
        cola(img, titulo("ALUGUE · LINK NA BIO", 52), W / 2, 245, rot=1, sc=out_back(seg(lt, 0.25, 0.6)))
    if t < T_CTA:
        img.alpha_composite(logo_card(130), (W - 162, 330))
    return img


def quadros():
    p = subprocess.Popen([ffmpeg(), "-loglevel", "error", "-t", str(FIM), "-i", SRC, "-vf", f"fps={FPS},scale={W}:{H}", "-an", "-f",
                          "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
    while True:
        buf = p.stdout.read(W * H * 3)
        if len(buf) < W * H * 3:
            break
        yield np.frombuffer(buf, np.uint8).reshape(H, W, 3)
    p.stdout.close()
    p.wait()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--frame", type=float, nargs="*")
    a = ap.parse_args()
    os.makedirs(OUT, exist_ok=True)
    if a.frame:
        alvo = {round(x * FPS) for x in a.frame}
        ims = []
        for n, fr in enumerate(quadros()):
            if n in alvo:
                im = Image.fromarray(fr).convert("RGBA")
                im.alpha_composite(overlay(n / FPS))
                ims.append(im.convert("RGB"))
        folha(ims, os.path.join(OUT, "frames_avril.jpg"))
        return
    com = os.path.join(OUT, "avril_uno_com_musica.mp4")
    p = subprocess.Popen([ffmpeg(), "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                          "-framerate", str(FPS), "-i", "-", "-t", str(FIM), "-i", SRC, "-map", "0:v", "-map", "1:a", "-c:v", "libx264",
                          "-crf", "19", "-preset", "medium", "-pix_fmt", "yuv420p", "-af", f"afade=t=out:st={FIM - 0.15}:d=0.15", "-c:a", "aac", "-b:a", "192k",
                          "-shortest", "-movflags", "+faststart", com], stdin=subprocess.PIPE)
    for n, fr in enumerate(quadros()):
        im = Image.fromarray(fr).convert("RGBA")
        im.alpha_composite(overlay(n / FPS))
        p.stdin.write(im.convert("RGB").tobytes())
    p.stdin.close()
    p.wait()
    sem = os.path.join(OUT, "avril_uno_sem_som.mp4")
    subprocess.run([ffmpeg(), "-y", "-loglevel", "error", "-i", com, "-c:v", "copy", "-an", sem], check=True)
    print("ok", com, sem)


if __name__ == "__main__":
    main()
