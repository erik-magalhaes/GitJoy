"""Carrossel "SUA CEIA TEM QUANTAS PESSOAS?" (dez/2026, quarta-feira).

Ideia: não é falta de jogo, é jogo errado pro tamanho da turma. Conceito BOLAS DE NATAL: em cada tela uma bola
pendurada com o número de pessoas (a bola cresce com a turma), fundo verde-pinheiro com flocos, cartão branco com a
caixa OFICIAL, ficha e uma frase. Identidade da Jéssica (Lilita/Figtree, contorno e sombra marrom).

    python3 ceia_pessoas.py          # out/ceia_pessoas/01..06.png + stories/ + story_enquete.png + story_caixinha.png
"""
import math
import os
import random
import sys

from PIL import Image, ImageDraw, ImageFilter

ROOT = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(ROOT)
sys.path.insert(0, os.path.join(REPO, "assinatura-reels"))
import estilo as E  # noqa: E402

OUT = os.path.join(ROOT, "out", "ceia_pessoas")
W, H = 1080, 1350
VERDE = (22, 84, 56)
VERDE2 = (14, 62, 41)
OURO = (238, 184, 64)
VERM = (205, 45, 45)
MARROM, BRANCO, AMARELO, PETROLEO, LARANJA = E.MARROM, E.BRANCO, E.AMARELO, E.PETROLEO, E.LARANJA
_R = lambda *p: os.path.join(REPO, *p)  # noqa: E731

# tela, bola (texto, raio, cor), rótulo, jogo (caixa, nome, fichas) ou None = [JOGO], frase
TELAS = [
    dict(bola=("2 A 3", 95, PETROLEO), rotulo="CEIA PEQUENA", sub="2 a 3 pessoas", jogo=(
        _R("hobby-reels/assets/caixas/santorini.png"), "SANTORINI", ["2 a 4 pessoas", "20 min"]),
         frase="Constrói, sobe e chega primeiro no topo: rápido de aprender, difícil de largar."),
    dict(bola=("4 A 6", 112, LARANJA), rotulo="CEIA MÉDIA", sub="4 a 6 pessoas", jogo=(
        _R("hobby-reels/assets/caixas/c_digo_secreto_imagens.png"), "CÓDIGO SECRETO: IMAGENS",
        ["2 a 8 pessoas", "15 min"]),
         frase="Dois times, uma dica só: perfeito pra família dividir a mesa em times."),
    dict(bola=("7 A 10", 130, VERM), rotulo="CEIA GRANDE", sub="7 a 10 pessoas", jogo=(
        _R("hobby-reels/assets/acervo/mascarade_second_edition.png"), "MASCARADE", ["4 a 12 pessoas", "30 min"]),
         frase="Quanto mais gente, mais blefe: ninguém sabe direito quem é quem."),
    dict(bola=("VÓ\n& VÔ", 112, OURO), rotulo="CEIA COM VÓ E VÔ", sub="idades misturadas", jogo=(
        _R("hobby-reels/assets/caixas/dixit.png"), "DIXIT", ["3 a 6 pessoas", "30 min"]),
         frase="Sem precisar ler manual: é só olhar a carta e contar uma história."),
]


# ------------------------------------------------------------------ fundo
def floco(d, x, y, r, cor, w=3):
    for k in range(6):
        a = math.pi / 3 * k
        x2, y2 = x + r * math.cos(a), y + r * math.sin(a)
        d.line((x, y, x2, y2), fill=cor, width=w)
        for f in (0.55,):
            bx, by = x + r * f * math.cos(a), y + r * f * math.sin(a)
            for s in (-1, 1):
                b = a + s * math.pi / 4
                d.line((bx, by, bx + r * 0.3 * math.cos(b), by + r * 0.3 * math.sin(b)), fill=cor, width=w)


