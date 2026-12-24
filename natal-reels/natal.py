"""Feliz Natal da Sua Vez (24/dez/2026): árvore de Natal montada com as caixas do acervo, estrela = logo,
bolinhas com as cenas reais do ano; uma bolinha abre em tela cheia numa montagem de agradecimento
("obrigado por cada partida...") e volta pra árvore: FELIZ NATAL. SEM som (eles põem a música no Instagram).

    python3 natal.py --frame 3 8 20      quadros de teste em out/frames.jpg
    python3 natal.py                     out/natal_final.mp4
"""
import math
import os
import random
import subprocess
import sys
from functools import lru_cache

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

ROOT = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(ROOT)
sys.path.insert(0, os.path.join(REPO, "assinatura-reels"))
import estilo as E  # noqa: E402

OUT = os.path.join(ROOT, "out")
CACHE = os.path.join(OUT, "_cache")
W, H, FPS = 1080, 1920, 30
ACERVO = os.path.join(REPO, "hobby-reels", "assets", "acervo")
VERDE, VERDE2 = (8, 52, 34), (3, 26, 18)
OURO, VERMELHO = (255, 205, 70), (214, 40, 46)

# árvore: de baixo pra cima (5, 4, 3, 2, 1 caixas)
CAIXAS = [["ticket_to_ride", "wingspan", "dixit", "king_of_tokyo", "hitster"],
          ["santorini", "art_society", "coup_inquisition", "flamecraft"],
          ["passaporte_mundo", "take_time", "sea_salt_paper"],
          ["hive", "the_mind"],
          ["telma"]]
BASE_Y, ROW_H, BOX_W = 1495, 200, 202
T_CAI = 0.5        # primeira caixa começa a cair
PASSO = 0.24       # uma caixa por passo
DUR_QUEDA = 0.42

# cenas do ano (arquivo, início em s): 1 s cada
CLIPES = [("becas-reels/brutos/nov20/180822.mp4", 5.5, "OBRIGADO POR CADA MESA CHEIA,"),
          ("becas-reels/brutos/nov20/180822.mp4", 27.5, "OBRIGADO POR CADA MESA CHEIA,"),
          ("artsociety-reels/brutos/dez19/155839.mp4", 9.0, "CADA JOGO NOVO NA MESA,"),
          ("boop-reels/brutos/110827.mp4", 4.0, "CADA JOGO NOVO NA MESA,"),
          ("gravados-reels/brutos/coop/VID_20261101_085111_316.mp4", 5.0, "CADA PARTIDA DIFÍCIL,"),
          ("gravados-reels/brutos/coop/20261017_140020.mp4", 5.0, "CADA PARTIDA DIFÍCIL,"),
          ("gravados-reels/brutos/coop/VID_20261018_153721_103.mp4", 22.0, "CADA VITÓRIA..."),
          ("gravados-reels/brutos/coop/20261017_135233.mp4", 2.5, "CADA VITÓRIA..."),
          ("becas-reels/brutos/nov06/20261106_150657.mp4", 2.5, "...E CADA REVANCHE!"),
          ("gravados-reels/brutos/dez17/092506.mp4", 4.5, "...E CADA REVANCHE!"),
          ("artsociety-reels/brutos/dez19/161748.mp4", 4.5, "OBRIGADO POR JOGAR COM A GENTE!")]
DCLIP = 1.0
# bolinhas na árvore: (x, y, clipe)
BOLAS = [(225, 1445, 10), (855, 1445, 2), (380, 1245, 4), (700, 1245, 6), (540, 1065, 0)]
R_BOLA = 74
T_BOLAS = 5.6
T_ZOOM = 7.0             # a bolinha do meio abre em tela cheia
D_ZOOM = 0.7
T_MONT = T_ZOOM + D_ZOOM
T_VOLTA = T_MONT + len(CLIPES) * DCLIP
D_VOLTA = 0.7
T_FIM = T_VOLTA + D_VOLTA
DUR = T_FIM + 6.5


def ease(u):
    u = min(1, max(0, u))
    return u * u * (3 - 2 * u)


def back(u):
    u = min(1, max(0, u))
    c = 1.7
    return 1 + (c + 1) * (u - 1) ** 3 + c * (u - 1) ** 2


