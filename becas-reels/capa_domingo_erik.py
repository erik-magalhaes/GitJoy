#!/usr/bin/env python3
"""Capa do Reels do Domingo de Jogos 13/12 gravado pelo Erik (`domingo_erik.py`, 7/dez).

1ª rodada (foto em tela cheia + título no pé) ele NÃO gostou. 2ª rodada: no estilo aprovado do Domingo (fundo vermelho
de Natal com flocos, guarda-chuvinhas e pisca-pisca), com o quadro em que ele entra SORRINDO com a pilha de jogos
(093359 a 113,25 s, recortado de y≥286: NUNCA mostrar o topo da estante):
  A = ele RECORTADO sorrindo com o Hitster (093224 a 35,35 s; rembg isnet-general-use; na pilha o Hitster ficava na
      borda do quadro e o recorte perdia a caixa e o braço);
  B = o quadro numa POLAROIDE pendurada num guarda-chuva (como a capa do carrossel "VAI TER MAIS UM!");
  C = só escrita, para ler na grade, com o quadro de vagas.

    /usr/bin/python3 capa_domingo_erik.py   # → out/capa_domingo_erik_{A,B,C}.png + out/capa_domingo_erik_opcoes.jpg
"""
import os
import subprocess

from PIL import Image, ImageDraw, ImageFilter

import domingo as D
import domingo_carrossel as DC
from tarde import E, W, H, MAR, PET, LAR, AMA, BR, ROSA

ROOT = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(ROOT, "out")
CAPA = os.path.join(ROOT, "assets", "capa")
TOPO = 286
VERDE = (24, 110, 66)
FOTO = os.path.join(CAPA, "erik_pilha.jpg")
RECORTE = os.path.join(CAPA, "erik_hitster_recorte.png")   # 093224 a 35,35 s, sorrindo com o Hitster


def foto():
    if not os.path.exists(FOTO):
        os.makedirs(CAPA, exist_ok=True)
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", "113.25", "-i",
                        os.path.join(ROOT, "brutos", "dez07", "093359.mp4"), "-frames:v", "1",
                        "-vf", f"crop=920:1636:80:{TOPO}", "-q:v", "2", FOTO], check=True)
    return Image.open(FOTO).convert("RGB")


def recorte():
    if not os.path.exists(RECORTE):
        from rembg import new_session, remove
        im = Image.open(os.path.join(CAPA, "erik_hitster.jpg"))
        remove(im, session=new_session("isnet-general-use")).save(RECORTE)
    im = Image.open(RECORTE).convert("RGBA")
    # mancha da estante colada no ombro esquerdo
    a = im.getchannel("A")
    ImageDraw.Draw(a).rectangle((0, 0, int(im.width * 0.28), int(im.height * 0.495)), fill=0)
    im.putalpha(a)
    return im


def contorno(im, r=9, cor=BR):
    """Borda branca de adesivo em volta do recorte."""
    a = im.getchannel("A").point(lambda v: 255 if v > 110 else 0)
    a = a.filter(ImageFilter.MaxFilter(2 * r + 1)).filter(ImageFilter.GaussianBlur(1.5))
    out = Image.new("RGBA", im.size, cor + (0,))
    out.putalpha(a)
    out.alpha_composite(im)
    return out


def titulo(img, y):
    E.cola(img, E.titulo("DOMINGO\nDE JOGOS", 150, AMA), W / 2, y, -2, 1, 1)
    E.cola(img, D.selo_fim_de_ano(44), W / 2, y - 205, -3, 1, 1)


def opc_a():
    img = DC.fundo_parado()
    titulo(img, 560)
    p = contorno(recorte())
    # o quadro termina no pé da tela (a borda reta fica escondida embaixo)
    k = 1320 / p.height
    p = p.resize((int(p.width * k), 1320), Image.LANCZOS)
    sh = Image.new("RGBA", p.size, (0, 0, 0, 0))
    sh.putalpha(p.getchannel("A").point(lambda v: int(v * 0.45)).filter(ImageFilter.GaussianBlur(14)))
    img.alpha_composite(sh, (int(W / 2 - p.width / 2) + 18, H - p.height + 14))
    img.alpha_composite(p, (int(W / 2 - p.width / 2), H - p.height))
    E.cola(img, E.pilula("13/12 · NO BECA’S CAFÉ", 48, PET, BR, fonte_titulo=True), W / 2, 830, 2, 1, 1)
    lg = E.logo(180)
    img.alpha_composite(lg, (24, 1700))
    return img.convert("RGB")