def fundo(w=W, h=H, semente=4):
    rnd = random.Random(semente)
    y = Image.linear_gradient("L").resize((w, h))
    im = Image.composite(Image.new("RGB", (w, h), VERDE2), Image.new("RGB", (w, h), VERDE), y).convert("RGBA")
    camada = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(camada)
    for _ in range(int(140 * h / H)):          # neve miúda
        x, yy, r = rnd.uniform(0, w), rnd.uniform(0, h), rnd.uniform(2, 5)
        d.ellipse((x - r, yy - r, x + r, yy + r), fill=(255, 255, 255, rnd.randint(40, 110)))
    for _ in range(int(16 * h / H)):           # flocos
        floco(d, rnd.uniform(0, w), rnd.uniform(0, h), rnd.uniform(14, 34), (255, 255, 255, rnd.randint(35, 70)))
    im.alpha_composite(camada)
    return im


# ------------------------------------------------------------------ bola de Natal
def bola(txt, r, cor, fio=180):
    """Bola pendurada por um fio a partir do topo (pivô = topo do fio)."""
    w, h = 2 * r + 40, fio + 2 * r + 60
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    cx = w / 2
    d.line((cx, 0, cx, fio), fill=OURO, width=5)
    # tampinha
    d.rounded_rectangle((cx - r * 0.28, fio - 4, cx + r * 0.28, fio + r * 0.26), radius=8, fill=OURO, outline=MARROM,
                        width=5)
    d.ellipse((cx - 14, fio - 24, cx + 14, fio + 4), outline=OURO, width=5)
    cy = fio + r * 0.22 + r
    sh = 10
    d.ellipse((cx - r + sh, cy - r + sh, cx + r + sh, cy + r + sh), fill=MARROM)
    d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=cor, outline=MARROM, width=7)
    # faixas douradas e brilho
    d.arc((cx - r * 0.98, cy - r * 0.55, cx + r * 0.98, cy + r * 0.25), 15, 165, fill=OURO + (200,), width=5)
    d.arc((cx - r * 0.98, cy - r * 0.15, cx + r * 0.98, cy + r * 0.65), 15, 165, fill=OURO + (200,), width=5)
    d.ellipse((cx - r * 0.62, cy - r * 0.7, cx - r * 0.3, cy - r * 0.42), fill=(255, 255, 255, 150))
    t = E.titulo(txt, int(r * (0.52 if "\n" not in txt else 0.4)), BRANCO, MARROM, larg_max=int(1.6 * r))
    im.alpha_composite(t, (int(cx - t.width / 2), int(cy - t.height / 2)))
    return im


def pendura(img, b, x, rot=0):
    """Cola a bola com o topo do fio na borda de cima (gira em volta do topo)."""
    big = Image.new("RGBA", (b.width, b.height * 2), (0, 0, 0, 0))
    big.alpha_composite(b, (0, b.height))
    big = big.rotate(rot, resample=Image.BICUBIC, center=(b.width / 2, b.height))
    img.alpha_composite(big, (int(x - b.width / 2), -b.height))