# ---------- fundo ----------
@lru_cache(None)
def fundo_base():
    y = np.linspace(0, 1, H)[:, None]
    x = np.linspace(-1, 1, W)[None, :]
    r = np.sqrt(x ** 2 + ((y - 0.55) * 1.6) ** 2)
    k = np.clip(r / 1.3, 0, 1)[..., None]
    a = np.array(VERDE, float) * (1 - k) + np.array(VERDE2, float) * k
    im = Image.fromarray(a.astype(np.uint8)).convert("RGBA")
    # bokeh de luzinhas
    rnd = random.Random(7)
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    for _ in range(46):
        cx, cy, rr = rnd.uniform(0, W), rnd.uniform(0, H), rnd.uniform(14, 48)
        c = rnd.choice([(255, 210, 120), (255, 120, 110), (140, 220, 160), (255, 240, 210)])
        d.ellipse((cx - rr, cy - rr, cx + rr, cy + rr), fill=c + (rnd.randint(26, 60),))
    lay = lay.filter(ImageFilter.GaussianBlur(5))
    im.alpha_composite(lay)
    return im


NEVE = [(random.Random(i).uniform(0, W), random.Random(i + 99).uniform(0, H), random.Random(i + 7).uniform(2, 6),
         random.Random(i + 3).uniform(40, 110)) for i in range(110)]


def neve(img, t, alpha=1.0):
    d = ImageDraw.Draw(img)
    for x0, y0, r, v in NEVE:
        y = (y0 + v * t * 1.4) % (H + 20) - 10
        x = x0 + 18 * math.sin(t * 0.9 + y0)
        d.ellipse((x - r, y - r, x + r, y + r), fill=(255, 255, 255, int(190 * alpha * min(1, r / 4))))


# ---------- árvore ----------
@lru_cache(None)
def caixa(nome):
    im = Image.open(os.path.join(ACERVO, nome + ".png")).convert("RGBA")
    im = im.crop(im.getbbox())
    s = min(BOX_W / im.width, ROW_H * 1.12 / im.height)
    return im.resize((int(im.width * s), int(im.height * s)), Image.LANCZOS)


def lugares():
    out = []
    for r, linha in enumerate(CAIXAS):
        n = len(linha)
        y = BASE_Y - r * ROW_H * 0.84
        for i, nome in enumerate(linha):
            x = W / 2 + (i - (n - 1) / 2) * BOX_W * 0.98
            out.append((nome, x, y, (-4, 3, -2, 4, -3)[(r + i) % 5]))
    return out


LUG = lugares()
T_ESTRELA = T_CAI + len(LUG) * PASSO + 0.25


def sombra_caixa(im):
    a = np.asarray(im)[..., 3]
    s = Image.new("RGBA", im.size, (0, 0, 0, 0))
    s.putalpha(Image.fromarray((a * 0.5).astype(np.uint8)).filter(ImageFilter.GaussianBlur(6)))
    return s


def tronco(img):
    d = ImageDraw.Draw(img)
    x, y = W / 2, BASE_Y + ROW_H * 0.48
    d.rounded_rectangle((x - 70, y, x + 70, y + 120), 10, fill=(110, 62, 30), outline=E.MARROM, width=6)
    d.rounded_rectangle((x - 150, y + 100, x + 150, y + 190), 18, fill=VERMELHO, outline=E.MARROM, width=7)
    d.rectangle((x - 18, y + 100, x + 18, y + 190), fill=OURO)


def guirlanda_pts():
    """fio de luz em zigue-zague pela árvore"""
    pts = []
    for r in range(4):
        yb = BASE_Y - r * ROW_H * 0.84 + ROW_H * 0.15
        larg = (len(CAIXAS[r]) * BOX_W) / 2 + 10
        larg2 = (len(CAIXAS[r + 1]) * BOX_W) / 2 + 10
        a, b = ((W / 2 - larg, yb), (W / 2 + larg2, yb - ROW_H * 0.84)) if r % 2 == 0 else \
            ((W / 2 + larg, yb), (W / 2 - larg2, yb - ROW_H * 0.84))
        for k in range(30):
            u = k / 29
            pts.append((a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u + 26 * math.sin(math.pi * u)))
    return pts


GUI = guirlanda_pts()


