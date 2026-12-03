#!/usr/bin/env python3
"""COMBOS do site novo (Rejoy, 3/dez/2026, pedido dele): a Rejoy tem "Criar Combo" (nome, slug, descrição, imagem, jogos,
desconto % ou R$ sobre a SOMA dos preços cheios; só ficam as faixas de dias que todos os jogos têm — todos têm 5 e 7 dias).
Ideias dele: Linha Micro da PaperGames = 3 caixinhas pelo preço de 1; jogo base + expansão com a EXPANSÃO PELA METADE
(Final Girl, Marvel United, Dungeon Fighter). Extras meus: Hitster (3 pelo preço de 2), Convidados Indesejados 1 + 2,
Faz ou Bebe + 2 expansões.

Fotos e preços do site novo: API `api.rejoy.com.br/api/boardgames?per_page=100&page=N` com o cabeçalho
`x-tenant-id: suavez` (→ assets/site/*.jpg + dados.json). As fotos do site são render 3D em fundo laranja liso: recorte por
matiz (laranja ligado à borda) + casco convexo. Marvel United no site é só a CAPA → caixas 3D oficiais de marvel-reels.

    /usr/bin/python3 combos.py      # out/<slug>.png (1080x1080) + out/combos.md (nome, slug, descrição, jogos, desconto)
"""
import json
import os
import sys

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

ROOT = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(ROOT)
sys.path.insert(0, os.path.join(REPO, "assinatura-reels"))
import estilo as E  # noqa: E402

SITE = os.path.join(ROOT, "assets", "site")
OUT = os.path.join(ROOT, "out")
DADOS = json.load(open(os.path.join(SITE, "dados.json")))
MARVEL = os.path.join(REPO, "marvel-reels", "assets", "caixas")
MAR, PET, LAR, AMA, BR = E.MARROM, E.PETROLEO, E.LARANJA, E.AMARELO, E.BRANCO
S = 1080

CAIXA_MARVEL = {
    "marvel-united": "base.png", "marvel-united-x-men": "xmen.png", "marvel-united-spider-geddon": "spider_geddon.png",
    "marvel-united-civil-war": "civil_war.png", "marvel-united-rise-of-the-black-panther": "rise_of_the_black_panther.png",
    "marvel-united-enter-the-spider-verse": "enter_the_spider_verse.png",
    "marvel-united-x-men-blue-team": "blue_team.png", "marvel-united-x-men-gold-team": "x_men_gold_team.png",
}

FG = {"final-girl-the-happy-trails-horror": "Happy Trails",
      "final-girl-the-haunting-of-creech-manor": "Mansão Creech",
      "final-girl-carnage-at-the-carnival": "Carnificina no Circo",
      "final-girl-frightmare-on-maple-lane": "Maple Lane"}
FG_LONGO = {"final-girl-the-happy-trails-horror": "O Terror em Happy Trails (o açougueiro Hans no acampamento)",
            "final-girl-the-haunting-of-creech-manor": "A Assombração da Mansão Creech (o Poltergeist)",
            "final-girl-carnage-at-the-carnival": "Carnificina no Circo (o Geppetto)",
            "final-girl-frightmare-on-maple-lane": "Terror em Maple Lane (o Dr. Medo)"}


def preco(slug, dias):
    return float(next(p["price"] for p in DADOS[slug]["precos"] if p["days"] == dias))


# ------------------------------------------------------------------ recortes
VMIN = {"final-girl": 45}
# caixas cor de laranja/marrom (o recorte por cor comia a borda): polígono dos cantos medido na foto, em % da imagem
POLY = {"procuratos": [(22.6, 9.6), (66.5, 4.4), (76.6, 7.6), (76.2, 88.9), (29.0, 96.2), (22.8, 93.8)],
        "qui-quitanda": [(23.6, 10.3), (66.0, 4.6), (77.4, 7.2), (77.0, 88.6), (25.0, 96.2), (23.7, 94.0)]}  # caixa preta com sombra laranja escura atrás (nas outras, V baixo comia a caixa)


