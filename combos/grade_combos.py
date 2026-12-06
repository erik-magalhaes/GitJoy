#!/usr/bin/env python3
"""Stories dos COMBOS na trend de Natal "grade 3x3 → fotos no ritmo" (6/dez/2026, pedido dela). Mesmos tempos medidos
da referência que estão em becas-reels/grade_natal.py: na grade acendem as fotos do SITE (fundo laranja) dos jogos dos
combos; em 2,47 s vira tela cheia e passa UMA ARTE DE COMBO POR BATIDA (21 batidas = 21 combos); de 12 s em diante o
fecho "escolhe o seu aqui:" + seta e espaço do adesivo de link.

    /usr/bin/python3 grade_combos.py     # out/divulga/grade_combos_stories_{para_musica,com_trend}_final.mp4
"""
import os
import subprocess
import sys

from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageOps

import combos as C
import divulga as DV
from combos import E, MAR, PET, AMA, BR

REPO = C.REPO
sys.path.insert(0, os.path.join(REPO, "becas-reels"))
import grade_natal as G  # noqa: E402

W, H, FPS = 1080, 1920, 30
OUT = os.path.join(C.OUT, "divulga")
SITE = os.path.join(REPO, "site-fundo", "out")
FONTE = G.FONTE
BORDA = (128, 30, 30)
# 6/dez (ela): SEM tela final de link — no Stories o adesivo fica o vídeo TODO, então a tela final com espaço só no fim
# não funciona. O vídeo acaba na última arte (12 s); o adesivo vai embaixo da arte (y ≈ 1610–1880, só o fundo desfocado).
# --v1 (6/dez, ela: "só a primeira versão, sem a tela final"): sem selos de %, sem fecho; a última arte segue até a música acabar
V1 = "--v1" in sys.argv
DUR = 12.9   # 6/dez: com o áudio da referência (a música acaba em ~12,9 s); 12,0–12,9 = '-66%' sobre a grade

# fotos do site (fundo laranja; os Marvel United das fotos novas padronizadas)
GRADE = {
    (0, 0): "orig/hitster.jpg",
    (0, 1): "orig/final-girl.jpg",
    (0, 2): "novas/marvel-united.jpg",
    (1, 0): "orig/duo-regna.jpg",
    (1, 1): "orig/dungeon-fighter.jpg",
    (1, 2): "novas/marvel-united-x-men.jpg",
    (2, 0): "orig/awkward-guests.jpg",
    (2, 1): "orig/hitster-lado-b.jpg",
    (2, 2): "orig/glifos.jpg",
}


def cel(path, w, h):
    im = Image.open(os.path.join(SITE, path)).convert("RGB")
    return ImageOps.fit(im, (w, h), Image.LANCZOS, centering=(0.5, 0.5))