def opc_b():
    img = DC.fundo_parado(livres=(540,))
    pol = DC.polaroide(foto(), 560, 700, "vem jogar com a gente!", 0.4)
    DC.pendura(img, pol, 540, 110, ROSA, 3, 190)
    titulo(img, 1370)
    E.cola(img, E.pilula("13/12 · NO BECA’S CAFÉ", 48, PET, BR, fonte_titulo=True), W / 2, 1560, 2, 1, 1)
    return img.convert("RGB")


def opc_c():
    img = DC.fundo_parado()
    E.cola(img, E.titulo("BORA\nJOGAR NO\nDOMINGO?", 170, AMA), W / 2, 720, -2, 1, 1)
    E.cola(img, D.selo_fim_de_ano(48), W / 2, 1040, 2, 1, 1)
    E.cola(img, E.pilula("13/12 · NO BECA’S CAFÉ", 50, PET, BR, fonte_titulo=True), W / 2, 1140, -1, 1, 1)
    pn = D.painel(0, "SÓ 30 VAGAS!")
    E.cola(img, pn, W / 2, 1420, 0, min(1, 640 / pn.width), 1)
    return img.convert("RGB")


def main():
    os.makedirs(OUT, exist_ok=True)
    w, h = 340, 604
    ops = [("A", opc_a), ("B", opc_b), ("C", opc_c)]
    sh = Image.new("RGB", (len(ops) * (w + 10) + 10, h + 70), (240, 236, 228))
    d = ImageDraw.Draw(sh)
    for k, (n, f) in enumerate(ops):
        im = f()
        im.save(os.path.join(OUT, f"capa_domingo_erik_{n}.png"))
        x = 10 + k * (w + 10)
        d.text((x + w / 2, 35), f"OPÇÃO {n}", font=E.lilita(40), fill=MAR, anchor="mm")
        sh.paste(im.resize((w, h), Image.LANCZOS), (x, 60))
    sh.save(os.path.join(OUT, "capa_domingo_erik_opcoes.jpg"), quality=90)
    print("ok")


if __name__ == "__main__":
    main()


def opc_d():
    """3ª rodada: o take da A (sorrindo com o Hitster) com o FUNDO DE VERDADE (a estante de jogos, ele gostou),
    recortado de y≥286. Título numa linha no espaço acima da cabeça; data e lugar à esquerda, sobre a camiseta."""
    img = Image.open(os.path.join(CAPA, "erik_hitster.jpg")).convert("RGB").resize((W, H), Image.LANCZOS)
    img = img.convert("RGBA")
    deg = Image.new("L", (1, H), 0)
    for y in range(H):
        deg.putpixel((0, y), int(150 * max(0.0, 1 - abs(y - 360) / 260)))
    sombra = Image.new("RGBA", (W, H), (25, 12, 6, 255))
    sombra.putalpha(deg.resize((W, H)))
    img.alpha_composite(sombra)
    img.alpha_composite(D._luzes(0), (0, 0))
    lg = E.logo(170)
    img.alpha_composite(lg, (W - lg.width - 24, 130))
    E.cola(img, E.titulo("DOMINGO DE JOGOS", 112, AMA), W / 2, 420, -2, 1, 1)
    E.cola(img, D.selo_fim_de_ano(40), 330, 312, -3, 1, 1)
    E.cola(img, E.pilula("DOMINGO, 13/12", 46, AMA, MAR, fonte_titulo=True), 250, 1380, -3, 1, 1)
    E.cola(img, E.pilula("NO BECA’S CAFÉ", 46, PET, BR, fonte_titulo=True), 250, 1475, 2, 1, 1)
    return img.convert("RGB")
