#!/usr/bin/env python3
"""Trend de Natal "grade 3x3 → fotos no ritmo" para o Domingo de Jogos de 13/12 (6/dez/2026, referência de TikTok que
ela mandou: grade 3x3 com bordas vinho em que as fotos acendem uma a uma, e em 2,47 s vira tela cheia trocando de foto
a cada batida, com "Merry Christmas" em letra cursiva no meio; ~12 s).
Os tempos abaixo foram MEDIDOS na referência (cortes de imagem); ela põe a mesma música no Instagram.
Fotos: tarde de jogos de 20/11 (fotos dela + repost do @becascafe) e o Beca's (nov06). Depois de 12 s entra o convite
(arte do prêmio, `premio.py`).

    /usr/bin/python3 grade_natal.py            # out/grade_natal_{reels,stories}_{para_musica,com_trend}_final.mp4
"""
import os
import subprocess
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageOps

import domingo as D
import premio as P
from tarde import E, W, H, BR
from motor import ffmpeg

ROOT = os.path.dirname(os.path.abspath(__file__))
OUT = D.OUT
CACHE = os.path.join(OUT, "_cache_grade")
REF = os.environ.get("REF_AUDIO", "")          # vídeo de referência (só para a versão de conferência com a música)
FPS = 30
FONTE = os.path.join(ROOT, "..", "comum", "fontes", "GreatVibes-Regular.ttf")
BORDA = (128, 30, 30)

# grade 3x3 (referência 576x1024 escalada ×1,875): colunas e linhas das células
CX = [(0, 349), (367, 714), (731, 1080)]
CY = [(17, 634), (652, 1269), (1290, 1903)]
# quando cada célula acende (linha, coluna) — medido na referência
ACENDE = {(0, 1): 0.60, (2, 1): 0.60, (1, 0): 1.07, (1, 2): 1.07, (0, 0): 1.50, (2, 2): 1.77, (2, 0): 2.00,
          (0, 2): 2.27, (1, 1): 2.47}
T_CHEIA = 2.47
CORTES = [2.47, 2.88, 3.40, 3.83, 4.33, 4.60, 4.80, 5.07, 5.73, 6.20, 6.67, 7.13, 7.60, 8.07, 8.57, 9.00, 9.47, 9.97,
          10.43, 10.90, 11.57]
T_FIM = 12.0
DUR = 15.5

B = lambda *p: os.path.join(ROOT, "brutos", *p)
FESTA, N06 = B("nov24", "festa.mp4"), lambda n: B("nov06", f"20261106_{n}.mp4")
N20 = lambda n: B("nov20", n)
# (fonte, tempo no vídeo ou None se for foto, centro do recorte em x/y)
GRADE = {
    (0, 0): (N20("20261120_151849.jpg"), None, (0.5, 0.45)),   # Cores com Dicas
    (0, 1): (N06("150333"), 6.0, (0.5, 0.35)),                 # guarda-chuvinhas
    (0, 2): (FESTA, 35.0, (0.5, 0.5)),                         # mesa rindo
    (1, 0): (N20("20261120_151917.jpg"), None, (0.5, 0.5)),    # Hot Streak
    (1, 1): (N20("IMG_194900.jpg"), None, (0.5, 0.45)),        # selfie dos dois no Beca's
    (1, 2): (N06("150657"), 5.0, (0.5, 0.5)),                  # vitrine
    (2, 0): (FESTA, 20.0, (0.5, 0.5)),                         # salão cheio
    (2, 1): (N06("150726"), 3.0, (0.35, 0.5)),                 # parede do Beca's
    (2, 2): (N20("20261120_151857.jpg"), None, (0.5, 0.5)),    # mesa jogando
}
CHEIA = [  # uma por corte
    (N06("150333"), 9.0, (0.5, 0.5)),            # guarda-chuvinhas na entrada
    (FESTA, 16.0, (0.5, 0.5)),                   # salão cheio
    (N20("20261120_151849.jpg"), None, (0.5, 0.5)),
    (FESTA, 40.0, (0.5, 0.5)),                   # Hitster na mesa
    (N06("151311"), 19.0, (0.5, 0.5)),           # bolo nuvem
    (N20("20261120_151917.jpg"), None, (0.5, 0.5)),
    (N06("150333"), 4.0, (0.5, 0.5)),
    (B("nov20", "180822.mp4"), 6.0, (0.5, 0.5)),
    (N20("20261120_151926.jpg"), None, (0.5, 0.5)),  # Marrakech
    (N06("150657"), 8.0, (0.5, 0.5)),            # cookies
    (FESTA, 24.0, (0.5, 0.5)),
    (N20("20261120_151857.jpg"), None, (0.5, 0.5)),
    (N06("150726"), 1.0, (0.5, 0.5)),            # parede
    (B("nov20", "180822.mp4"), 38.0, (0.5, 0.5)),  # Taco Gato na mesa
    (FESTA, 31.0, (0.5, 0.5)),
    (N20("20261120_112018.jpg"), None, (0.5, 0.5)),  # jogos expostos
    (N06("151353"), 1.0, (0.5, 0.5)),            # bolo nuvem de perto
    (FESTA, 45.0, (0.5, 0.5)),
    (N06("150333"), 12.0, (0.5, 0.5)),
    (B("nov20", "180822.mp4"), 42.0, (0.5, 0.5)),  # caixas na mesa
    (N20("IMG_194900.jpg"), None, (0.5, 0.4)),   # selfie fecha
]
assert len(CHEIA) == len(CORTES)