def letreiro():
    im = Image.new("RGBA", (W, 420), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    f = ImageFont.truetype(FONTE, 170)
    d.text((W / 2, 70), "CHEGARAM OS", font=E.fig(40, 900), fill=BR, anchor="mm")
    d.text((W / 2, 215), "Combos", font=f, fill=BR, anchor="mm")
    d.text((W / 2, 355), "no nosso site", font=E.fig(36, 800), fill=BR, anchor="mm")
    sh = Image.new("RGBA", im.size, (0, 0, 0, 0))
    sh.paste((60, 20, 0, 170), (0, 0), im.split()[3])
    sh = sh.filter(ImageFilter.GaussianBlur(9))
    out = Image.new("RGBA", im.size, (0, 0, 0, 0))
    out.alpha_composite(sh, (0, 4))
    out.alpha_composite(im)
    return out


def tela_combo(arte, bg, u):
    fr = bg.copy()
    z = 1.0 + 0.04 * u
    a = arte.resize((int(1000 * z), int(1000 * z)), Image.BICUBIC)
    m = Image.new("L", a.size, 0)
    ImageDraw.Draw(m).rounded_rectangle((0, 0, a.width - 1, a.height - 1), 34, fill=255)
    a = a.convert("RGBA")
    a.putalpha(m)
    fr.alpha_composite(a, (int(W / 2 - a.width / 2), int(1090 - a.height / 2)))
    return fr


def fecho():
    img = DV.fundo(W, H)
    DV.faixa_topo(img, y=150)
    E.cola(img, E.titulo("CHEGARAM OS\nCOMBOS!", 120, BR), W / 2, 470, -2, 1, 1)
    E.cola(img, DV.caixas(["final-girl", "marvel-united", "hitster", "dungeon-fighter", "duo-regna"], 980, 380),
           W / 2, 830, 0, 1, 1)
    E.cola(img, E.pilula("21 combos com desconto no nosso site", 40, PET, BR, fonte_titulo=True), W / 2, 1110, -1, 1, 1)
    E.cola(img, E.pilula("escolhe o seu aqui:", 46, BR, MAR), W / 2, 1290, 0, 1, 1)
    s = Image.new("RGBA", (120, 140), (0, 0, 0, 0))
    dd = ImageDraw.Draw(s)
    pts = [(42, 0), (78, 0), (78, 70), (112, 70), (60, 136), (8, 70), (42, 70)]
    dd.polygon(pts, fill=DV.VERM)
    dd.line(pts + [pts[0]], fill=MAR, width=6)
    E.cola(img, s, W / 2, 1400, 0, 0.6, 1)   # espaço livre pro adesivo de link: y ≈ 1480–1680
    return img.convert("RGBA")


def main():
    import imageio_ffmpeg
    ff = imageio_ffmpeg.get_ffmpeg_exe()
    ordem = []
    grupos = {}
    for c in C.combos():
        s = c["slug"]
        grupos.setdefault("final" if s.startswith(("combo-final", "final-girl")) else s.split("-")[0], []).append(s)
    while any(grupos.values()):
        for g in list(grupos):
            if grupos[g]:
                ordem.append(grupos[g].pop(0))
    artes = [Image.open(os.path.join(C.OUT, f"{s}.png")).convert("RGB") for s in ordem]
    bgs = []
    for a in artes:
        b = a.resize((H, H)).crop(((H - W) // 2, 0, (H - W) // 2 + W, H)).filter(ImageFilter.GaussianBlur(30))
        bgs.append(Image.blend(b, Image.new("RGB", b.size, (60, 25, 5)), 0.35).convert("RGBA"))
    let = letreiro()
    import grade_combos2 as G2
    cb = {c["slug"]: c for c in C.combos()}
    selos = [G2.selo(G2.pct(cb[s])) for s in ordem]
    grade = Image.new("RGB", (W, H), BORDA)
    cells = {k: cel(p, G.CX[k[1]][1] - G.CX[k[1]][0], G.CY[k[0]][1] - G.CY[k[0]][0]) for k, p in GRADE.items()}
    for (lin, col), im in cells.items():
        grade.paste(im, (G.CX[col][0], G.CY[lin][0]))
    oferta = G2.oferta()
    grade_esc = Image.blend(grade.filter(ImageFilter.GaussianBlur(14)), Image.new("RGB", grade.size, (50, 12, 8)), 0.5)
    tmp = os.path.join(OUT, "_grade_combos.mp4")
    p = subprocess.Popen([ff, "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r",
                          str(FPS), "-i", "-", "-c:v", "libx264", "-crf", "17", "-pix_fmt", "yuv420p", tmp],
                         stdin=subprocess.PIPE)
    for i in range(int(DUR * FPS)):
        t = i / FPS
        if t < G.T_CHEIA:
            fr = Image.new("RGB", (W, H), BORDA)
            for (lin, col), t0 in G.ACENDE.items():
                x0, y0 = G.CX[col][0], G.CY[lin][0]
                if t >= t0:
                    fr.paste(cells[(lin, col)], (x0, y0))
                else:
                    fr.paste((10, 8, 8), (x0, y0, G.CX[col][1], G.CY[lin][1]))
        elif t >= G.T_FIM and not V1:  # fecho curto: grade escurecida + até 66% (sem espaço de link)
            fr = Image.blend(grade, grade_esc, min(1, (t - G.T_FIM) / 0.15)).convert("RGBA")
            fr.alpha_composite(let, (0, 520))
            G2.cola_esc(fr, oferta, W / 2, 1100, G2.pop(t - G.T_FIM), rot=-3)
        else:
            k = max(j for j, c in enumerate(G.CORTES) if c <= t)
            t1 = G.CORTES[k + 1] if k + 1 < len(G.CORTES) else G.T_FIM
            u = min(1.0, (t - G.CORTES[k]) / (t1 - G.CORTES[k]))
            fr = tela_combo(artes[k % len(artes)], bgs[k % len(artes)], u)
            fr.alpha_composite(let, (0, 90))
            if not V1:
                G2.cola_esc(fr, selos[k % len(artes)], 165, 600, G2.pop(t - G.CORTES[k], 0.12))
        p.stdin.write(fr.convert("RGB").tobytes())
    p.stdin.close()
    p.wait()
    sem = os.path.join(OUT, f"grade_combos_stories{'_v1' if V1 else ''}_para_musica_final.mp4")
    subprocess.run([ff, "-v", "error", "-y", "-i", tmp, "-f", "lavfi", "-t", str(DUR), "-i",
                    "anullsrc=r=48000:cl=stereo", "-c:v", "copy", "-c:a", "aac", "-shortest", "-movflags", "+faststart",
                    sem], check=True)
    print(sem)
    if G.REF:
        com = os.path.join(OUT, f"grade_combos_stories{'_v1' if V1 else ''}_com_trend_final.mp4")
        subprocess.run([ff, "-v", "error", "-y", "-i", tmp, "-i", G.REF, "-map", "0:v", "-map", "1:a", "-c:v", "copy",
                        "-c:a", "aac", "-b:a", "192k", "-af", f"afade=t=out:st={DUR - 0.3}:d=0.3", "-shortest",
                        "-movflags", "+faststart", com], check=True)
        print(com)
    os.remove(tmp)


if __name__ == "__main__":
    main()