def guirlanda(img, t, acende):
    if acende <= 0:
        return
    d = ImageDraw.Draw(img)
    n = int(len(GUI) * min(1, acende))
    if n < 2:
        return
    d.line(GUI[:n], fill=(30, 60, 30), width=4)
    glow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    g = ImageDraw.Draw(glow)
    cores = [(255, 80, 80), (255, 210, 70), (120, 230, 140), (110, 190, 255)]
    for k in range(0, n, 4):
        x, y = GUI[k]
        c = cores[(k // 4) % 4]
        on = 0.6 + 0.4 * math.sin(t * 5 + k)
        g.ellipse((x - 20, y - 20, x + 20, y + 20), fill=c + (int(110 * on),))
        d.ellipse((x - 9, y - 9, x + 9, y + 9), fill=c, outline=(40, 30, 20), width=2)
    img.alpha_composite(glow.filter(ImageFilter.GaussianBlur(9)))
    for k in range(0, n, 4):
        x, y = GUI[k]
        d.ellipse((x - 4, y - 6, x + 2, y), fill=(255, 255, 255, 200))


@lru_cache(None)
def estrela_img():
    lg = E.logo(250)
    return lg


def estrela(img, t):
    u = (t - T_ESTRELA) / 0.5
    if u <= 0:
        return
    cx = W / 2
    yt = BASE_Y - 4 * ROW_H * 0.84 - ROW_H * 0.95
    y = yt - 400 * (1 - back(u))
    # raios
    if u > 0.8:
        a = min(1, (u - 0.8) / 0.6)
        lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(lay)
        for k in range(14):
            ang = k * math.pi / 7 + t * 0.25
            d.polygon([(cx, y), (cx + 520 * math.cos(ang - 0.07), y + 520 * math.sin(ang - 0.07)),
                       (cx + 520 * math.cos(ang + 0.07), y + 520 * math.sin(ang + 0.07))], fill=(255, 220, 120, int(45 * a)))
        d.ellipse((cx - 190, y - 150, cx + 190, y + 150), fill=(255, 230, 150, int(90 * a)))
        img.alpha_composite(lay.filter(ImageFilter.GaussianBlur(14)))
    E.cola(img, estrela_img(), cx, y, rot=3 * math.sin(t * 2))


def arvore(img, t):
    tronco(img)
    for i, (nome, x, y, rot) in enumerate(LUG):
        t0 = T_CAI + i * PASSO
        if t < t0:
            continue
        u = (t - t0) / DUR_QUEDA
        yy = y - (1 - min(1, u) ** 2) * (y + 300) if u < 1 else y
        sq = 1.0
        if 1 <= u < 1.6:
            sq = 1 + 0.06 * math.sin((u - 1) / 0.6 * math.pi)
        im = caixa(nome)
        if sq != 1:
            im = im.resize((int(im.width * sq), int(im.height / sq)), Image.BILINEAR)
        sm = sombra_caixa(im)
        E.cola(img, sm, x + 6, yy + 10, rot=rot)
        E.cola(img, im, x, yy - (im.height - caixa(nome).height) / 2, rot=rot)


# ---------- cenas ----------
def cache_clipe(k):
    f, a, _ = CLIPES[k]
    pasta = os.path.join(CACHE, f"c{k:02d}")
    if not os.path.exists(os.path.join(pasta, "ok")):
        os.makedirs(pasta, exist_ok=True)
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", str(a), "-t", str(DCLIP + 0.5), "-i", os.path.join(REPO, f),
                        "-vf", f"fps={FPS},scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},"
                        "hqdn3d=2:2:3:3,eq=saturation=1.06:contrast=1.03,unsharp=5:5:0.4",
                        "-q:v", "3", os.path.join(pasta, "%04d.jpg")], check=True)
        open(os.path.join(pasta, "ok"), "w").close()
    return pasta


@lru_cache(64)
def quadro_clipe(k, i):
    pasta = cache_clipe(k)
    n = len([x for x in os.listdir(pasta) if x.endswith(".jpg")])
    return Image.open(os.path.join(pasta, f"{min(n, i + 1):04d}.jpg")).convert("RGBA")


def clipe_em(k, t_local):
    return quadro_clipe(k, max(0, int(t_local * FPS)))


