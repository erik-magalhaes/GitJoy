"""Gatinho laranja 3D empurrando um vasinho (raymarching de SDF em numpy).

    python3 gato3d.py          # gera assets/gato3d/gato_NN.png (poses da patinha) e vaso.png + out/gato3d_teste.png
"""
import os
import numpy as np
from PIL import Image

AQUI = os.path.dirname(os.path.abspath(__file__))
DIR = os.path.join(AQUI, "assets", "gato3d")
POSES = 10


# ---------------------------------------------------------------- SDF
def elip(p, c, r):
    q = (p - c) / r
    k0 = np.linalg.norm(q, axis=-1)
    k1 = np.linalg.norm(q / r, axis=-1)
    return k0 * (k0 - 1) / (k1 + 1e-9)


def esfera(p, c, r):
    return np.linalg.norm(p - c, axis=-1) - r


def smin(a, b, k):
    h = np.clip(0.5 + 0.5 * (b - a) / k, 0, 1)
    return b * (1 - h) + a * h - k * h * (1 - h)


def cone_orelha(p, base, ponta, r):
    """Cone arredondado (capsula afinando) da base à ponta."""
    ba = ponta - base
    pa = p - base
    h = np.clip((pa @ ba) / (ba @ ba), 0, 1)
    return np.linalg.norm(pa - h[..., None] * ba, axis=-1) - r * (1 - h) - 0.02


A = lambda *v: np.array(v, dtype=float)


def gato(p, empurra):
    """empurra 0..1: a patinha da frente estica."""
    corpo = elip(p, A(0, 0.62, 0), A(0.74, 0.36, 0.34))
    cabeca = elip(p, A(0.74, 1.02, 0.1), A(0.38, 0.34, 0.36))
    d = smin(corpo, cabeca, 0.18)
    for z in (-0.05, 0.3):
        d = smin(d, cone_orelha(p, A(0.64 + z * 0.35, 1.24, z), A(0.66 + z * 0.35, 1.52, z + 0.02), 0.13), 0.03)
    bochecha = elip(p, A(0.92, 0.93, 0.26), A(0.18, 0.13, 0.16))
    d = smin(d, bochecha, 0.08)
    # pernas
    for x, z in ((-0.48, -0.18), (-0.48, 0.2), (0.4, -0.18)):
        d = smin(d, elip(p, A(x, 0.26, z), A(0.1, 0.3, 0.1)), 0.05)
    # pata da frente: estica pra frente e pra cima ao empurrar
    ombro = A(0.45, 0.5, 0.2)
    pe = A(0.45 + 0.45 * empurra, 0.05 + 0.3 * empurra, 0.22)
    d = smin(d, cone_orelha(p, ombro, pe, 0.1) + 0.0, 0.05)
    d = smin(d, elip(p, pe, A(0.11, 0.08, 0.1)), 0.03)
    # rabo: curva saindo de trás e subindo
    for k in range(9):
        u = k / 8
        c = A(-0.7 - 0.25 * np.sin(u * 2.4), 0.62 + 0.75 * u, -0.1 + 0.1 * u)
        d = smin(d, esfera(p, c, 0.08 - 0.02 * u), 0.06)
    return d


def cor_gato(p, n):
    base = np.array([243, 140, 45], float) / 255
    escuro = np.array([196, 92, 22], float) / 255
    claro = np.array([255, 236, 206], float) / 255
    listra = (np.sin(p[..., 0] * 13 + p[..., 1] * 3) > 0.55) & (p[..., 1] > 0.5)
    c = np.where(listra[..., None], escuro, base)
    barriga = (p[..., 1] < 0.13) | (elip(p, A(0.5, 0.62, 0.22), A(0.2, 0.2, 0.14)) < 0.02) | ((p[..., 1] < 0.36) & (np.abs(p[..., 0]) < 0.45))
    focinho = elip(p, A(1.0, 0.9, 0.28), A(0.16, 0.11, 0.18)) < 0.02
    c = np.where((barriga | focinho)[..., None], claro, c)
    olho = np.zeros(p.shape[:-1], bool)
    for x, z in ((0.84, 0.40), (1.02, 0.27)):
        olho |= esfera(p, A(x, 1.08, z), 0.06) < 0.03
    c = np.where(olho[..., None], np.array([30, 20, 18]) / 255, c)
    nariz = esfera(p, A(1.07, 0.97, 0.34), 0.04) < 0.025
    c = np.where(nariz[..., None], np.array([240, 120, 140]) / 255, c)
    return c, olho