def quadro(src, t):
    """Foto (ou quadro do vídeo) em boa resolução, já de pé; o repost do Beca's sem a moldura do story."""
    os.makedirs(CACHE, exist_ok=True)
    if t is None:
        im = ImageOps.exif_transpose(Image.open(src)).convert("RGB")
        return ImageOps.mirror(im) if "IMG_1949" in src else im  # selfie sai espelhada (placa do Beca's)
    out = os.path.join(CACHE, f"{os.path.basename(src)}_{t:.2f}.png")
    if not os.path.exists(out):
        vf = "crop=576:770:72:215," if src == FESTA else ""
        subprocess.run([ffmpeg(), "-v", "error", "-y", "-ss", str(t), "-i", src, "-frames:v", "1", "-vf",
                        vf + "hqdn3d=2:2:3:3", out], check=True)
    return Image.open(out).convert("RGB")


def tom(im):
    """Clima quente e suave da trend (pouco: mexer pouco nas fotos deles)."""
    a = np.asarray(im).astype(np.float32) / 255
    a = 0.04 + a * 0.93                                   # pretos levemente lavados
    a = a * np.array([1.03, 1.0, 0.95])                   # quente
    g = a.mean(2, keepdims=True)
    a = g + (a - g) * 0.95
    return Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8))


_cache = {}


def ajusta(src, t, c, w, h, zoom=1.0):
    k = (src, t, c, w, h)
    if k not in _cache:
        im = quadro(src, t)
        _cache[k] = tom(ImageOps.fit(im, (int(w * 1.06), int(h * 1.06)), Image.LANCZOS, centering=c))
    im = _cache[k]
    z = 1.06 / zoom
    cw, ch = w * z / 1.06 * 1.06, h * z / 1.06 * 1.06
    cw, ch = im.width / zoom, im.height / zoom
    x0, y0 = (im.width - cw) / 2, (im.height - ch) / 2
    return im.resize((w, h), Image.BICUBIC, box=(x0, y0, x0 + cw, y0 + ch))


