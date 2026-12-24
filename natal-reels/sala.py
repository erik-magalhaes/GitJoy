"""Feliz Natal v2 (24/dez): sala de Natal do Gemini (Veo, assets/gemini_sala.mp4, 720x1280 24 fps 10 s) com o varal de
polaroides EM BRANCO; cada polaroide recebe uma cena de jogo deles (achada quadro a quadro pelo branco). A câmera entra
na polaroide do meio -> montagem em tela cheia com o agradecimento -> sai de volta pra sala, que segue o empurrão da
câmera até a janela: "Feliz Natal". SEM som.

    python3 sala.py --frame 2 5.3 8 17 21 24
    python3 sala.py
"""
import math, os, subprocess, sys
from functools import lru_cache
import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

ROOT = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(ROOT)
OUT = os.path.join(ROOT, "out")
CACHE = os.path.join(OUT, "_cache2")
W, H, FPS = 1080, 1920, 30
VFPS = 24
SALA = os.path.join(ROOT, "assets", "gemini_sala.mp4")
FONTE = os.path.join(REPO, "comum", "fontes")
F_SERIF = os.path.join(FONTE, "DMSerifDisplay-Regular.ttf")
F_SCRIPT = os.path.join(FONTE, "GreatVibes-Regular.ttf")
CREME, OURO = (255, 241, 214), (255, 206, 110)

# polaroides, da esquerda pra direita
POLA = [("becas-reels/brutos/nov20/180822.mp4", 29.0),
        ("artsociety-reels/brutos/dez19/155839.mp4", 9.0),
        ("gravados-reels/brutos/coop/VID_20261101_085111_316.mp4", 11.0),
        ("boop-reels/brutos/111147.mp4", 3.0),
        ("gravados-reels/brutos/coop/VID_20261018_153455_104.mp4", 6.0)]
MEIO = 2
# montagem em tela cheia
MONT = [("gravados-reels/brutos/coop/VID_20261101_085111_316.mp4", 11.0, "Obrigado por cada partida,"),
        ("gravados-reels/brutos/coop/VID_20261018_153455_104.mp4", 6.0, "Obrigado por cada partida,"),
        ("becas-reels/brutos/nov20/180822.mp4", 5.5, "cada mesa cheia,"),
        ("becas-reels/brutos/nov20/180822.mp4", 28.0, "cada mesa cheia,"),
        ("artsociety-reels/brutos/dez19/155839.mp4", 9.0, "cada jogo novo,"),
        ("gravados-reels/brutos/coop/20261017_135233.mp4", 2.5, "cada jogo novo,"),
        ("boop-reels/brutos/110659.mp4", 12.0, "e cada revanche!"),
        ("gravados-reels/brutos/dez17/092549.mp4", 5.0, "e cada revanche!"),
        ("artsociety-reels/brutos/dez19/160254.mp4", 5.0, "Obrigado por jogar com a gente!"),
        ("becas-reels/brutos/nov20/180822.mp4", 16.0, "Obrigado por jogar com a gente!")]
DC = 1.15
Q_IN = 110                 # quadro da sala em que a câmera entra na polaroide
T_A = Q_IN / VFPS          # 4,58 s
D_Z = 0.65
T_M = T_A + D_Z
T_O = T_M + len(MONT) * DC
T_S = T_O + D_Z
N_SALA = 240
T_FIM = T_S + (N_SALA - 1 - Q_IN) / VFPS
DUR = T_FIM + 2.0


def ease(u):
    u = min(1, max(0, u)); return u * u * (3 - 2 * u)


# ---------- sala ----------
def cache_sala():
    p = os.path.join(CACHE, "sala")
    if not os.path.exists(os.path.join(p, "ok")):
        os.makedirs(p, exist_ok=True)
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", SALA, "-vf",
                        f"scale={W}:{H}:flags=lanczos,unsharp=5:5:0.55", "-q:v", "2", os.path.join(p, "%04d.jpg")], check=True)
        open(os.path.join(p, "ok"), "w").close()
    return p


@lru_cache(8)
def sala(i):
    i = int(min(N_SALA - 1, max(0, i)))
    return cv2.cvtColor(cv2.imread(os.path.join(cache_sala(), f"{i + 1:04d}.jpg")), cv2.COLOR_BGR2RGB)