def recorte(slug):
    cache = os.path.join(ROOT, "assets", "recorte", f"{slug}.png")
    if os.path.exists(cache):
        return Image.open(cache).convert("RGBA")
    os.makedirs(os.path.dirname(cache), exist_ok=True)
    if slug in CAIXA_MARVEL:
        im = Image.open(os.path.join(MARVEL, CAIXA_MARVEL[slug])).convert("RGBA")
        im = im.crop(im.getbbox())
        im.save(cache)
        return im
    bgr = cv2.imread(os.path.join(SITE, f"{slug}.jpg"))
    hsv = cv2.cvtColor(bgr, cv2.COLOR_BGR2HSV)
    H, Sa, V = [hsv[..., i].astype(int) for i in range(3)]
    canto = hsv[5:40, 5:40].reshape(-1, 3).mean(0)
    if not (5 <= canto[0] <= 22 and canto[1] > 120):          # não é foto em fundo laranja: capa chapada
        im = Image.open(os.path.join(SITE, f"{slug}.jpg")).convert("RGBA")
        m = Image.new("L", im.size, 0)
        ImageDraw.Draw(m).rounded_rectangle((0, 0, im.width - 1, im.height - 1), 26, fill=255)
        im.putalpha(m)
        im.save(cache)
        return im
    # fundo = mesma cor do canto (matiz ±5, saturação alta), incluindo a SOMBRA laranja mais escura atrás da caixa
    hb = np.median(H[:30, :30])
    if slug in POLY:
        h_, w_ = H.shape
        m = np.zeros((h_, w_), np.uint8)
        cv2.fillPoly(m, [np.array([(x * w_ / 100, y * h_ / 100) for x, y in POLY[slug]], np.int32)], 1)
        a = cv2.GaussianBlur(m.astype(np.float32) * 255, (0, 0), 1.5).astype(np.uint8)
        im = Image.fromarray(np.dstack([cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB), a]))
        im = im.crop(im.getbbox())
        im.save(cache)
        return im
    lar = ((np.abs(H - hb) <= 5) & (Sa > 150) & (V > VMIN.get(slug, 85))).astype(np.uint8)
    n, lab = cv2.connectedComponents(lar)
    borda = set(np.unique(np.concatenate([lab[0], lab[-1], lab[:, 0], lab[:, -1]]))) - {0}
    obj = (~np.isin(lab, list(borda))).astype(np.uint8)
    obj = cv2.morphologyEx(obj, cv2.MORPH_OPEN, np.ones((7, 7), np.uint8))
    n, lab, st, _ = cv2.connectedComponentsWithStats(obj)
    grandes = [k for k in range(1, n) if st[k, 4] > 0.02 * obj.size]
    m = np.isin(lab, grandes).astype(np.uint8)
    pts = cv2.findNonZero(m)
    hull = cv2.convexHull(pts)
    m = np.zeros_like(m)
    cv2.fillPoly(m, [hull], 1)
    m = cv2.erode(m, np.ones((5, 5), np.uint8))
    a = cv2.GaussianBlur(m.astype(np.float32) * 255, (0, 0), 1.2).astype(np.uint8)
    im = Image.fromarray(np.dstack([cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB), a]))
    im = im.crop(im.getbbox())
    im.save(cache)
    return im


def sombra(im, r=14, d=(10, 16), a=0.45):
    pad = r * 3
    s = Image.new("RGBA", (im.width + 2 * pad, im.height + 2 * pad), (0, 0, 0, 0))
    al = Image.new("L", s.size, 0)
    al.paste(im.split()[3].point(lambda v: int(v * a)), (pad + d[0], pad + d[1]))
    s.putalpha(al.filter(ImageFilter.GaussianBlur(r)))
    s = Image.composite(Image.new("RGBA", s.size, (60, 25, 0, 255)), s, s.split()[3])
    s.alpha_composite(im, (pad, pad))
    return s


