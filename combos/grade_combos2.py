#!/usr/bin/env python3
"""Stories dos COMBOS na trend de Natal, 2ª versão (6/dez/2026, ela: "tá sem som; o começo pode ser mais longo e falar
dos combos depois, mostrando a porcentagem de desconto"). Agora com TRILHA PRÓPRIA (Jingle Bells, domínio público, com
guizos e sinos) e tudo no tempo da batida (128 bpm, b = 0,469 s):
  batidas 0–10   grade 3x3: uma caixa acende por batida
  batidas 10–18  a grade escurece e entra "CHEGARAM OS Combos" + "ATÉ 66% DE DESCONTO" + "no nosso site"
  batidas 18–60  um combo a cada 2 batidas (21 combos), cada um com o selo "-N%" (preço cheio do site × preço do combo)
  batidas 60–64  volta o letreiro (fecho, sem espaço de link: no Stories o adesivo fica o vídeo todo, embaixo da arte)

    /usr/bin/python3 grade_combos2.py    # out/divulga/combos_natal_stories_{com_som,para_musica}_final.mp4
"""
import math
import os
import subprocess
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageOps

import combos as C
import divulga as DV
from combos import E, MAR, PET, AMA, BR

REPO = C.REPO
sys.path.insert(0, os.path.join(REPO, "becas-reels"))
import grade_natal as G  # noqa: E402
import sons as S  # noqa: E402

W, H, FPS = 1080, 1920, 30
OUT = os.path.join(C.OUT, "divulga")
SITE = os.path.join(REPO, "site-fundo", "out")
BORDA = (128, 30, 30)
BPM = 128
B = 60 / BPM
B_GRADE, B_TIT, B_COMBO, B_FECHO, B_FIM = 10, 10, 18, 60, 64
DUR = B_FIM * B
GRADE = [  # (linha, coluna, foto do site) na ordem em que acendem
    (0, 1, "orig/final-girl.jpg"), (2, 1, "orig/hitster-lado-b.jpg"), (1, 0, "orig/duo-regna.jpg"),
    (1, 2, "novas/marvel-united-x-men.jpg"), (0, 0, "orig/hitster.jpg"), (2, 2, "orig/glifos.jpg"),
    (2, 0, "orig/awkward-guests.jpg"), (0, 2, "novas/marvel-united.jpg"), (1, 1, "orig/dungeon-fighter.jpg"),
]


def pct(c):
    """Desconto do combo em % (arredondado para BAIXO, para nunca prometer mais do que o site dá)."""
    return int(math.floor(100 * (1 - DV.por(c) / DV.soma(c["jogos"])) + 1e-6))


def selo(p, r=135):
    return DV.estrela(f"-{p}%", r=r, cor=DV.VERM, pontas=18, s=int(r * 0.52), rot=-10)