def acha_quads(f):
    hsv = cv2.cvtColor(f, cv2.COLOR_RGB2HSV)
    m = ((f.min(2) > 215) & (hsv[..., 1] < 30)).astype(np.uint8)
    m[1150:] = 0
    m = cv2.morphologyEx(m, cv2.MORPH_OPEN, np.ones((5, 5), np.uint8))
    n, lab, st, cen = cv2.connectedComponentsWithStats(m)
    big = sorted([i for i in range(1, n) if st[i, 4] > 4000], key=lambda i: -st[i, 4])[:5]
    big = sorted(big, key=lambda i: cen[i, 0])
    qs = []
    for i in big:
        cs, _ = cv2.findContours((lab == i).astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
        r = cv2.minAreaRect(max(cs, key=cv2.contourArea))
        (cx, cy), (w, h), a = r
        r = ((cx, cy), (w + 5, h + 5), a)
        b = cv2.boxPoints(r)
        # ordena: sup-esq, sup-dir, inf-dir, inf-esq
        s, d = b.sum(1), np.diff(b, axis=1)[:, 0]
        qs.append(np.array([b[s.argmin()], b[d.argmin()], b[s.argmax()], b[d.argmax()]], np.float32))
    return qs


@lru_cache(None)
def quads():
    p = os.path.join(CACHE, "quads.npy")
    if os.path.exists(p):
        return np.load(p)
    Q = np.array([acha_quads(sala(i)) for i in range(Q_IN + 1)])
    # suaviza no tempo
    S = Q.copy()
    for i in range(len(Q)):
        a, b = max(0, i - 3), min(len(Q), i + 4)
        S[i] = Q[a:b].mean(0)
    np.save(p, S)
    return S


# ---------- cenas ----------
def cache_clipe(f, a, d):
    nome = os.path.basename(f).split(".")[0] + f"_{a:.1f}"
    p = os.path.join(CACHE, nome)
    if not os.path.exists(os.path.join(p, "ok")):
        os.makedirs(p, exist_ok=True)
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", str(a), "-t", str(d), "-i", os.path.join(REPO, f), "-vf",
                        f"fps={FPS},scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},"
                        "hqdn3d=2:2:3:3,eq=saturation=1.04:contrast=1.03:gamma=1.02,"
                        "colorbalance=rs=0.03:gs=0.01:bs=-0.03:rm=0.03:bm=-0.03,unsharp=5:5:0.35",
                        "-q:v", "3", os.path.join(p, "%04d.jpg")], check=True)
        open(os.path.join(p, "ok"), "w").close()
    return p


@lru_cache(48)
def clipe(f, a, d, i):
    p = cache_clipe(f, a, d)
    n = len([x for x in os.listdir(p) if x.endswith(".jpg")])
    k = i % (2 * n - 2) if n > 1 else 0          # vai e volta se acabar
    k = k if k < n else 2 * n - 2 - k
    return cv2.cvtColor(cv2.imread(os.path.join(p, f"{k + 1:04d}.jpg")), cv2.COLOR_BGR2RGB)


def quadrado(img):
    """miolo quase quadrado da cena (a foto da polaroide)"""
    y0 = (H - W) // 2 - 60
    return img[y0:y0 + W, :]


def cola_quad(base, foto, q):
    h, w = foto.shape[:2]
    M = cv2.getPerspectiveTransform(np.float32([[0, 0], [w, 0], [w, h], [0, h]]), q.astype(np.float32))
    wf = cv2.warpPerspective(foto, M, (base.shape[1], base.shape[0]), flags=cv2.INTER_AREA)
    m = cv2.warpPerspective(np.full((h, w), 255, np.uint8), M, (base.shape[1], base.shape[0]))
    a = (m.astype(np.float32) / 255)[..., None]
    # sombra interna leve, pra parecer impresso
    return (base * (1 - a) + wf * a * 0.93).astype(np.uint8)


def sala_com_fotos(i, t):
    f = sala(i).copy()
    Q = quads()
    if i <= Q_IN:
        for k, (src, a) in enumerate(POLA):
            f = cola_quad(f, quadrado(clipe(src, a, 4.0, int(t * FPS))), Q[i][k])
    return f