# ------------------------------------------------------------------ arte
LARANJA_SITE = (238, 112, 30)   # o laranja liso das fotos do site (estética do site: fundo SEMPRE laranja)


def fundo(cor=None):
    """Fundo laranja como as fotos do site: liso, um pouco mais claro no meio (luz de estúdio)."""
    base = np.array(LARANJA_SITE, np.float32)
    yy, xx = np.mgrid[0:S, 0:S].astype(np.float32)
    r = np.sqrt(((xx - S / 2) / (S * 0.75)) ** 2 + ((yy - S * 0.55) / (S * 0.75)) ** 2)
    luz = np.clip(1 - r, 0, 1)[..., None]
    img = base * (0.9 + 0.17 * luz)
    return Image.fromarray(np.clip(img, 0, 255).astype(np.uint8)).convert("RGBA")


def leque(slugs, larg, alt):
    """Caixas lado a lado em leque, a do meio na frente."""
    ims = [recorte(s) for s in slugs]
    n = len(ims)
    hmax = alt if n <= 2 else alt * (0.92 if n == 3 else 0.8)
    esc = [min(hmax / im.height, (larg / (n * 0.72 + 0.28)) / im.width, (larg / n * 1.12) / im.width) for im in ims]
    ims = [im.resize((int(im.width * e), int(im.height * e)), Image.LANCZOS) for im, e in zip(ims, esc)]
    passo = larg / (n + 0.4)
    tela = Image.new("RGBA", (int(larg + 200), int(alt + 200)), (0, 0, 0, 0))
    cx0 = tela.width / 2 - passo * (n - 1) / 2
    ordem = sorted(range(n), key=lambda k: -abs(k - (n - 1) / 2))
    rots = np.linspace(7, -7, n) if n > 1 else [0]
    for k in ordem:
        im = sombra(ims[k].rotate(rots[k], expand=True, resample=Image.BICUBIC))
        x = cx0 + k * passo - im.width / 2
        y = tela.height / 2 - im.height / 2 + abs(k - (n - 1) / 2) * 18
        tela.alpha_composite(im, (int(x), int(y)))
    return tela


def selo(txt, s=58, cor=AMA, cor_txt=MAR):
    return E.pilula(txt, s, cor, cor_txt, fonte_titulo=True)


def arte(c):
    img = fundo()
    E.cola(img, E.pilula("COMBO", 40, PET, BR, fonte_titulo=True), 540, 92, -2, 1, 1)
    tit = E.titulo(c["titulo"], c.get("tam", 84), BR)
    if tit.width > 1000:
        tit = tit.resize((1000, int(tit.height * 1000 / tit.width)), Image.LANCZOS)
    E.cola(img, tit, 540, 200 + (tit.height - 110) / 2, -1, 1, 1)
    topo = 250 + tit.height
    alt = 845 - topo
    lq = leque(c["jogos"], 960, alt)
    E.cola(img, lq, 540, topo + alt / 2 + 20, 0, 1, 1)
    E.cola(img, selo(c["oferta"], c.get("tam_oferta", 56)), 540, 905, 2, 1, 1)
    if c.get("sub"):
        E.cola(img, E.pilula(c["sub"], 32, BR, MAR), 540, 1000, -1, 1, 1)
    lg = E.logo(150)
    img.alpha_composite(lg, (S - lg.width - 30, 26))
    return img.convert("RGB")


# ------------------------------------------------------------------ os combos
def desconto_meia(exps, dias=5):
    return round(sum(preco(s, dias) for s in exps) / 2 * 2 + 1e-6) / 2   # metade, arredondada pra 0,50