def vaso(p):
    q = p.copy()
    r = np.sqrt(q[..., 0] ** 2 + q[..., 2] ** 2)
    y = q[..., 1]
    raio = 0.30 + 0.07 * (y / 0.7) + 0.05 * np.sin(np.clip(y, 0, 0.7) * 4.4)
    corpo = np.maximum(r - raio, np.maximum(-y, y - 0.7)) * 0.8
    borda = np.sqrt((r - 0.40) ** 2 + (y - 0.7) ** 2) - 0.07
    d = np.minimum(corpo, borda)
    terra = np.maximum(r - 0.36, np.abs(y - 0.66) - 0.03)
    d = np.minimum(d, terra)
    folhas = 1e9
    for ang, alt in ((0.0, 0.9), (2.1, 0.75), (4.2, 0.8), (1.0, 0.6), (3.2, 0.65)):
        dirx, dirz = np.cos(ang), np.sin(ang)
        c = A(0.18 * dirx, 0.7 + alt * 0.5, 0.18 * dirz)
        folhas = np.minimum(folhas, elip(p, c, A(0.13 + 0.1 * abs(dirx), 0.32, 0.13 + 0.1 * abs(dirz))))
    return np.minimum(d, folhas)


def cor_vaso(p, n):
    r = np.sqrt(p[..., 0] ** 2 + p[..., 2] ** 2)
    y = p[..., 1]
    terracota = np.array([214, 104, 66], float) / 255
    faixa = np.array([250, 226, 196], float) / 255
    verde = np.array([84, 170, 80], float) / 255
    c = np.where(((y > 0.28) & (y < 0.36))[..., None], faixa, terracota)
    c = np.where((y > 0.78)[..., None], verde, c)
    c = np.where(((y > 0.6) & (y < 0.7) & (r < 0.36))[..., None], np.array([90, 60, 40]) / 255, c)
    return c, np.zeros(p.shape[:-1], bool)