def sala_tardia(i, t):
    """depois da montagem: polaroides seguem com as fotos paradas acompanhando pelo branco"""
    f = sala(i).copy()
    qs = acha_quads(f)
    if len(qs) == 5:
        for k, (src, a) in enumerate(POLA):
            f = cola_quad(f, quadrado(clipe(src, a, 4.0, int(t * FPS))), qs[k])
    else:
        # já saindo do quadro: pinta o branco que sobrou com a foto mais próxima
        hsv = cv2.cvtColor(f, cv2.COLOR_RGB2HSV)
        m = ((f.min(2) > 215) & (hsv[..., 1] < 30)).astype(np.uint8)
        m[1150:] = 0
        n, lab, st, cen = cv2.connectedComponentsWithStats(m)
        for j in range(1, n):
            if st[j, 4] < 1500:
                continue
            x, y, w, h = st[j, :4]
            k = int(np.clip(round(cen[j, 0] / W * 4.2 - 0.1), 0, 4))
            ft = quadrado(clipe(POLA[k][0], POLA[k][1], 4.0, int(t * FPS)))
            sz = max(w, h) + 40
            ft = cv2.resize(ft, (sz, sz))
            ox = x - (sz - w) // 2 if cen[j, 0] > 30 else x + w - sz
            oy = y + h - sz if y <= 2 else y - (sz - h) // 2
            reg = lab == j
            reg = cv2.dilate(reg.astype(np.uint8), np.ones((5, 5), np.uint8)) > 0
            ys, xs = np.nonzero(reg)
            sx, sy = np.clip(xs - ox, 0, sz - 1), np.clip(ys - oy, 0, sz - 1)
            f[ys, xs] = (ft[sy, sx] * 0.93).astype(np.uint8)
    return f


def zoom_em(img, q, u):
    """aproxima a imagem até o quad q encher a largura (u 0..1)"""
    c = q.mean(0)
    lado = np.linalg.norm(q[1] - q[0])
    zmax = W * 1.02 / lado
    z = math.exp(math.log(zmax) * u)
    cx = W / 2 + (c[0] - W / 2) * 1  # centro de destino
    M = np.float32([[z, 0, W / 2 - z * c[0] * (u) - (1 - u) * (z - 1) * W / 2 * 0 - z * (W / 2) * (1 - u) + (W / 2) * (1 - u) * 0 ],
                    [0, z, 0]])
    # interpolação do ponto fixo: centro da tela -> centro do quad
    px = W / 2 + (c[0] - W / 2) * ease(min(1, u * 1.6))
    py = H / 2 + (c[1] - H / 2) * ease(min(1, u * 1.6))
    M = np.float32([[z, 0, W / 2 - z * px], [0, z, H / 2 - z * py]])
    return cv2.warpAffine(img, M, (W, H), flags=cv2.INTER_LINEAR), M


# ---------- texto ----------
@lru_cache(None)
def fonte(p, s):
    return ImageFont.truetype(p, s)