# ------------------------------------------------------------------ telas
def cartao_jogo(t, ch):
    cw = 900
    c = E.bloco(cw, ch, BRANCO, raio=40, ow=7, sombra=14)
    hcx = ch - 410                                   # altura da caixa: o que sobra depois do texto
    if t["jogo"] is None:            # espaço pra ele preencher
        d = ImageDraw.Draw(c)
        x0, y0, x1, y1 = 60, 40, cw - 60, 40 + hcx
        for x in range(x0, x1, 36):
            d.line((x, y0, min(x + 20, x1), y0), fill=PETROLEO, width=6)
            d.line((x, y1, min(x + 20, x1), y1), fill=PETROLEO, width=6)
        for y in range(y0, y1, 36):
            d.line((x0, y, x0, min(y + 20, y1)), fill=PETROLEO, width=6)
            d.line((x1, y, x1, min(y + 20, y1)), fill=PETROLEO, width=6)
        tt = E.titulo("[JOGO]", 110, AMARELO, MARROM)
        c.alpha_composite(tt, (int(cw / 2 - tt.width / 2), int((y0 + y1) / 2 - tt.height / 2)))
        nome = None
        fichas = ["2 a 3 pessoas"]
    else:
        caixa, nome, fichas = t["jogo"]
        j = E.jogo(caixa, hcx, larg=700)
        c.alpha_composite(j, (int(cw / 2 - j.width / 2), int(36 + max(0, hcx - j.height) / 2)))
    y = 40 + hcx + 10
    if nome:
        nt = E.titulo(nome, 74, AMARELO, MARROM, larg_max=cw - 80)
        c.alpha_composite(nt, (int(cw / 2 - nt.width / 2), y - 10))
        y += nt.height - 6
    else:
        y += 20
    ps = [E.pilula(f, 32, (PETROLEO, LARANJA)[k % 2], BRANCO) for k, f in enumerate(fichas)]
    tw = sum(p.width for p in ps) + 20 * (len(ps) - 1)
    x = cw / 2 - tw / 2
    for p in ps:
        c.alpha_composite(p, (int(x), int(y)))
        x += p.width + 20
    y += ps[0].height + 14
    fr = E.texto(t["frase"], 42, MARROM, 700, larg_max=cw - 110)
    c.alpha_composite(fr, (int(cw / 2 - fr.width / 2), int(y)))
    return c


def tela_jogo(t, k):
    img = fundo(semente=10 + k)
    b = bola(*t["bola"], fio=50)
    pendura(img, b, W / 2, rot=(-3, 3)[k % 2])
    yb = b.height - 40
    rot = E.titulo(t["rotulo"], 80, BRANCO, MARROM, larg_max=W - 120)
    E.cola(img, rot, W / 2, yb + rot.height / 2, rot=(-1.5, 1.5)[k % 2])
    sub = E.pilula(t["sub"].upper(), 32, AMARELO, MARROM)
    ys = yb + rot.height + sub.height / 2 - 6
    E.cola(img, sub, W / 2, ys)
    topo = ys + sub.height / 2 + 30
    c = cartao_jogo(t, int(H - 50 - topo - 14))
    img.alpha_composite(c, (int(W / 2 - c.width / 2), int(topo)))
    return img


def capa():
    img = fundo(semente=3)
    for x, (txt, r, cor), fio, rot in [(200, ("2", 80, PETROLEO), 150, -4), (540, ("6", 105, LARANJA), 70, 2),
                                       (880, ("10", 130, VERM), 120, 4)]:
        pendura(img, bola(txt, r, cor, fio=fio), x, rot=rot)
    t = E.titulo("SUA CEIA\nTEM QUANTAS\nPESSOAS?", 128, BRANCO, MARROM, larg_max=W - 100)
    E.cola(img, t, W / 2, 720, rot=-2)
    s = E.texto("O jogo certo muda conforme o tamanho da turma.", 46, BRANCO, 800, larg_max=860)
    E.cola(img, s, W / 2, 720 + t.height / 2 + 70)
    a = E.pilula("ARRASTA", 44, AMARELO, MARROM, fonte_titulo=True)
    seta = Image.new("RGBA", (120, 90), (0, 0, 0, 0))
    ds = ImageDraw.Draw(seta)
    pts = [(6, 30), (62, 30), (62, 6), (110, 45), (62, 84), (62, 60), (6, 60)]
    ds.polygon([(x + 5, y + 5) for x, y in pts], fill=MARROM)
    ds.polygon(pts, fill=AMARELO, outline=MARROM, width=5)
    E.cola(img, a, W / 2 - 50, 1200, rot=2)
    E.cola(img, seta, W / 2 - 50 + a.width / 2 + 70, 1196)
    E.cola(img, E.logo(190), 115, 1262)
    return img