def combos():
    C = []
    micro = [("Linha Micro 1, 2 e 3", "linha-micro-1-2-3", ["o-que-o-que", "duo-regna", "qui-quitanda"]),
             ("Linha Micro 4, 5 e 6", "linha-micro-4-5-6", ["procuratos", "glifos", "glitches"]),
             ("Linha Micro 7, 8 e 9", "linha-micro-7-8-9", ["lemur", "cordoba", "lux-nova"])]
    for nome, slug, js in micro:
        nomes = ", ".join(DADOS[j]["nome"] for j in js[:-1]) + " e " + DADOS[js[-1]]["nome"]
        C.append(dict(nome=nome, slug=slug, jogos=js, titulo=nome.upper().replace(", ", "·").replace(" E ", "·"),
                      oferta="3 PELO PREÇO DE 1!", sub="as caixinhas da PaperGames, todas do Reiner Knizia",
                      tipo="Percentual (%)", valor="66,67",
                      desc=f"As três caixinhas da Linha Micro da PaperGames juntas: {nomes}. São jogos rápidos de 10 minutos, "
                           f"todos do Reiner Knizia, que cabem no bolso e na mesa do bar. Leve as três pelo preço de uma!"))
    fg = list(FG)
    for s in fg:
        C.append(dict(nome=f"Final Girl + {FG[s]}", slug="combo-final-girl-" + FG[s].lower().replace("ã", "a").replace(" ", "-"),
                      jogos=["final-girl", s], titulo=f"FINAL GIRL\n+ {FG[s].upper()}", tam=78,
                      oferta="O FILME SAI PELA METADE!", sub="jogo base + 1 filme",
                      tipo="Valor fixo (R$)", valor=f"{desconto_meia([s]):.2f}".replace(".", ","),
                      desc=f"O jogo base do Final Girl com o filme {FG_LONGO[s]}. Você joga sozinho: salve as vítimas, "
                           f"ache uma arma e enfrente o assassino. No combo, o filme sai pela metade do preço."))
    for par, nome in (((fg[0], fg[1]), "Final Girl + 2 filmes (Happy Trails e Mansão Creech)"),
                      ((fg[2], fg[3]), "Final Girl + 2 filmes (Circo e Maple Lane)")):
        C.append(dict(nome=nome, slug="final-girl-2-filmes-" + ("a" if par[0] == fg[0] else "b"), jogos=["final-girl", *par],
                      titulo=f"FINAL GIRL\n+ 2 FILMES", tam=84, oferta="OS FILMES SAEM PELA METADE!", tam_oferta=50,
                      sub=f"{FG[par[0]]} + {FG[par[1]]}",
                      tipo="Valor fixo (R$)", valor=f"{desconto_meia(par):.2f}".replace(".", ","),
                      desc=f"O jogo base do Final Girl com dois filmes: {FG_LONGO[par[0]]} e {FG_LONGO[par[1]]}. "
                           f"Dois assassinos diferentes pra enfrentar sozinho, e os filmes saem pela metade do preço."))
    C.append(dict(nome="Final Girl: a maratona (base + 4 filmes)", slug="final-girl-maratona", jogos=["final-girl", *fg],
                  titulo="FINAL GIRL:\nA MARATONA", tam=84, oferta="OS 4 FILMES PELA METADE!", tam_oferta=50,
                  sub="jogo base + os 4 filmes da 1ª temporada",
                  tipo="Valor fixo (R$)", valor=f"{desconto_meia(fg):.2f}".replace(".", ","),
                  desc="O jogo base do Final Girl com os 4 filmes: Happy Trails, Mansão Creech, Carnificina no Circo e Maple "
                       "Lane. Quatro assassinos e quatro cenários pra maratonar sozinho, com todos os filmes pela metade do preço."))
    mu = [("Marvel United + Pantera Negra", "marvel-united-pantera-negra", ["marvel-united", "marvel-united-rise-of-the-black-panther"],
           "MARVEL UNITED\n+ PANTERA NEGRA", "o jogo base com a expansão Rise of the Black Panther (Pantera Negra, Shuri e Killmonger)"),
          ("Marvel United + Civil War", "marvel-united-guerra-civil", ["marvel-united", "marvel-united-civil-war"],
           "MARVEL UNITED\n+ CIVIL WAR", "o jogo base com a expansão Civil War, que coloca heróis contra heróis"),
          ("Marvel United + Aranhaverso", "marvel-united-aranhaverso", ["marvel-united", "marvel-united-enter-the-spider-verse"],
           "MARVEL UNITED\n+ ARANHAVERSO", "o jogo base com a expansão Enter the Spider-Verse, cheia de Aranhas de outros universos"),
          ("Marvel United + 3 expansões", "marvel-united-3-expansoes",
           ["marvel-united", "marvel-united-rise-of-the-black-panther", "marvel-united-civil-war", "marvel-united-enter-the-spider-verse"],
           "MARVEL UNITED\n+ 3 EXPANSÕES", "o jogo base com Rise of the Black Panther, Civil War e Enter the Spider-Verse"),
          ("X-Men + Blue Team", "x-men-blue-team", ["marvel-united-x-men", "marvel-united-x-men-blue-team"],
           "X-MEN\n+ BLUE TEAM", "o Marvel United: X-Men com a expansão Blue Team"),
          ("X-Men + Gold Team", "x-men-gold-team", ["marvel-united-x-men", "marvel-united-x-men-gold-team"],
           "X-MEN\n+ GOLD TEAM", "o Marvel United: X-Men com a expansão Gold Team"),
          ("X-Men + Blue Team + Gold Team", "x-men-blue-gold", ["marvel-united-x-men", "marvel-united-x-men-blue-team",
                                                               "marvel-united-x-men-gold-team"],
           "X-MEN + BLUE\n+ GOLD TEAM", "o Marvel United: X-Men com as duas expansões, Blue Team e Gold Team")]
    for nome, slug, js, tit, txt in mu:
        exps = js[1:]
        C.append(dict(nome=nome, slug=slug, jogos=js, titulo=tit, tam=80,
                      oferta=("EXPANSÃO PELA METADE!" if len(exps) == 1 else "EXPANSÕES PELA METADE!"), tam_oferta=52,
                      sub="1 a 4 heróis contra o vilão, todo mundo junto",
                      tipo="Valor fixo (R$)", valor=f"{desconto_meia(exps):.2f}".replace(".", ","),
                      desc=f"Marvel United é cooperativo: vocês jogam juntos com os heróis pra derrotar o vilão. Neste combo vem "
                           f"{txt}. " + ("A expansão sai" if len(exps) == 1 else "As expansões saem") + " pela metade do preço."))
    C.append(dict(nome="Dungeon Fighter + Fogo Neles!", slug="dungeon-fighter-fogo-neles",
                  jogos=["dungeon-fighter", "dungeon-fighter-fire-at-will"], titulo="DUNGEON FIGHTER\n+ FOGO NELES!", tam=78,
                  oferta="EXPANSÃO PELA METADE!", tam_oferta=52, sub="o jogo em que você ataca jogando o dado na mesa",
                  tipo="Valor fixo (R$)", valor=f"{desconto_meia(['dungeon-fighter-fire-at-will']):.2f}".replace(".", ","),
                  desc="Dungeon Fighter é cooperativo e de habilidade: pra atacar os monstros você arremessa o dado no alvo, "
                       "quicando na mesa, por baixo da perna, de olho fechado... A expansão Fogo Neles! traz armas novas e "
                       "sai pela metade do preço no combo."))
    C.append(dict(nome="Festa Hitster (3 edições)", slug="festa-hitster", jogos=["hitster", "hitster-lado-b", "hitster-verao"],
                  titulo="FESTA HITSTER", oferta="3 PELO PREÇO DE 2!", sub="Hitster + Lado B + Summer Party",
                  tipo="Percentual (%)", valor="33,33",
                  desc="As três edições do Hitster juntas: o original, o Lado B e o Summer Party. Muito mais músicas pra "
                       "festa não acabar, e você leva as três pelo preço de duas."))
    C.append(dict(nome="Convidados Indesejados 1 + 2", slug="convidados-indesejados-1-e-2",
                  jogos=["awkward-guests", "convidados-indesejados-2-os-casos-berwick"],
                  titulo="CONVIDADOS\nINDESEJADOS 1 + 2", tam=80, oferta="O 2 SAI PELA METADE!", tam_oferta=54,
                  sub="dois mistérios de assassinato pra resolver",
                  tipo="Valor fixo (R$)", valor=f"{desconto_meia(['convidados-indesejados-2-os-casos-berwick']):.2f}".replace(".", ","),
                  desc="Os dois Convidados Indesejados juntos: interrogue suspeitos, troque pistas e descubra quem matou, como "
                       "e por quê. No combo, o 2 (Os Casos Berwick) sai pela metade do preço."))
    C.append(dict(nome="Faz ou Bebe + 2 expansões", slug="faz-ou-bebe-completo",
                  jogos=["faz-ou-bebe-original", "faz-ou-bebe-errou-bebeu", "faz-ou-bebe-pesadao"],
                  titulo="FAZ OU BEBE\nCOMPLETO", tam=84, oferta="EXPANSÕES PELA METADE!", tam_oferta=52,
                  sub="Original + Errou, Bebeu + Pesadão · 18+",
                  tipo="Valor fixo (R$)", valor=f"{desconto_meia(['faz-ou-bebe-errou-bebeu', 'faz-ou-bebe-pesadao']):.2f}".replace(".", ","),
                  desc="O Faz ou Bebe com as duas expansões, Errou, Bebeu e Pesadão: muito mais cartas pro rolê. Proibido para "
                       "menores de 18 anos. No combo, as expansões saem pela metade do preço."))
    return C


