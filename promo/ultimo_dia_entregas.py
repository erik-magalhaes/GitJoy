#!/usr/bin/env python3
"""Vídeo de STORIES de 30/12: "ÚLTIMO DIA DE ENTREGAS!" (retiradas até 31/12 às 12h, volta ao normal em 02/01).
Fundo = CAIXA DE PAPELÃO de entrega (kraft, fita adesiva, carimbos). O fundo Natal × Ano Novo azul-noite foi
REJEITADO ("odeio esse fundo, não use mais"). SEM som. Espaço do adesivo de link livre em y≈1600–1740.

    /usr/bin/python3 promo/ultimo_dia_entregas.py   → promo/out/fim_de_ano/story_ultimo_dia_entregas.{mp4,png}
"""
import math
import os
import subprocess
import sys

import imageio_ffmpeg
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

import fim_de_ano as F
import fim_de_ano_video as V

E = F.E
W, H, FPS, DUR = 1080, 1920, 30, 9.0
EMOJI = "/usr/share/fonts/truetype/noto/NotoColorEmoji.ttf"


def emoji(ch, size):
    f = ImageFont.truetype(EMOJI, 109)
    im = Image.new("RGBA", (220, 220), (0, 0, 0, 0))
    ImageDraw.Draw(im).text((10, 10), ch, font=f, embedded_color=True)
    im = im.crop(im.getbbox())
    return im.resize((int(size), int(im.height * size / im.width)), Image.LANCZOS)


