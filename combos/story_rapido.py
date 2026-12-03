#!/usr/bin/env python3
"""Story "CHEGARAM OS COMBOS!" (3/dez/2026, pedido dele: "no fundo só passando as fotos rápido", em vez do encarte).
As 21 artes dos combos (out/<slug>.png, as mesmas do site) trocando na batida (118 bpm) no meio da tela, o fundo é a
própria arte desfocada, e por cima, fixo: "CHEGARAM OS COMBOS!" + "escolhe o seu aqui:" + seta e espaço do adesivo de link.

    /usr/bin/python3 story_rapido.py      # out/divulga/combos_rapido_{com_som,para_musica}_final.mp4
"""
import os
import subprocess
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

import combos as C
from combos import E, MAR, PET, AMA, BR

OUT = os.path.join(C.OUT, "divulga")
W, H, FPS = 1080, 1920, 30
BEAT = 60 / 118
VERM = (214, 36, 44)


def seta():
    s = Image.new("RGBA", (120, 140), (0, 0, 0, 0))
    d = ImageDraw.Draw(s)
    pts = [(42, 0), (78, 0), (78, 70), (112, 70), (60, 136), (8, 70), (42, 70)]
    d.polygon(pts, fill=AMA)
    d.line(pts + [pts[0]], fill=MAR, width=6)
    return s


def main():
    import imageio_ffmpeg
    sys.path.insert(0, os.path.join(C.REPO, "becas-reels"))
    import sons
    ff = imageio_ffmpeg.get_ffmpeg_exe()
    slugs = [c["slug"] for c in C.combos()]
    # intercala as famílias pra não passar 7 Final Girl seguidos
    grupos = {}
    for s in slugs:
        grupos.setdefault(s.split("-")[0] if not s.startswith("combo-final") else "final", []).append(s)
    ordem = []
    while any(grupos.values()):
        for g in list(grupos):
            if grupos[g]:
                ordem.append(grupos[g].pop(0))
    artes = [Image.open(os.path.join(C.OUT, f"{s}.png")).convert("RGB") for s in ordem]
    fundos = [a.resize((H, H)).crop(((H - W) // 2, 0, (H - W) // 2 + W, H)).filter(ImageFilter.GaussianBlur(30))
              for a in artes]
    fundos = [Image.blend(f, Image.new("RGB", f.size, (40, 20, 10)), 0.35) for f in fundos]

    topo = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    E.cola(topo, E.titulo("CHEGARAM OS\nCOMBOS!", 118, AMA), W / 2, 215, -2, 1, 1)
    E.cola(topo, E.pilula("no nosso site · 21 combos com desconto", 36, BR, MAR), W / 2, 1360, 1, 1, 1)
    E.cola(topo, E.pilula("escolhe o seu aqui:", 44, PET, BR, fonte_titulo=True), W / 2, 1460, 0, 1, 1)
    E.cola(topo, seta(), W / 2, 1565, 0, 0.85, 1)

    passo = BEAT  # uma arte por batida
    dur = passo * len(artes) * 1.5          # passa as 21 e dá mais meia volta
    n = int(dur * FPS)
    tmp = os.path.join(OUT, "_rapido.mp4")
    p = subprocess.Popen([ff, "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
                          "-i", "-", "-c:v", "libx264", "-crf", "18", "-pix_fmt", "yuv420p", tmp], stdin=subprocess.PIPE)
    eventos = []
    for i in range(n):
        t = i / FPS
        k = int(t / passo) % len(artes)
        u = (t % passo) / passo
        fr = fundos[k].copy().convert("RGBA")
        esc = 1.0 + 0.04 * (1 - u) ** 3     # "pulo" pequeno a cada troca
        a = artes[k].resize((int(930 * esc), int(930 * esc)), Image.BICUBIC)
        m = Image.new("L", a.size, 0)
        ImageDraw.Draw(m).rounded_rectangle((0, 0, a.width - 1, a.height - 1), 34, fill=255)
        a = a.convert("RGBA")
        a.putalpha(m)
        sh = Image.new("RGBA", (a.width + 60, a.height + 60), (0, 0, 0, 0))
        ImageDraw.Draw(sh).rounded_rectangle((30, 40, a.width + 30, a.height + 40), 34, fill=(0, 0, 0, 110))
        sh = sh.filter(ImageFilter.GaussianBlur(14))
        fr.alpha_composite(sh, (int(W / 2 - sh.width / 2), int(835 - sh.height / 2)))
        fr.alpha_composite(a, (int(W / 2 - a.width / 2), int(825 - a.height / 2)))
        fr.alpha_composite(topo)
        p.stdin.write(fr.convert("RGB").tobytes())
    p.stdin.close()
    p.wait()
    for j in range(int(dur / passo)):
        eventos.append((j * passo, sons.tic(j % 2 == 0), 0.55))
    for som in ("com_som", "para_musica"):
        wav = os.path.join(OUT, f"_rapido_{som}.wav")
        sons.grava(wav, dur, eventos, sons.musica_pop(dur, 0.0) if som == "com_som" else None, musica_ganho=0.5,
                   fx_ganho=0.6)
        fin = os.path.join(OUT, f"combos_rapido_{som}_final.mp4")
        subprocess.run([ff, "-v", "error", "-y", "-i", tmp, "-i", wav, "-c:v", "copy", "-c:a", "aac", "-b:a", "192k",
                        "-af", "loudnorm=I=-15.5:TP=-2", "-shortest", "-movflags", "+faststart", fin], check=True)
        os.remove(wav)
        print(fin)
    os.remove(tmp)


if __name__ == "__main__":
    main()