def final():
    img = fundo(semente=21)
    for x, (txt, r, cor), fio, rot in [(170, ("?", 85, PETROLEO), 110, -3), (910, ("?", 95, VERM), 140, 3)]:
        pendura(img, bola(txt, r, cor, fio=fio), x, rot=rot)
    E.cola(img, E.logo(300), W / 2, 150)
    t = E.titulo("QUANTAS PESSOAS\nVÃO ESTAR NA\nSUA CEIA?", 104, BRANCO, MARROM, larg_max=W - 120)
    E.cola(img, t, W / 2, 510, rot=-1.5)
    p = E.pilula("COMENTA AQUI!", 50, AMARELO, MARROM, fonte_titulo=True)
    E.cola(img, p, W / 2, 510 + t.height / 2 + 60, rot=2)
    s = E.texto("A gente indica o jogo certo pro tamanho da sua turma.", 40, BRANCO, 700, larg_max=840)
    E.cola(img, s, W / 2, 510 + t.height / 2 + 160)
    c = E.bloco(900, 330, BRANCO, raio=40, ow=7, sombra=14)
    l1 = E.titulo("ALUGA E TESTA\nANTES DO NATAL", 64, AMARELO, MARROM)
    c.alpha_composite(l1, (int(450 - l1.width / 2), 22))
    l2 = E.texto("Retire em Mauá ou receba em casa.\nLink na bio · @suavez_bg", 36, MARROM, 800, larg_max=820)
    c.alpha_composite(l2, (int(450 - l2.width / 2), 40 + l1.height))
    E.cola(img, c, W / 2, H - 70 - c.height / 2)
    return img


# ------------------------------------------------------------------ stories
def story_de(tela, k):
    st = fundo(1080, 1920, semente=40 + k)
    st.alpha_composite(tela, (0, 285))
    return st


def story_pergunta(titulo, sub, semente, bolas):
    st = fundo(1080, 1920, semente=semente)
    for x, (txt, r, cor), fio, rot in bolas:
        pendura(st, bola(txt, r, cor, fio=fio), x, rot=rot)
    t = E.titulo(titulo, 112, BRANCO, MARROM, larg_max=W - 110)
    E.cola(st, t, W / 2, 640, rot=-1.5)
    s = E.texto(sub, 44, BRANCO, 800, larg_max=860)
    E.cola(st, s, W / 2, 640 + t.height / 2 + 60)
    # 1050–1520 LIVRE para o adesivo do Instagram (enquete / caixinha)
    E.cola(st, E.logo(200), W / 2, 1700)
    return st


def main():
    os.makedirs(os.path.join(OUT, "stories"), exist_ok=True)
    telas = [capa()] + [tela_jogo(t, k) for k, t in enumerate(TELAS)] + [final()]
    for k, im in enumerate(telas, 1):
        im.convert("RGB").save(os.path.join(OUT, f"{k:02d}.png"))
        story_de(im, k).convert("RGB").save(os.path.join(OUT, "stories", f"story_{k:02d}.png"))
    story_pergunta("SUA CEIA VAI SER\nPEQUENA OU\nLOTADA?", "Vota aí embaixo!", 51,
                   [(250, ("2", 85, PETROLEO), 140, -3), (830, ("10", 130, VERM), 90, 3)]
                   ).convert("RGB").save(os.path.join(OUT, "story_enquete.png"))
    story_pergunta("QUANTAS PESSOAS\nVÃO ESTAR NA\nSUA CEIA?", "Responde aqui que a gente indica o jogo certo!", 52,
                   [(220, ("?", 90, LARANJA), 120, -3), (860, ("?", 110, PETROLEO), 80, 3)]
                   ).convert("RGB").save(os.path.join(OUT, "story_caixinha.png"))
    # folha de conferência
    th = [im.convert("RGB").resize((360, 450)) for im in telas]
    fol = Image.new("RGB", (360 * 6, 450), (0, 0, 0))
    for k, im in enumerate(th):
        fol.paste(im, (360 * k, 0))
    fol.save(os.path.join(OUT, "folha.jpg"), quality=88)
    print("ok", OUT)


if __name__ == "__main__":
    main()