def carimbo(txt, s, cor, rot, borda=True):
    f = E.lilita(s)
    tw = int(ImageDraw.Draw(Image.new("L", (1, 1))).textlength(txt, font=f))
    im = Image.new("RGBA", (tw + 60, s + 60), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    if borda:
        d.rounded_rectangle((6, 6, tw + 54, s + 54), 12, outline=cor, width=7)
    d.text((30 + tw / 2, 30 + s / 2), txt, font=f, fill=cor, anchor="mm")
    g = np.random.default_rng(len(txt)).random((im.height, im.width))  # tinta falhada
    a = np.asarray(im.getchannel("A")).astype(float) * np.where(g < 0.18, 0.35, 1.0) * 0.55
    im.putalpha(Image.fromarray(a.astype("uint8")))
    return im.rotate(rot, expand=True, resample=Image.BICUBIC)


def fundo_papelao():
    """Tampa de caixa de papelão de entrega vista de frente."""
    rng = np.random.default_rng(3)
    y, x = np.mgrid[0:H, 0:W]
    fibra = rng.normal(0, 1, (H // 4, W // 4))
    fibra = np.asarray(Image.fromarray(((fibra + 4) * 30).clip(0, 255).astype("uint8")).resize((W, H), Image.BICUBIC),
                       dtype=float) / 30 - 4
    onda = 3.5 * np.sin(x * 2 * np.pi / 26)            # ondulado do papelão aparecendo de leve
    luz = 1 - 0.16 * (((x - W / 2) / W) ** 2 + ((y - H * 0.4) / H) ** 2) * 3
    base = np.stack([196 + fibra * 5 + onda, 150 + fibra * 4 + onda * 0.8, 102 + fibra * 3 + onda * 0.6], -1)
    base = base * luz[..., None] + rng.normal(0, 2.5, (H, W, 1))
    img = Image.fromarray(base.clip(0, 255).astype("uint8")).convert("RGBA")
    d = ImageDraw.Draw(img)
    d.line((0, H * 0.5 - 3, W, H * 0.5 - 3), fill=(150, 108, 66, 255), width=4)   # emenda das abas
    # fita adesiva marrom-clara atravessando, com brilho e borda serrilhada
    fita = Image.new("RGBA", (W + 200, 150), (214, 178, 120, 170))
    df = ImageDraw.Draw(fita)
    for k in range(0, W + 200, 9):
        df.polygon([(k, 0), (k + 4, 7), (k + 9, 0)], fill=(0, 0, 0, 0))
        df.polygon([(k, 150), (k + 4, 143), (k + 9, 150)], fill=(0, 0, 0, 0))
    df.rectangle((0, 40, W + 200, 52), fill=(255, 240, 210, 90))
    fita = fita.rotate(-4, expand=True, resample=Image.BICUBIC)
    img.alpha_composite(fita, (-100, int(H * 0.5 - fita.height / 2)))
    # carimbos de transportadora nas bordas
    for txt, s, cor, rot, cx, cy in (("FRÁGIL", 70, (190, 40, 40), 12, 150, 560),
                                     ("ENTREGA EXPRESSA", 46, (40, 40, 40), -8, 860, 1000),
                                     ("ESTE LADO PARA CIMA", 38, (40, 40, 40), 90, 60, 1250),
                                     ("NÃO AMASSAR", 44, (190, 40, 40), -14, 930, 470),
                                     ("JOGOS DE TABULEIRO", 40, (40, 40, 40), 6, 820, 1880)):
        c = carimbo(txt, s, cor, rot)
        img.alpha_composite(c, (int(cx - c.width / 2), int(cy - c.height / 2)))
    # setinhas "para cima" no canto
    for k in range(2):
        ax, ay = 990 + k * 50, 1300
        d.polygon([(ax, ay - 50), (ax - 20, ay - 20), (ax + 20, ay - 20)], fill=(40, 40, 40, 140))
        d.rectangle((ax - 7, ay - 20, ax + 7, ay + 20), fill=(40, 40, 40, 140))
    return img


BASE = fundo_papelao()
_lg = E.logo(200)
BASE.alpha_composite(_lg, ((W - _lg.width) // 2, 150))

tit1 = E.titulo("ÚLTIMO DIA", 130, (255, 255, 255), larg_max=1000)
tit2 = E.titulo("DE ENTREGAS!", 130, E.AMARELO, larg_max=1000)
pil_dia = E.pilula("HOJE, QUARTA, 30/12", 44, (255, 255, 255))
CAMINHAO = emoji("🚚", 250)
CAIXA = emoji("🎁", 90)


def cartao(tit, sub, cor, ic):
    w, h = 900, 150
    im = Image.new("RGBA", (w + 14, h + 14), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((14, 14, w + 13, h + 13), 30, fill=E.MARROM)
    d.rounded_rectangle((0, 0, w, h), 30, fill=F.CREME, outline=E.MARROM, width=6)
    d.rounded_rectangle((0, 0, 170, h), 30, fill=cor, outline=E.MARROM, width=6)
    d.rectangle((140, 6, 170, h - 6), fill=cor)
    d.line((170, 3, 170, h - 3), fill=E.MARROM, width=6)
    e = emoji(ic, 92)
    im.alpha_composite(e, (85 - e.width // 2, h // 2 - e.height // 2))
    d.text((200, 48), tit, font=E.lilita(54), fill=cor, anchor="lm")
    d.text((200, 106), sub, font=E.fig(40, 700), fill=E.MARROM, anchor="lm")
    return im


CARTOES = [cartao("ENTREGAS: SÓ HOJE!", "pede até hoje e recebe em casa", F.VERMELHO, "🚚"),
           cartao("RETIRADAS: AMANHÃ", "31/12, até as 12h, em Mauá", E.PETROLEO, "🏠"),
           cartao("DIA 02/01", "tudo volta ao normal!", F.VERDE, "🎉")]
chama = E.titulo("GARANTA O JOGO DA VIRADA:", 58, (255, 255, 255), larg_max=1000)
seta = emoji("👇", 70)
rodape = E.pilula("RESERVE PELO LINK NA BIO", 38, (255, 255, 255))


def quadro(t):
    img = BASE.copy()
    tr = 5 * math.sin(t * 40) if t > 1.0 else 0
    V.pop(img, tit1, W / 2, 375, 0.05, t)
    s = 1 + 0.035 * math.sin(t * 6.5) if t > 1.0 else 1
    t2 = tit2.resize((int(tit2.width * s), int(tit2.height * s)), Image.BICUBIC) if s != 1 else tit2
    V.pop(img, t2, W / 2 + tr, 375 + tit1.height / 2 + t2.height / 2 - 10, 0.3, t)
    V.pop(img, pil_dia, W / 2, 668, 0.8, t)
    # caminhão atravessa a tela (direita → esquerda) quicando, com o presente em cima
    k = (t - 1.0) / 2.2
    if k > 0:
        x = W + 150 - (W + 300) * min(1, V.ease(k) if k < 1 else 1) if k < 1 else None
        if x is None:   # depois de passar, estaciona no meio
            x = W / 2
        else:
            x = W + 160 - (W / 2 + 160) * V.ease(k)
        q = 6 * abs(math.sin(t * 14)) if k < 1 else 3 * abs(math.sin(t * 5))
        y = 858 - q
        img.alpha_composite(CAMINHAO, (int(x - CAMINHAO.width / 2), int(y - CAMINHAO.height / 2)))
        img.alpha_composite(CAIXA, (int(x + 20 - CAIXA.width / 2), int(y - CAMINHAO.height / 2 - CAIXA.height + 30)))
        if k < 1:   # poeirinha atrás
            d = ImageDraw.Draw(img)
            for n in range(4):
                fx = x + CAMINHAO.width / 2 + 20 + n * 32 + 10 * math.sin(t * 20 + n)
                d.ellipse((fx - 12 + n * 2, y + 70 - n * 6, fx + 12 + n * 2, y + 94 - n * 6),
                          fill=(255, 255, 255, 110 - n * 25))
    for n, c in enumerate(CARTOES):
        V.pop(img, c, W / 2, 1050 + n * 166, 3.0 + n * 0.45, t)
    V.pop(img, chama, W / 2, 1505, 4.6, t)
    if t > 4.9:
        b = 12 * abs(math.sin((t - 4.9) * 5))
        a = V.ease((t - 4.9) / 0.3)
        img.alpha_composite(V.com_alfa(seta, a), (int(W / 2 - seta.width / 2), int(1535 + b)))
    V.pop(img, rodape, W / 2, 1810, 5.2, t)
    return img


def main():
    out = os.path.join(F.OUT, "story_ultimo_dia_entregas.mp4")
    ff = imageio_ffmpeg.get_ffmpeg_exe()
    p = subprocess.Popen([ff, "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                          "-r", str(FPS), "-i", "-", "-f", "lavfi", "-i", "anullsrc=r=44100:cl=stereo",
                          "-shortest", "-c:v", "libx264", "-crf", "18", "-preset", "medium", "-pix_fmt", "yuv420p",
                          "-c:a", "aac", "-b:a", "64k", "-movflags", "+faststart", out], stdin=subprocess.PIPE)
    for n in range(int(DUR * FPS)):
        p.stdin.write(np.asarray(quadro(n / FPS).convert("RGB")).tobytes())
    p.stdin.close()
    p.wait()
    quadro(DUR - 0.1).convert("RGB").save(out.replace(".mp4", ".png"))
    print("ok", out)


if __name__ == "__main__":
    if "--frame" in sys.argv:
        ts = [float(v) for v in sys.argv[sys.argv.index("--frame") + 1:]]
        fs = [quadro(t).convert("RGB").resize((360, 640)) for t in ts]
        sh = Image.new("RGB", (370 * len(fs) + 10, 660), (240, 236, 228))
        for k, f in enumerate(fs):
            sh.paste(f, (10 + 370 * k, 10))
        sh.save(os.path.join(F.OUT, "frames.jpg"))
    else:
        main()
