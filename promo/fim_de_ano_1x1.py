"""Carrossel da promoção de fim de ano em 1080x1080 (mesmas telas do fim_de_ano.py, reposicionadas)."""
import os

from PIL import Image

import fim_de_ano as F
from fim_de_ano import E, centro, pilha, topo, fundo, monte, MONTE, DOURADO, INDICA, CREME, VERDE, VERMELHO, NOITE
from PIL import ImageDraw

S = 1080
OUT = os.path.join(F.OUT, "quadrado")
BR = (255, 255, 255)


def esc(im, f):
    return im.resize((int(im.width * f), int(im.height * f)), Image.LANCZOS)


def capa():
    img = fundo(S, S, 5)
    topo(img)
    y = pilha(img, 150, [(E.titulo("ALUGA NO NATAL,", 84, BR), 0),
                         (E.titulo("DEVOLVE NO ANO NOVO!", 84, DOURADO, larg_max=1000), -18),
                         (esc(F.riscado(54), 0.85), 8)])
    monte(img, [(MONTE[:4], 175), (MONTE[4:8], 180)], y + 22, 2)
    centro(img, E.pilula("+ 12 INDICAÇÕES PRA CEIA E PRO RÉVEILLON", 30, BR), 922)
    centro(img, E.titulo("SÓ ATÉ QUARTA, 23/12!", 58, DOURADO), 1010)
    sl = F.selo(160, ("SÓ", "3 DIAS!"))
    img.alpha_composite(sl.rotate(-8, expand=True, resample=Image.BICUBIC), (img.width - sl.width - 6, 360))
    return img


def antes():
    img = fundo(S, S, 9)
    topo(img)
    pilha(img, 150, [(E.titulo("QUANTO ANTES VOCÊ ALUGAR,", 70, BR, larg_max=1000), 0),
                     (E.titulo("MAIS DIAS DE JOGO!", 90, DOURADO, larg_max=1000), -14),
                     (esc(F.dias3(-1), 0.8), 28),
                     (E.titulo("todo mundo devolve só em 2 de janeiro!", 46, BR, larg_max=980), 34),
                     (E.texto("Vale para o aluguel na opção de 7 dias,\nfeito até quarta, 23/12.", 34,
                              BR, 700, larg_max=900), 16)])
    monte(img, [([MONTE[6], MONTE[7], MONTE[9], MONTE[11]], 150)], 880, 0, semente=8, brilho=False)
    return img


def como():
    img = fundo(S, S, 8)
    topo(img)
    centro(img, E.titulo("COMO FUNCIONA?", 88, BR), 225)
    passos = [("1", "ESCOLHA OS JOGOS", "no site, pelo link na bio"),
              ("2", "ALUGUE NA OPÇÃO DE 7 DIAS", "só até quarta, 23 de dezembro"),
              ("3", "JOGUE NO NATAL E NO RÉVEILLON", "retire em Mauá ou receba em casa"),
              ("4", "DEVOLVA SÓ EM 2 DE JANEIRO", "os dias a mais são presente nosso!")]
    y = 315
    for k, (n, t, s) in enumerate(passos):
        b = E.bloco(900, 150, CREME if k < 3 else DOURADO, raio=30)
        d = ImageDraw.Draw(b)
        d.ellipse((22, 22, 128, 128), fill=(VERDE, VERMELHO, NOITE, E.PETROLEO)[k], outline=E.MARROM, width=6)
        d.text((75, 77), n, font=E.lilita(66), fill=BR, anchor="mm")
        d.text((158, 58), t, font=E.lilita(42 if len(t) < 26 else 37), fill=E.MARROM, anchor="lm")
        d.text((158, 108), s, font=E.fig(32, 700), fill=E.MARROM, anchor="lm")
        b = b.rotate((1.2, -1.0, 0.8, -1.2)[k], expand=True, resample=Image.BICUBIC)
        centro(img, b, y + 75)
        y += 178
    return img


def indica(n):
    l1, l2, jogos = INDICA[n]
    img = fundo(S, S, 40 + n)
    topo(img)
    y = pilha(img, 150, [(E.pilula("INDICAÇÃO DA SUA VEZ", 28, BR), 0),
                         (E.titulo(l1, 54, BR), 8),
                         (E.titulo(l2, 62, DOURADO, larg_max=1000), -12)])
    y += 14
    for k, (nome, ficha, frase, path) in enumerate(jogos):
        c = esc(F.cartao_jogo(nome, ficha, frase, path, k), 0.75)
        img.alpha_composite(c, ((S - c.width) // 2, int(y)))
        y += c.height + 2
    return img


def final():
    img = fundo(S, S, 12)
    topo(img)
    y = pilha(img, 165, [(E.titulo("ESCOLHEU O SEU?", 84, BR), 0),
                         (E.titulo("CORRE QUE É SÓ ATÉ QUARTA, 23/12!", 54, DOURADO, larg_max=1000), 12)])
    monte(img, [(MONTE[:6], 160), (MONTE[6:], 160)], y + 26, 0, semente=9)
    centro(img, E.pilula("ALUGUE NA OPÇÃO DE 7 DIAS E DEVOLVA SÓ EM 2/01", 28, BR), 790)
    centro(img, E.pilula("RETIRE EM MAUÁ OU RECEBA EM CASA", 32, BR), 870)
    centro(img, E.pilula("LINK NA BIO · @SUAVEZ_BG", 36, DOURADO), 960)
    return img


def main():
    os.makedirs(OUT, exist_ok=True)
    telas = [capa(), antes(), como()] + [indica(n) for n in range(4)] + [final()]
    sh = Image.new("RGB", (4 * 410 + 10, 2 * 410 + 10), (240, 236, 228))
    for k, t in enumerate(telas, 1):
        t.convert("RGB").save(os.path.join(OUT, f"{k:02d}.png"))
        sh.paste(t.convert("RGB").resize((400, 400)), (10 + ((k - 1) % 4) * 410, 10 + ((k - 1) // 4) * 410))
    sh.save(os.path.join(OUT, "conferencia.jpg"), quality=88)
    print("ok", OUT)


if __name__ == "__main__":
    main()
