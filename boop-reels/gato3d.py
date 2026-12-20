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


def caixa(p, c, b, r):
    q = np.abs(p - c) - (b - r)
    return np.linalg.norm(np.maximum(q, 0), axis=-1) + np.minimum(q.max(-1), 0) - r


def capsula(p, a, b, r):
    ba, pa = b - a, p - a
    h = np.clip((pa @ ba) / (ba @ ba), 0, 1)
    return np.linalg.norm(pa - h[..., None] * ba, axis=-1) - r


def rabo_pts():
    pts = []
    for k in range(14):
        th = np.pi + 0.78 * np.pi * k / 13
        pts.append(A(-0.32 + 0.52 * np.cos(th), 0.075, -0.52 * np.sin(th)))
    return pts


def gato(p, empurra):
    """Gato sentado de frente pra +x; empurra 0..1 estica a pata da frente (lado da câmera)."""
    cab = caixa(p, A(0.26, 1.58, 0), A(0.25, 0.3, 0.27), 0.13)
    d = cab
    for z in (-1, 1):
        d = smin(d, cone_orelha(p, A(0.26, 1.78, 0.17 * z), A(0.27, 2.02, 0.21 * z), 0.11), 0.03)
    peito = caixa(p, A(0.2, 1.02, 0), A(0.23, 0.5, 0.24), 0.17)
    d = smin(d, peito, 0.12)
    costas = elip(p, A(-0.15, 0.78, 0), A(0.48, 0.42, 0.3))
    anca = elip(p, A(-0.38, 0.42, 0), A(0.42, 0.42, 0.34))
    d = smin(d, smin(costas, anca, 0.15), 0.15)
    d = smin(d, capsula(p, A(0.24, 0.7, -0.12), A(0.27, 0.04, -0.12), 0.065), 0.04)
    pe = A(0.27 + 0.62 * empurra, 0.04 + 0.5 * empurra, 0.12)
    d = smin(d, capsula(p, A(0.24, 0.7, 0.12), pe, 0.065), 0.04)
    pts = rabo_pts()
    for a, b in zip(pts[:-1], pts[1:]):
        d = smin(d, capsula(p, a, b, 0.075), 0.02)
    return d


def cor_gato(p, n):
    base = np.array([232, 138, 52], float) / 255
    listra = np.array([196, 104, 40], float) / 255
    branco = np.array([248, 246, 240], float) / 255
    x, y, z = p[..., 0], p[..., 1], p[..., 2]
    c = np.broadcast_to(base, p.shape).copy()
    costas = (y > 0.55) & (x < 0.05) & (np.sin(x * 11 - 0.6) > 0.55)
    c[costas] = listra
    testa = (y > 1.74) & (np.abs(z) < 0.12) & (x > 0.2)
    c[testa] = listra
    peito = (((y - 1.08) / 0.34) ** 2 + (z / 0.17) ** 2 < 1) & (x > 0.3)
    c[peito] = branco
    patas = (y < 0.07) & (x > 0.15)
    c[patas] = branco
    pts = rabo_pts()
    ponta = np.linalg.norm(p - pts[-1], axis=-1) < 0.28
    c[ponta & (y < 0.2)] = branco
    return c, np.zeros(p.shape[:-1], bool)


ROSTO = dict(olhos=[A(0.52, 1.63, -0.11), A(0.52, 1.63, 0.11)], boca=A(0.53, 1.5, 0.0))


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
def render(sdf, cor, w, h, centro, escala, ss=2, yaw_g=-28, rosto=None):
    W, H = w * ss, h * ss
    yaw, pitch = np.radians(yaw_g), np.radians(-10)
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
    luz = np.array([-0.45, 0.85, 0.55]); luz /= np.linalg.norm(luz)
    dif = np.clip(0.5 + 0.5 * (n @ luz), 0, 1) ** 1.6
    ao = np.ones(len(p))
    for k in range(1, 6):
        hk = 0.04 * k
        ao -= (hk - sdf(p + n * hk)) * (1.0 / k)
    ao = np.clip(ao, 0.45, 1)
    meia = luz - fw; meia /= np.linalg.norm(meia)
    spec = np.clip(n @ meia, 0, 1) ** 18 * 0.08
    c, _ = cor(p, n)
    br = (c.min(-1) > 0.9)[..., None]
    fator = (0.55 + 0.55 * dif[..., None]) * ao[..., None]
    fator = np.where(br, 0.82 + 0.2 * fator, fator)
    sh = c * fator + spec[..., None]
    img = np.zeros((H, W, 3)); img[hit] = np.clip(sh, 0, 1)
    rgba = np.dstack([img * 255, hit * 255]).astype(np.uint8)
    im = Image.fromarray(rgba, "RGBA").resize((w, h), Image.LANCZOS)
    cam = (np.array(centro), rt, up, w / (2 * escala * (W / H)), h / (2 * escala))
    a = np.array(im)
    bb = np.argwhere(a[..., 3] > 8)
    (y0, x0), (y1, x1) = bb.min(0), bb.max(0)
    if rosto:
        c0, rt_, up_, sx, sy = cam
        pr = lambda q: (w / 2 + (q - c0) @ rt_ * sx, h / 2 - (q - c0) @ up_ * sy)
        rosto(im, pr)
    return im.crop((x0, y0, x1 + 1, y1 + 1))


def desenha_rosto(im, pr):
    from PIL import ImageDraw
    d = ImageDraw.Draw(im)
    tinta = (40, 26, 20, 255)
    for o in ROSTO["olhos"]:
        x, y = pr(o)
        d.ellipse((x - 4.5, y - 5.5, x + 4.5, y + 5.5), fill=tinta)
    bx, by = pr(ROSTO["boca"])
    d.arc((bx - 12, by - 7, bx + 1, by + 5), 15, 165, fill=tinta, width=3)
    d.arc((bx - 1, by - 7, bx + 12, by + 5), 15, 165, fill=tinta, width=3)
    (ex0, ey0), (ex1, ey1) = sorted(pr(o) for o in ROSTO["olhos"])
    for x0, sx in ((ex0 - 8, -1), (ex1 + 8, 1)):
        for dy in (-3, 4):
            d.line((x0, by - 1 + dy * 0.3, x0 + 20 * sx, by - 1 + dy), fill=tinta, width=2)


def gera():
    os.makedirs(DIR, exist_ok=True)
    for k in range(POSES):
        e = 0.5 - 0.5 * np.cos(2 * np.pi * k / POSES)
        render(lambda p: gato(p, e), cor_gato, 320, 340, (-0.05, 1.05, 0.0), 1.2, yaw_g=-62,
               rosto=desenha_rosto).save(os.path.join(DIR, f"gato_{k:02d}.png"))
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