# ---------------------------------------------------------------- render
def render(sdf, cor, w, h, centro, escala, ss=2):
    W, H = w * ss, h * ss
    yaw, pitch = np.radians(-28), np.radians(-14)
    fw = np.array([np.sin(yaw) * np.cos(pitch), np.sin(pitch), -np.cos(yaw) * np.cos(pitch)])
    rt = np.cross(fw, [0, 1, 0]); rt /= np.linalg.norm(rt)
    up = np.cross(rt, fw)
    xs = (np.arange(W) - W / 2 + 0.5) / (W / 2) * escala * (W / H)
    ys = -(np.arange(H) - H / 2 + 0.5) / (H / 2) * escala
    X, Y = np.meshgrid(xs, ys)
    o = (np.array(centro) - fw * 6 + X[..., None] * rt + Y[..., None] * up).reshape(-1, 3)
    t = np.full(len(o), 4.0)
    hit = np.zeros(len(o), bool)
    ativo = np.arange(len(o))
    for _ in range(90):
        if not len(ativo):
            break
        p = o[ativo] + t[ativo, None] * fw
        d = sdf(p)
        bat = d < 2e-3
        hit[ativo[bat]] = True
        t[ativo] += np.where(bat, 0, d * 0.95)
        ativo = ativo[(~bat) & (t[ativo] < 9)]
    o, t, hit = o.reshape(H, W, 3), t.reshape(H, W), hit.reshape(H, W)
    p = (o + t[..., None] * fw)[hit]
    e = 1e-3
    n = np.stack([sdf(p + A(e, 0, 0)) - sdf(p - A(e, 0, 0)),
                  sdf(p + A(0, e, 0)) - sdf(p - A(0, e, 0)),
                  sdf(p + A(0, 0, e)) - sdf(p - A(0, 0, e))], -1)
    n /= np.linalg.norm(n, axis=-1, keepdims=True) + 1e-9
    luz = np.array([-0.5, 0.8, 0.6]); luz /= np.linalg.norm(luz)
    dif = n @ luz
    c, _ = cor(p, n)
    # tons chapados (desenho): luz, meio-tom, sombra
    tom = np.where(dif > 0.45, 1.0, np.where(dif > 0.0, 0.82, 0.64))
    sh = c * tom[..., None]
    img = np.zeros((H, W, 3)); img[hit] = sh
    N = np.zeros((H, W, 3)); N[hit] = n
    D = np.where(hit, t, 20.0)
    sombra = np.zeros((H, W), bool); sombra[hit] = dif <= 0.0
    # hachura de lápis na sombra (riscos diagonais com tremidinho)
    yy, xx = np.mgrid[0:H, 0:W]
    onda = np.sin((xx + yy) * (2 * np.pi / (9 * ss)) + np.sin(yy / (23.0 * ss)) * 1.5)
    risco = sombra & (onda > 0.72)
    img[risco] *= 0.78
    # contorno: borda da silhueta + quebras de profundidade/normal (traço marrom)
    def dif_viz(a):
        g = np.zeros(a.shape[:2])
        for dy, dx in ((1, 0), (0, 1), (1, 1), (1, -1)):
            b = np.roll(np.roll(a, dy, 0), dx, 1)
            g = np.maximum(g, np.abs(a - b).reshape(H, W, -1).max(-1))
        return g
    borda_n = dif_viz(N) > 0.55
    borda_d = dif_viz(D[..., None]) > 0.08
    traco = (borda_n | borda_d)
    from scipy.ndimage import binary_dilation
    traco = binary_dilation(traco, iterations=ss + 1)
    sil = binary_dilation(hit, iterations=ss * 2) & ~binary_dilation(~hit, iterations=0) if False else None
    alfa = binary_dilation(hit, iterations=ss * 2)
    traco |= alfa & ~hit
    img[traco] = np.array([63, 36, 18]) / 255
    rgba = np.dstack([np.clip(img, 0, 1) * 255, alfa * 255]).astype(np.uint8)
    im = Image.fromarray(rgba, "RGBA").resize((w, h), Image.LANCZOS)
    a = np.array(im)
    bb = np.argwhere(a[..., 3] > 8)
    (y0, x0), (y1, x1) = bb.min(0), bb.max(0)
    return im.crop((x0, y0, x1 + 1, y1 + 1))


def gera():
    os.makedirs(DIR, exist_ok=True)
    for k in range(POSES):
        e = 0.5 - 0.5 * np.cos(2 * np.pi * k / POSES)
        render(lambda p: gato(p, e), cor_gato, 340, 300, (0.2, 0.8, 0.05), 1.25).save(os.path.join(DIR, f"gato_{k:02d}.png"))
    render(vaso, cor_vaso, 200, 300, (0, 0.85, 0), 0.95).save(os.path.join(DIR, "vaso.png"))


if __name__ == "__main__":
    gera()
    bg = Image.new("RGBA", (900, 420), (150, 160, 170, 255))
    for i, k in enumerate((0, 5)):
        g = Image.open(os.path.join(DIR, f"gato_{k:02d}.png"))
        bg.alpha_composite(g, (20 + i * 430, 400 - g.height))
    v = Image.open(os.path.join(DIR, "vaso.png"))
    bg.alpha_composite(v, (330, 400 - v.height))
    os.makedirs(os.path.join(AQUI, "out"), exist_ok=True)
    bg.save(os.path.join(AQUI, "out", "gato3d_teste.png"))