def letreiro():
    """'Domingo de Jogos' cursivo como o 'Merry Christmas' da referência + linha pequena."""
    im = Image.new("RGBA", (W, 520), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    f1 = E.fig(34, 800)
    f2 = ImageFont.truetype(FONTE, 165)
    d.text((W / 2, 70), "ESPECIAL DE NATAL", font=f1, fill=BR, anchor="mm")
    d.text((W / 2, 205), "Domingo", font=f2, fill=BR, anchor="mm")
    d.text((W / 2, 345), "de Jogos", font=f2, fill=BR, anchor="mm")
    d.text((W / 2, 460), "13/12  ·  Beca’s Café", font=f1, fill=BR, anchor="mm")
    sh = Image.new("RGBA", im.size, (0, 0, 0, 0))
    sh.paste((0, 0, 0, 150), (0, 0), im.split()[3])
    sh = sh.filter(ImageFilter.GaussianBlur(10))
    out = Image.new("RGBA", im.size, (0, 0, 0, 0))
    halo = Image.new("L", im.size, 0)
    ImageDraw.Draw(halo).ellipse((140, 40, W - 140, 490), fill=110)
    out.paste((0, 0, 0, 255), (0, 0), halo.filter(ImageFilter.GaussianBlur(70)))
    out.alpha_composite(sh, (0, 4))
    out.alpha_composite(im)
    return out


def final(stories):
    return P.arte(1920, reels=True).convert("RGBA")  # 6/dez: nada de espaço de link só no fim, nem no Stories


def main():
    stories = "--stories" in sys.argv
    let = letreiro()
    fim = final(stories)
    nome = "grade_natal_" + ("stories" if stories else "reels")
    tmp = os.path.join(OUT, f"_{nome}.mp4")
    p = subprocess.Popen([ffmpeg(), "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r",
                          str(FPS), "-i", "-", "-c:v", "libx264", "-crf", "17", "-preset", "medium", "-pix_fmt",
                          "yuv420p", tmp], stdin=subprocess.PIPE)
    n = int(DUR * FPS)
    for i in range(n):
        t = i / FPS
        if t < T_CHEIA:
            fr = Image.new("RGB", (W, H), BORDA)
            for (lin, col), t0 in ACENDE.items():
                x0, x1 = CX[col]
                y0, y1 = CY[lin]
                if t >= t0:
                    src, ts, c = GRADE[(lin, col)]
                    fr.paste(ajusta(src, ts, c, x1 - x0, y1 - y0), (x0, y0))
                else:
                    fr.paste((10, 8, 8), (x0, y0, x1, y1))
            fr = fr.convert("RGBA")
        elif t < T_FIM:
            k = max(j for j, c in enumerate(CORTES) if c <= t)
            t1 = CORTES[k + 1] if k + 1 < len(CORTES) else T_FIM
            u = (t - CORTES[k]) / (t1 - CORTES[k])
            src, ts, c = CHEIA[k]
            fr = ajusta(src, ts, c, W, H, zoom=1.0 + 0.05 * u).convert("RGBA")
            fr.alpha_composite(let, (0, 700))
        else:
            fr = fim.copy()
            if t - T_FIM < 0.25:  # entra com um flash curto, como corte de batida
                a = 1 - (t - T_FIM) / 0.25
                fr = Image.blend(fr, Image.new("RGBA", fr.size, (255, 255, 255, 255)), a * 0.6)
        p.stdin.write(fr.convert("RGB").tobytes())
    p.stdin.close()
    p.wait()
    sem = os.path.join(OUT, f"{nome}_para_musica_final.mp4")
    subprocess.run([ffmpeg(), "-v", "error", "-y", "-i", tmp, "-f", "lavfi", "-t", str(DUR), "-i",
                    "anullsrc=r=48000:cl=stereo", "-c:v", "copy", "-c:a", "aac", "-shortest", "-movflags", "+faststart",
                    sem], check=True)
    print(sem)
    if REF:
        com = os.path.join(OUT, f"{nome}_com_trend_final.mp4")
        subprocess.run([ffmpeg(), "-v", "error", "-y", "-i", tmp, "-i", REF, "-map", "0:v", "-map", "1:a", "-c:v",
                        "copy", "-c:a", "aac", "-b:a", "192k", "-af", f"afade=t=out:st={DUR - 0.8}:d=0.8",
                        "-shortest", "-movflags", "+faststart", com], check=True)
        print(com)
    os.remove(tmp)


if __name__ == "__main__":
    main()