def bola(img, x, y, r, conteudo, t):
    """bolinha de Natal com a cena dentro"""
    lay = Image.new("RGBA", (int(2 * r + 40), int(2 * r + 70)), (0, 0, 0, 0))
    cx, cy = lay.width / 2, r + 50
    c = conteudo.resize((int(2 * r), int(2 * r * H / W)), Image.BILINEAR)
    c = c.crop((0, (c.height - 2 * r) // 2, 2 * r, (c.height - 2 * r) // 2 + 2 * r))
    m = Image.new("L", c.size, 0)
    ImageDraw.Draw(m).ellipse((0, 0, 2 * r - 1, 2 * r - 1), fill=255)
    lay.paste(c, (int(cx - r), int(cy - r)), m)
    d = ImageDraw.Draw(lay)
    d.ellipse((cx - r, cy - r, cx + r, cy + r), outline=OURO, width=7)
    d.ellipse((cx - r * 0.55, cy - r * 0.7, cx - r * 0.2, cy - r * 0.45), fill=(255, 255, 255, 120))
    d.rounded_rectangle((cx - 18, cy - r - 22, cx + 18, cy - r + 4), 5, fill=OURO, outline=E.MARROM, width=3)
    d.ellipse((cx - 9, cy - r - 36, cx + 9, cy - r - 18), outline=OURO, width=4)
    E.cola(img, lay, x, y - 25, rot=4 * math.sin(t * 1.7 + x))


def bolas(img, t, menos=None):
    for j, (x, y, k) in enumerate(BOLAS):
        if j == menos:
            continue
        u = (t - T_BOLAS - j * 0.12) / 0.35
        if u <= 0:
            continue
        r = R_BOLA * back(u)
        if r < 4:
            continue
        bola(img, x, y, r, clipe_em(k, (t - T_BOLAS) % DCLIP), t)


def legenda_topo(img, txt, t0, t):
    u = ease((t - t0) / 0.3)
    if u <= 0:
        return
    tt = E.titulo(txt, 78, cor=E.BRANCO, larg_max=960)
    E.cola(img, tt, W / 2, 300 - 40 * (1 - u), alpha=u)


def cena_arvore(t, sem_bola_central=False):
    img = fundo_base().copy()
    neve(img, t, 0.7)
    arvore(img, t)
    guirlanda(img, t, (t - (T_ESTRELA - 0.3)) / 0.8)
    estrela(img, t)
    bolas(img, t, menos=4 if sem_bola_central else None)
    return img


def montagem(t):
    i = min(len(CLIPES) - 1, int((t - T_MONT) / DCLIP))
    tl = t - T_MONT - i * DCLIP
    img = clipe_em(i, tl).copy()
    # vinheta + moldura de pisca-pisca e neve
    d = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    g = ImageDraw.Draw(d)
    g.rectangle((0, 0, W, 430), fill=(0, 0, 0, 90))
    img.alpha_composite(d.filter(ImageFilter.GaussianBlur(60)))
    luzinhas(img, t)
    neve(img, t, 0.55)
    frase = CLIPES[i][2]
    j0 = i
    while j0 > 0 and CLIPES[j0 - 1][2] == frase:
        j0 -= 1
    legenda_topo(img, frase, T_MONT + j0 * DCLIP, t)
    return img


def luzinhas(img, t):
    d = ImageDraw.Draw(img)
    pts = [(x, 60 + 45 * math.sin(math.pi * ((x % 360) / 360))) for x in range(-20, W + 21, 12)]
    d.line(pts, fill=(25, 45, 25), width=4)
    glow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    g = ImageDraw.Draw(glow)
    cores = [(255, 80, 80), (255, 210, 70), (120, 230, 140), (110, 190, 255)]
    for k, (x, y) in enumerate(pts[::5]):
        c = cores[k % 4]
        on = 0.55 + 0.45 * math.sin(t * 6 + k * 1.3)
        g.ellipse((x - 22, y - 12, x + 22, y + 32), fill=c + (int(120 * on),))
        d.ellipse((x - 9, y + 2, x + 9, y + 22), fill=c, outline=(40, 30, 20), width=2)
    img.alpha_composite(glow.filter(ImageFilter.GaussianBlur(9)))


def iris(base, cheia, x, y, r):
    m = Image.new("L", (W, H), 0)
    ImageDraw.Draw(m).ellipse((x - r, y - r, x + r, y + r), fill=255)
    out = base.copy()
    out.paste(cheia, (0, 0), m)
    d = ImageDraw.Draw(out)
    d.ellipse((x - r, y - r, x + r, y + r), outline=OURO, width=max(4, int(7 + r / 60)))
    return out


def final(img, t):
    u = (t - T_FIM - 0.2) / 0.5
    if u <= 0:
        return
    s = back(u)
    tt = E.titulo("FELIZ NATAL!", 150, cor=OURO, larg_max=980)
    E.cola(img, tt, W / 2, 270, esc=max(0.01, s), rot=-3)
    u2 = ease((t - T_FIM - 0.8) / 0.4)
    if u2 > 0:
        E.cola(img, E.titulo("QUE 2027 VENHA COM\nA MESA CHEIA!", 64, cor=E.BRANCO, larg_max=960), W / 2, 440 + 30 * (1 - u2),
              alpha=u2)
    u3 = ease((t - T_FIM - 1.4) / 0.4)
    if u3 > 0:
        p = E.pilula("COM CARINHO, ERIK E JÉSSICA · SUA VEZ", 36, cor=VERMELHO, cor_txt=E.BRANCO)
        E.cola(img, p, W / 2, 1835, alpha=u3)


def quadro(t):
    if t < T_ZOOM:
        img = cena_arvore(t)
        if t > 4.3:
            legenda_topo(img, "2026 FOI CHEIO\nDE JOGO...", 4.3, t)
        return img
    x0, y0, k0 = BOLAS[4]
    rmax = math.hypot(max(x0, W - x0), max(y0, H - y0)) + 20
    if t < T_MONT:
        u = ease((t - T_ZOOM) / D_ZOOM)
        base = cena_arvore(t, sem_bola_central=True)
        legenda_topo(base, "2026 FOI CHEIO\nDE JOGO...", 4.3, t)
        cheia = montagem(T_MONT)
        return iris(base, cheia, x0, y0 - 25, R_BOLA + (rmax - R_BOLA) * u)
    if t < T_VOLTA:
        return montagem(t)
    if t < T_FIM:
        u = ease((t - T_VOLTA) / D_VOLTA)
        base = cena_arvore(t, sem_bola_central=True)
        cheia = montagem(T_VOLTA - 1 / FPS)
        return iris(base, cheia, x0, y0 - 25, rmax + (R_BOLA - rmax) * u)
    img = cena_arvore(t)
    final(img, t)
    return img


def render_frame(i):
    return np.asarray(quadro(i / FPS).convert("RGB"))


def main():
    os.makedirs(OUT, exist_ok=True)
    for k in range(len(CLIPES)):
        cache_clipe(k)
    if "--frame" in sys.argv:
        ts = [float(x) for x in sys.argv[sys.argv.index("--frame") + 1:]]
        ims = [Image.fromarray(render_frame(int(t * FPS))).resize((360, 640)) for t in ts]
        o = Image.new("RGB", (360 * min(6, len(ims)), 640 * ((len(ims) + 5) // 6)))
        for k, im in enumerate(ims):
            o.paste(im, (360 * (k % 6), 640 * (k // 6)))
        o.save(os.path.join(OUT, "frames.jpg"), quality=88)
        print("duração", round(DUR, 2))
        return
    from multiprocessing import Pool
    n = int(DUR * FPS)
    saida = os.path.join(OUT, "natal_final.mp4")
    pr = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                           "-framerate", str(FPS), "-i", "-", "-f", "lavfi", "-i", "anullsrc=r=44100:cl=stereo",
                           "-c:v", "libx264", "-crf", "18", "-preset", "medium", "-pix_fmt", "yuv420p",
                           "-c:a", "aac", "-shortest", "-movflags", "+faststart", saida], stdin=subprocess.PIPE)
    with Pool(4) as pool:
        for fr in pool.imap(render_frame, range(n), chunksize=8):
            pr.stdin.write(fr.tobytes())
    pr.stdin.close()
    pr.wait()
    print("ok", saida, round(DUR, 2), "s")


if __name__ == "__main__":
    main()