@lru_cache(64)
def texto_img(txt, path, s, cor, sombra=0.75, largura=980):
    f = fonte(path, s)
    linhas, cur = [], ""
    for w_ in txt.split():
        tst = (cur + " " + w_).strip()
        if f.getlength(tst) > largura and cur:
            linhas.append(cur); cur = w_
        else:
            cur = tst
    linhas.append(cur)
    lh = int(s * 1.12)
    tw = int(max(f.getlength(l) for l in linhas)) + 160
    th = lh * len(linhas) + 160
    im = Image.new("RGBA", (tw, th), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    for k, l in enumerate(linhas):
        d.text((tw / 2, 80 + k * lh + lh / 2), l, font=f, fill=cor + (255,), anchor="mm")
    a = im.split()[3]
    sh = Image.new("RGBA", im.size, (25, 10, 0, 0))
    sh.putalpha(a.filter(ImageFilter.GaussianBlur(14)).point(lambda v: int(min(255, v * 1.6 * sombra))))
    sh2 = Image.new("RGBA", im.size, (20, 8, 0, 0))
    sh2.putalpha(a.filter(ImageFilter.GaussianBlur(3)).point(lambda v: int(v * 0.7)))
    big = Image.new("RGBA", im.size, (20, 8, 0, 0))
    big.putalpha(a.filter(ImageFilter.MaxFilter(9)).filter(ImageFilter.GaussianBlur(38)).point(lambda v: int(min(255, v * 1.9 * sombra))))
    out = Image.alpha_composite(big, sh)
    out = Image.alpha_composite(out, sh2)
    out.alpha_composite(im)
    return out


def poe(img, t_img, cx, cy, alpha=1.0, dy=0):
    if alpha <= 0:
        return
    im = t_img
    if alpha < 1:
        im = im.copy(); im.putalpha(im.split()[3].point(lambda v: int(v * alpha)))
    img.alpha_composite(im, (int(cx - im.width / 2), int(cy - im.height / 2 + dy)))


@lru_cache(None)
def logo(w):
    im = Image.open(os.path.join(REPO, "voodoo-reels", "assets", "logo_suavez.png")).convert("RGBA")
    return im.resize((w, int(im.height * w / im.width)), Image.LANCZOS)


NEVE = [(np.random.RandomState(i).uniform(0, W), np.random.RandomState(i + 50).uniform(0, H),
         np.random.RandomState(i + 9).uniform(1.5, 4.5), np.random.RandomState(i + 3).uniform(50, 120)) for i in range(70)]


def neve(img, t, a=0.6):
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    for x0, y0, r, v in NEVE:
        y = (y0 + v * t) % (H + 20) - 10
        x = x0 + 14 * math.sin(t * 0.8 + y0)
        d.ellipse((x - r, y - r, x + r, y + r), fill=(255, 250, 240, int(200 * a)))
    img.alpha_composite(lay.filter(ImageFilter.GaussianBlur(1.2)))


@lru_cache(None)
def vinheta():
    y, x = np.mgrid[0:H, 0:W]
    r = np.sqrt(((x - W / 2) / (W * 0.75)) ** 2 + ((y - H / 2) / (H * 0.7)) ** 2)
    v = np.clip((r - 0.55) / 0.6, 0, 1) ** 1.5
    a = np.zeros((H, W, 4), np.uint8)
    a[..., :3] = (20, 8, 0)
    a[..., 3] = (v * 170).astype(np.uint8)
    return Image.fromarray(a)


def faixa_baixo():
    """degradê escuro no pé para o texto da montagem"""
    a = np.zeros((H, W, 4), np.uint8)
    y = np.arange(H)[:, None]
    a[..., 3] = (np.clip((y - 1100) / 500, 0, 1) * 150).astype(np.uint8).repeat(W, 1)
    a[..., :3] = (15, 6, 0)
    return Image.fromarray(a)


FAIXA = None


# ---------- quadro ----------
def montagem(t):
    k = min(len(MONT) - 1, max(0, int((t - T_M) / DC)))
    tl = max(0.0, t - T_M - k * DC)
    f = clipe(MONT[k][0], MONT[k][1], DC + 0.4, int(tl * FPS))
    # troca com fusão curta
    if k + 1 < len(MONT) and tl > DC - 0.18:
        u = (tl - (DC - 0.18)) / 0.18
        g = clipe(MONT[k + 1][0], MONT[k + 1][1], DC + 0.4, 0)
        f = (f * (1 - u) + g * u).astype(np.uint8)
    return f, k


def legenda(img, t):
    global FAIXA
    if FAIXA is None:
        FAIXA = faixa_baixo()
    img.alpha_composite(FAIXA)
    k = min(len(MONT) - 1, max(0, int((t - T_M) / DC)))
    frase = MONT[k][2]
    j = k
    while j > 0 and MONT[j - 1][2] == frase:
        j -= 1
    t0 = T_M + j * DC
    j2 = k
    while j2 + 1 < len(MONT) and MONT[j2 + 1][2] == frase:
        j2 += 1
    t1 = T_M + (j2 + 1) * DC
    a = min(ease((t - t0) / 0.35), ease((t1 - t) / 0.25) if j2 + 1 < len(MONT) else 1)
    poe(img, texto_img(frase, F_SERIF, 92, CREME, largura=900), W / 2, 1420, alpha=a, dy=20 * (1 - a))


def final(img, t):
    u = ease((t - T_S - 0.6) / 1.0)
    if u > 0:
        poe(img, texto_img("Feliz Natal", F_SCRIPT, 200, OURO, sombra=1.0, largura=1060), W / 2, 760, alpha=u, dy=30 * (1 - u))
    u2 = ease((t - T_S - 1.6) / 0.8)
    if u2 > 0:
        poe(img, texto_img("Que 2027 venha com a mesa cheia!", F_SERIF, 66, CREME, sombra=1.0, largura=560),
            W / 2, 940, alpha=u2, dy=20 * (1 - u2))
    u3 = ease((t - T_S - 2.6) / 0.8)
    if u3 > 0:
        poe(img, texto_img("com carinho, Erik e Jéssica", F_SERIF, 52, CREME, sombra=1.0), W / 2, 1110, alpha=u3)
        lg = logo(210)
        card = Image.new("RGBA", (lg.width + 50, lg.height + 36), (0, 0, 0, 0))
        ImageDraw.Draw(card).rounded_rectangle((0, 0, card.width - 1, card.height - 1), 22, fill=(255, 248, 235, 235))
        card.alpha_composite(lg, (25, 18))
        card.putalpha(card.split()[3].point(lambda v: int(v * u3)))
        img.alpha_composite(card, (W // 2 - card.width // 2, 1190))


def quadro(t):
    if t < T_A:
        i = t * VFPS
        img = Image.fromarray(sala_com_fotos(int(i), t)).convert("RGBA")
        u = ease((t - 1.2) / 0.8) * (1 - ease((t - T_A + 0.4) / 0.4))
        poe(img, texto_img("2026 foi cheio de jogo...", F_SERIF, 84, CREME, sombra=1.0, largura=900),
            W / 2, 820, alpha=u, dy=20 * (1 - u))
    elif t < T_M:
        u = ease((t - T_A) / D_Z)
        base = sala_com_fotos(Q_IN, t)
        z, M = zoom_em(base, quads()[Q_IN][MEIO], u)
        img = Image.fromarray(z).convert("RGBA")
        if u > 0.75:  # funde com a cena cheia
            f, _ = montagem(T_M)
            v = (u - 0.75) / 0.25
            img = Image.fromarray((np.asarray(img)[..., :3] * (1 - v) + f * v).astype(np.uint8)).convert("RGBA")
    elif t < T_O:
        f, _ = montagem(t)
        img = Image.fromarray(f).convert("RGBA")
        legenda(img, t)
    elif t < T_S:
        u = 1 - ease((t - T_O) / D_Z)
        base = sala_com_fotos(Q_IN, t)
        z, M = zoom_em(base, quads()[Q_IN][MEIO], u)
        img = Image.fromarray(z).convert("RGBA")
        if u > 0.75:
            f, _ = montagem(T_O - 1 / FPS)
            v = (u - 0.75) / 0.25
            img = Image.fromarray((np.asarray(img)[..., :3] * (1 - v) + f * v).astype(np.uint8)).convert("RGBA")
    else:
        i = Q_IN + (t - T_S) * VFPS
        if i < N_SALA:
            img = Image.fromarray(sala_tardia(int(i), t)).convert("RGBA")
        else:
            f = sala_tardia(N_SALA - 1, t)
            z = 1 + 0.02 * (t - T_FIM)
            M = np.float32([[z, 0, W / 2 * (1 - z)], [0, z, H / 2 * (1 - z)]])
            img = Image.fromarray(cv2.warpAffine(f, M, (W, H))).convert("RGBA")
            neve(img, t, 0.35)
        final(img, t)
    img.alpha_composite(vinheta())
    return img


def render_frame(n):
    return np.asarray(quadro(n / FPS).convert("RGB"))


def main():
    os.makedirs(OUT, exist_ok=True)
    cache_sala(); quads()
    for s, a in POLA:
        cache_clipe(s, a, 4.0)
    for s, a, _ in MONT:
        cache_clipe(s, a, DC + 0.4)
    if "--frame" in sys.argv:
        ts = [float(x) for x in sys.argv[sys.argv.index("--frame") + 1:]]
        ims = [Image.fromarray(render_frame(int(t * FPS))).resize((360, 640)) for t in ts]
        o = Image.new("RGB", (360 * min(6, len(ims)), 640 * ((len(ims) + 5) // 6)))
        for k, im in enumerate(ims):
            o.paste(im, (360 * (k % 6), 640 * (k // 6)))
        o.save(os.path.join(OUT, "frames.jpg"), quality=88)
        print("duração", round(DUR, 2), "T_A", round(T_A, 2), "T_M", round(T_M, 2), "T_O", round(T_O, 2), "T_S", round(T_S, 2))
        return
    from multiprocessing import Pool
    n = int(DUR * FPS)
    saida = os.path.join(OUT, "natal_sala_final.mp4")
    pr = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                           "-framerate", str(FPS), "-i", "-", "-f", "lavfi", "-i", "anullsrc=r=44100:cl=stereo",
                           "-c:v", "libx264", "-crf", "17", "-preset", "medium", "-tune", "film", "-pix_fmt", "yuv420p",
                           "-c:a", "aac", "-shortest", "-movflags", "+faststart", saida], stdin=subprocess.PIPE)
    with Pool(4) as pool:
        for fr in pool.imap(render_frame, range(n), chunksize=6):
            pr.stdin.write(fr.tobytes())
    pr.stdin.close(); pr.wait()
    print("ok", saida, round(DUR, 2))


if __name__ == "__main__":
    main()