def precos_txt(c):
    linhas = []
    for dias in (5, 7):
        soma = sum(preco(j, dias) for j in c["jogos"])
        v = float(c["valor"].replace(",", "."))
        final = soma * (1 - v / 100) if c["tipo"].startswith("Perc") else soma - v
        linhas.append(f"{dias} dias: R$ {soma:.2f} → R$ {final:.2f}".replace(".", ","))
    return " · ".join(linhas)


def main():
    os.makedirs(OUT, exist_ok=True)
    so = sys.argv[1:]
    md = ["# Combos para o site (Rejoy)\n",
          "Em cada combo: Nome, Endereço (slug), Descrição, Imagem (o PNG com o mesmo nome do slug), os Jogos e o Desconto.\n"]
    ims = []
    for c in combos():
        if so and c["slug"] not in so:
            continue
        im = arte(c)
        im.save(os.path.join(OUT, f"{c['slug']}.png"))
        ims.append(im)
        md += [f"## {c['nome']}\n", f"- **Nome:** {c['nome']}", f"- **Endereço (slug):** {c['slug']}",
               f"- **Descrição:** {c['desc']}", f"- **Imagem:** {c['slug']}.png",
               f"- **Jogos:** " + " + ".join(DADOS[j]['nome'] for j in c["jogos"]),
               f"- **Desconto:** {c['tipo']} · {c['valor']}", f"- **Preço (o site calcula):** {precos_txt(c)}\n"]
    open(os.path.join(OUT, "combos.md"), "w").write("\n".join(md))
    k = 5
    sh = Image.new("RGB", (k * 300, ((len(ims) + k - 1) // k) * 300), "white")
    for i, im in enumerate(ims):
        sh.paste(im.resize((300, 300)), ((i % k) * 300, (i // k) * 300))
    sh.save(os.path.join(OUT, "previa.jpg"))
    print(len(ims), "combos →", OUT)


if __name__ == "__main__":
    main()