def letreiro():
    im = Image.new("RGBA", (W, 900), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    f = ImageFont.truetype(G.FONTE, 230)
    d.text((W / 2, 90), "CHEGARAM OS", font=E.fig(54, 900), fill=BR, anchor="mm")
    d.text((W / 2, 290), "Combos", font=f, fill=BR, anchor="mm")
    d.text((W / 2, 470), "no nosso site", font=E.fig(46, 800), fill=BR, anchor="mm")
    sh = Image.new("RGBA", im.size, (0, 0, 0, 0))
    sh.paste((40, 10, 0, 190), (0, 0), im.split()[3])
    sh = sh.filter(ImageFilter.GaussianBlur(10))
    out = Image.new("RGBA", im.size, (0, 0, 0, 0))
    out.alpha_composite(sh, (0, 5))
    out.alpha_composite(im)
    return out


def oferta():
    return E.pilula("ATÉ 66% DE DESCONTO", 64, AMA, MAR, fonte_titulo=True)


def pop(u, dur=0.18):
    """Escala de 'estalo' na entrada (0 → 1,12 → 1)."""
    if u <= 0:
        return 0
    if u < dur:
        return 1.12 * u / dur
    return 1 + 0.12 * max(0, 1 - (u - dur) / 0.12)


def cola_esc(fr, im, cx, cy, esc, rot=0):
    if esc <= 0:
        return
    im = im.resize((max(1, int(im.width * esc)), max(1, int(im.height * esc))), Image.BICUBIC)
    if rot:
        im = im.rotate(rot, expand=True, resample=Image.BICUBIC)
    fr.alpha_composite(im, (int(cx - im.width / 2), int(cy - im.height / 2)))


# ------------------------------------------------------------------ trilha: Jingle Bells (refrão), domínio público
REFRAO = [  # (nota, batidas)
    ("B4", 1), ("B4", 1), ("B4", 2), ("B4", 1), ("B4", 1), ("B4", 2), ("B4", 1), ("D5", 1), ("G4", 1.5), ("A4", .5),
    ("B4", 4), ("C5", 1), ("C5", 1), ("C5", 1.5), ("C5", .5), ("C5", 1), ("B4", 1), ("B4", 1), ("B4", .5), ("B4", .5),
    ("B4", 1), ("A4", 1), ("A4", 1), ("B4", 1), ("A4", 2), ("D5", 2),
    ("B4", 1), ("B4", 1), ("B4", 2), ("B4", 1), ("B4", 1), ("B4", 2), ("B4", 1), ("D5", 1), ("G4", 1.5), ("A4", .5),
    ("B4", 4), ("C5", 1), ("C5", 1), ("C5", 1.5), ("C5", .5), ("C5", 1), ("B4", 1), ("B4", 1), ("B4", .5), ("B4", .5),
    ("D5", 1), ("D5", 1), ("C5", 1), ("A4", 1), ("G4", 4),
]
ACORDES = ["G", "G", "G", "G", "C", "G", "A", "D", "G", "G", "G", "G", "C", "G", "D", "G"]  # 1 por compasso
TRIADE = {"G": ["G3", "B3", "D4"], "C": ["C4", "E4", "G4"], "D": ["D4", "F#4", "A4"], "A": ["A3", "C#4", "E4"]}
RAIZ = {"G": "G2", "C": "C3", "D": "D3", "A": "A2"}


def sino_nota(f, d):
    t = S.t_(d)
    s = (np.sin(2 * np.pi * f * t) + 0.45 * np.sin(2 * np.pi * 2.0 * f * t) * np.exp(-t * 4)
         + 0.25 * np.sin(2 * np.pi * 3.01 * f * t) * np.exp(-t * 7) + 0.12 * np.sin(2 * np.pi * 5.4 * f * t) * np.exp(-t * 12))
    return s * S.env(d, 0.002, 0.55)


def guizo(d=0.12):
    """Guizo de trenó: ruído agudo com várias batidinhas."""
    out = np.zeros(int(d * SR_))
    for k in range(4):
        S.add(out, S.bp_fft(S.ruido(0.05), 5000, 12000) * S.env(0.05, 0.0005, 0.012), k * 0.009, 0.6)
    return out


SR_ = S.SR


def trilha():
    out = np.zeros(int(DUR * SR_) + SR_)
    t = 0.0
    for nota, n in REFRAO:  # melodia em sino
        S.add(out, sino_nota(S.hz(nota), 1.4), t, 0.55)
        S.add(out, sino_nota(S.hz(nota) * 2, 0.8), t, 0.10)
        t += n * B
    for k in range(B_FIM):  # batida + guizos em colcheia + baixo
        tk = k * B
        S.add(out, S.kick(), tk, 0.75 if k % 2 == 0 else 0.5)
        if k % 2 == 1:
            S.add(out, S.clap(), tk, 0.35)
        S.add(out, guizo(), tk, 0.45)
        S.add(out, guizo(), tk + B / 2, 0.3)
        a = ACORDES[(k // 4) % 16]
        S.add(out, S.baixo(S.hz(RAIZ[a]), B * 0.9), tk, 0.5)
        if k % 4 == 0:
            S.add(out, S.acorde(TRIADE[a], B * 3.9, S.rhodes), tk, 0.35)
    n = int(DUR * SR_)
    out = out[:n]
    f = int(0.6 * SR_)
    out[-f:] *= np.linspace(1, 0, f)
    return out


# ------------------------------------------------------------------ vídeo
def main():
    import imageio_ffmpeg
    ff = imageio_ffmpeg.get_ffmpeg_exe()
    grupos, ordem = {}, []
    for c in C.combos():
        s = c["slug"]
        grupos.setdefault("final" if s.startswith(("combo-final", "final-girl")) else s.split("-")[0], []).append(c)
    while any(grupos.values()):
        for g in list(grupos):
            if grupos[g]:
                ordem.append(grupos[g].pop(0))
    artes = [Image.open(os.path.join(C.OUT, f"{c['slug']}.png")).convert("RGB") for c in ordem]
    selos = [selo(pct(c)) for c in ordem]
    print([(c["slug"], pct(c)) for c in ordem])
    bgs = []
    for a in artes:
        b = a.resize((H, H)).crop(((H - W) // 2, 0, (H - W) // 2 + W, H)).filter(ImageFilter.GaussianBlur(30))
        bgs.append(Image.blend(b, Image.new("RGB", b.size, (60, 25, 5)), 0.35).convert("RGBA"))
    grade = Image.new("RGB", (W, H), BORDA)
    cells = {}
    for lin, col, p in GRADE:
        w, h = G.CX[col][1] - G.CX[col][0], G.CY[lin][1] - G.CY[lin][0]
        cells[(lin, col)] = ImageOps.fit(Image.open(os.path.join(SITE, p)).convert("RGB"), (w, h), Image.LANCZOS)
        grade.paste(cells[(lin, col)], (G.CX[col][0], G.CY[lin][0]))
    grade_esc = Image.blend(grade.filter(ImageFilter.GaussianBlur(14)), Image.new("RGB", grade.size, (50, 12, 8)),
                            0.5).convert("RGBA")
    let, ofe = letreiro(), oferta()

    tmp = os.path.join(OUT, "_combos_natal.mp4")
    p = subprocess.Popen([ff, "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r",
                          str(FPS), "-i", "-", "-c:v", "libx264", "-crf", "17", "-pix_fmt", "yuv420p", tmp],
                         stdin=subprocess.PIPE)
    ev = []
    for i in range(int(DUR * FPS)):
        t = i / FPS
        bt = t / B
        if bt < B_TIT:  # grade: uma caixa por batida (a partir da batida 1)
            fr = Image.new("RGB", (W, H), BORDA)
            for k, (lin, col, _) in enumerate(GRADE):
                x0, y0 = G.CX[col][0], G.CY[lin][0]
                if bt >= k + 1:
                    fr.paste(cells[(lin, col)], (x0, y0))
                else:
                    fr.paste((10, 8, 8), (x0, y0, G.CX[col][1], G.CY[lin][1]))
            fr = fr.convert("RGBA")
        elif bt < B_COMBO or bt >= B_FECHO:  # letreiro sobre a grade escurecida
            b0 = B_TIT if bt < B_COMBO else B_FECHO
            u = (t - b0 * B)
            a = min(1, u / 0.25)
            fr = Image.blend(grade.convert("RGBA"), grade_esc, a)
            cola_esc(fr, let, W / 2, 760, pop(u))
            cola_esc(fr, ofe, W / 2, 1300, pop(u - 2 * B), rot=-3)
        else:
            k = int((bt - B_COMBO) // 2)
            u = t - (B_COMBO + 2 * k) * B
            fr = bgs[k].copy()
            z = 1.0 + 0.03 * u / (2 * B)
            a = artes[k].resize((int(1000 * z), int(1000 * z)), Image.BICUBIC)
            m = Image.new("L", a.size, 0)
            ImageDraw.Draw(m).rounded_rectangle((0, 0, a.width - 1, a.height - 1), 34, fill=255)
            a = a.convert("RGBA")
            a.putalpha(m)
            fr.alpha_composite(a, (int(W / 2 - a.width / 2), int(1040 - a.height / 2)))
            fr.alpha_composite(let.resize((W * 2 // 3, 600)).crop((0, 0, W * 2 // 3, 360)), (W // 6, 70))
            cola_esc(fr, selos[k], 165, 600, pop(u - B))   # o selo bate na 2ª batida de cada combo
        p.stdin.write(fr.convert("RGB").tobytes())
    p.stdin.close()
    p.wait()
    # efeitos: "tic" em cada caixa que acende, estalo nos selos e no letreiro
    for k in range(9):
        ev.append(((k + 1) * B, S.tic(k % 2 == 0), 0.5))
    for b0 in (B_TIT, B_FECHO):
        ev.append((b0 * B, S.sino(), 0.35))
        ev.append(((b0 + 2) * B, S.cartao(), 0.6))
    for k in range(21):
        ev.append(((B_COMBO + 2 * k + 1) * B, S.cartao(), 0.45))
    for modo in ("com_som", "para_musica"):
        wav = os.path.join(OUT, f"_combos_natal_{modo}.wav")
        S.grava(wav, DUR, ev if modo == "com_som" else [], trilha() if modo == "com_som" else None,
                musica_ganho=0.55, fx_ganho=0.55)
        fin = os.path.join(OUT, f"combos_natal_stories_{modo}_final.mp4")
        af = ["-af", "loudnorm=I=-15.5:TP=-2"] if modo == "com_som" else []
        subprocess.run([ff, "-v", "error", "-y", "-i", tmp, "-i", wav, "-c:v", "copy", "-c:a", "aac", "-b:a", "192k"]
                       + af + ["-shortest", "-movflags", "+faststart", fin], check=True)
        os.remove(wav)
        print(fin)
    os.remove(tmp)


if __name__ == "__main__":
    main()
