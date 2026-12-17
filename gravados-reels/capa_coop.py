#!/usr/bin/env python3
"""Capa do Reels "5 jogos cooperativos pro Natal" (17/dez): quadro do vídeo dele de touca apontando pra câmera
(tirado de `coop_natal.quadros()` → assets/capa/coop_<t>.jpg), título amarelo "5 JOGOS / COOPERATIVOS / PRO NATAL"
sobre a camiseta preta, as 5 caixas do vídeo numa fileira e o logo no canto. Tudo dentro de y 285–1635 (grade do perfil).

    /usr/bin/python3 capa_coop.py            # opções lado a lado → out/capa_coop_opcoes.jpg
    /usr/bin/python3 capa_coop.py 1.00       # só a escolhida → out/capa_coop.png
"""
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(ROOT), "assinatura-reels"))
import estilo as E  # noqa: E402

W, H = 1080, 1920
OUT = os.path.join(ROOT, "out")
CAPA = os.path.join(ROOT, "assets", "capa")
OPCOES = ["1.00", "1.50", "0.75"]
REPO = os.path.dirname(ROOT)
ACERVO = os.path.join(REPO, "hobby-reels", "assets", "acervo")
CAIXAS = [os.path.join(ACERVO, "unlock_timeless_adventures.png"),
          os.path.join(ACERVO, "micromacro_crime_city_full_house.png"),
          os.path.join(ACERVO, "take_time.png"),
          os.path.join(ACERVO, "blablabel.png"),
          os.path.join(ROOT, "assets", "sky", "sky_team.png")]


def caixa(p, h):
    im = Image.open(p).convert("RGBA")
    bb = im.getchannel("A").getbbox()
    im = im.crop(bb)
    return im.resize((round(im.width * h / im.height), h), Image.LANCZOS)


def fileira(larg_max, h):
    cx = [caixa(p, h) for p in CAIXAS]
    gap = 14
    tot = sum(c.width for c in cx) + gap * (len(cx) - 1)
    if tot > larg_max:
        return fileira(larg_max, int(h * larg_max / tot))
    lay = Image.new("RGBA", (tot + 40, h + 50), (0, 0, 0, 0))
    x = 20
    for k, c in enumerate(cx):
        r = c.rotate((-4, 3, -2, 4, -3)[k], expand=True, resample=Image.BICUBIC)
        sh = Image.new("RGBA", r.size, (0, 0, 0, 0))
        sh.putalpha(r.getchannel("A").point(lambda a: a * 0.55))
        sh = Image.merge("RGBA", (*Image.new("RGB", r.size, (20, 10, 5)).split(), sh.getchannel("A")))
        lay.alpha_composite(sh.filter(ImageFilter.GaussianBlur(8)), (x + 6, 22))
        lay.alpha_composite(r, (x, 12))
        x += c.width + gap
    return lay


def capa(q):
    img = Image.open(os.path.join(CAPA, f"coop_{q}.jpg")).convert("RGB").resize((W, H), Image.LANCZOS).convert("RGBA")
    # degradê escuro embaixo para o título e as caixas
    a = np.clip((np.arange(H) - 950) / 450, 0, 1) * 215
    g = Image.fromarray(np.repeat(a[:, None], W, 1).astype(np.uint8))
    img.alpha_composite(Image.merge("RGBA", (*Image.new("RGB", (W, H), (25, 12, 6)).split(), g)))
    sel = E.titulo("5 JOGOS", 118, (255, 199, 31))
    img.alpha_composite(sel, ((W - sel.width) // 2, 1035))
    t = E.titulo("COOPERATIVOS", 112, (250, 250, 250))
    img.alpha_composite(t, ((W - t.width) // 2, 1150))
    p = E.titulo("PRO NATAL", 118, (255, 199, 31))
    img.alpha_composite(p, ((W - p.width) // 2, 1262))
    f = fileira(W - 80, 215)
    img.alpha_composite(f, ((W - f.width) // 2, 1395))
    lg = E.logo(210)
    img.alpha_composite(lg, (W - lg.width - 34, 300))
    return img.convert("RGB")


def main():
    os.makedirs(OUT, exist_ok=True)
    if len(sys.argv) > 1:
        capa(sys.argv[1]).save(os.path.join(OUT, "capa_coop.png"))
        print("ok")
        return
    w, h = 360, 640
    sh = Image.new("RGB", (len(OPCOES) * (w + 10) + 10, h + 70), (240, 236, 228))
    d = ImageDraw.Draw(sh)
    for k, q in enumerate(OPCOES):
        im = capa(q)
        im.save(os.path.join(OUT, f"capa_coop_{k + 1}.png"))
        x = 10 + k * (w + 10)
        d.text((x + w / 2, 35), f"OPÇÃO {k + 1}", font=E.lilita(40), fill=(63, 36, 18), anchor="mm")
        sh.paste(im.resize((w, h), Image.LANCZOS), (x, 60))
    sh.save(os.path.join(OUT, "capa_coop_opcoes.jpg"), quality=90)
    print("ok")


if __name__ == "__main__":
    main()
