#!/usr/bin/env python3
"""Story rápido do MARVEL UNITED (28/nov/2026): responderam na caixinha perguntando do jogo; ele gravou a partida
(`brutos/mu.mp4`, Drive de brutos 20261128_170418, fora do git; gravado em pé mas salvo deitado → transpose=2).
Só o vídeo dele + frases curtas explicando o jogo, uma por vez, no visual da Jéssica.

    /usr/bin/python3 story_caixinha.py      # out/mu_story_final.mp4
"""
import os
import subprocess
import sys

import numpy as np
from PIL import Image, ImageDraw

ROOT = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(ROOT)
sys.path.insert(0, os.path.join(REPO, "assinatura-reels"))
sys.path.insert(0, os.path.join(REPO, "listas-reels"))
import estilo as E  # noqa: E402
import imageio_ffmpeg  # noqa: E402

FF = imageio_ffmpeg.get_ffmpeg_exe()
BRUTO = os.path.join(ROOT, "brutos", "mu.mp4")
OUT = os.path.join(ROOT, "out")
W, H, FPS = 1080, 1920, 30
# trechos do bruto: as cartas (0–5 s, celular numa posição → transpose=1) e a mesa (14,5 s em diante, transpose=2);
# sai a 2ª passada pelas cartas e o borrão da virada. Tudo 1,165x → ~20 s.
VEL = 1.165
TRECHOS = [(0.0, 5.0, 1), (14.5, 32.8, 2)]
DUR = round(sum(b - a for a, b, _ in TRECHOS) / VEL, 2)
VERM = (200, 30, 40)

_T = ["VOCÊS PERGUNTARAM:", "1", "2", "3", "4", "5", "TEM NA SUA VEZ!"]
_F = ["COMO É O\nMARVEL UNITED?", "Jogo COOPERATIVO:\nos heróis juntos contra um vilão",
      "Na sua vez, joga 1 carta:\nmover, atacar ou salvar civis", "E ainda usa os símbolos da\ncarta de quem jogou antes!",
      "Aí o vilão age: anda pela\ncidade e avança o plano dele", "Cumpram as missões e\nderrotem o vilão juntos!",
      "1 a 4 jogadores · 40 min\nreserve pelo link na bio"]
_D = DUR / len(_F)
FRASES = [(k * _D, (k + 1) * _D, _T[k], _F[k]) for k in range(len(_F))]


def caixa_texto(peq, frase):
    tx = E.texto(frase, 52, E.MARROM, 900, larg_max=900, entre=1.12)
    w, h = max(tx.width + 90, 700), tx.height + 110
    b = E.bloco(w, h, (255, 250, 238), raio=34, ow=7, sombra=12).copy()
    b.alpha_composite(tx, ((w - tx.width) // 2, 62))
    pl = E.pilula(peq, 38, VERM, (255, 255, 255), fonte_titulo=True)
    out = Image.new("RGBA", (max(w, pl.width) + 20, h + pl.height // 2 + 20), (0, 0, 0, 0))
    out.alpha_composite(b, ((out.width - w) // 2, pl.height // 2))
    out.alpha_composite(pl, ((out.width - pl.width) // 2, 0))
    return out


def main():
    os.makedirs(OUT, exist_ok=True)
    caixas = [caixa_texto(p, f) for _, _, p, f in FRASES]
    logo = E.logo(170)
    vid = os.path.join(OUT, "mu_story.mp4")
    fc, ac = [], []
    for k, (a, b, tr) in enumerate(TRECHOS):
        fc.append(f"[0:v]trim={a}:{b},setpts=PTS-STARTPTS,transpose={tr}[v{k}]")
        ac.append(f"[0:a]atrim={a}:{b},asetpts=PTS-STARTPTS[a{k}]")
    n_ = len(TRECHOS)
    gv = ";".join(fc) + ";" + "".join(f"[v{k}]" for k in range(n_)) + f"concat=n={n_}:v=1:a=0," + \
        f"setpts=PTS/{VEL},scale={W}:{H},fps={FPS},hqdn3d=2:2:3:3,eq=contrast=1.03:saturation=1.05[v]"
    ga = ";".join(ac) + ";" + "".join(f"[a{k}]" for k in range(n_)) + f"concat=n={n_}:v=0:a=1,atempo={VEL}," + \
        f"volume=0.6,afade=t=out:st={DUR - 0.8}:d=0.8[a]"
    wav = os.path.join(OUT, "mu_story.wav")
    subprocess.run([FF, "-v", "error", "-y", "-i", BRUTO, "-filter_complex", ga, "-map", "[a]", "-ar", "44100", wav],
                   check=True)
    rd = subprocess.Popen([FF, "-v", "error", "-i", BRUTO, "-filter_complex", gv, "-map", "[v]",
                           "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
    wr = subprocess.Popen([FF, "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r",
                           str(FPS), "-i", "-", "-i", wav, "-map", "0:v", "-map", "1:a", "-t", str(DUR),
                           "-c:v", "libx264", "-b:v", "6500k", "-maxrate", "8000k", "-bufsize", "12000k",
                           "-preset", "medium", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "160k",
                           "-movflags", "+faststart", vid], stdin=subprocess.PIPE)
    n = int(DUR * FPS)
    for i in range(n):
        raw = rd.stdout.read(W * H * 3)
        if len(raw) < W * H * 3:
            break
        t = i / FPS
        img = Image.frombytes("RGB", (W, H), raw).convert("RGBA")
        k = max(j for j, f in enumerate(FRASES) if f[0] <= t)
        u = min(1.0, (t - FRASES[k][0]) / 0.25)
        c = caixas[k]
        s = 0.85 + 0.15 * u
        cc = c.resize((int(c.width * s), int(c.height * s)), Image.BICUBIC) if s < 1 else c
        cc.putalpha(cc.getchannel("A").point(lambda v: int(v * u)))
        img.alpha_composite(cc, ((W - cc.width) // 2, int(330 - cc.height / 2 + 120)))
        img.alpha_composite(logo, (W - logo.width - 36, 1680))
        wr.stdin.write(img.convert("RGB").tobytes())
    wr.stdin.close()
    wr.wait()
    print("ok", vid)


if __name__ == "__main__":
    main()
