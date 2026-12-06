#!/usr/bin/env python3
"""Página de celular explicando os COMBOS (6/dez/2026, pedido dela: "uma página explicando os combos pra eu colocar o
link"). Hospedada pelo raw.githack.com com o hash do commit (como os gravadores). Cada combo leva para a página DELE no
site (Rejoy: suavez.rejoy.com.br/combo/<slug do site>, conferidos com 200). Preços = 5 dias (batem com o site).
Nada de prazo progressivo nem assinatura (indefinidos desde 13/nov).

    /usr/bin/python3 gerar_pagina.py     # pagina/index.html (+ pagina/img/*.jpg)
"""
import html
import os

import combos as C
import divulga as DV
import grade_combos2 as G2

ROOT = os.path.dirname(os.path.abspath(__file__))
SITE = "https://suavez.rejoy.com.br"
URL = {  # meu slug → slug da página do combo no site
    "linha-micro-1-2-3": "linha-micro-1-2-e-3", "linha-micro-4-5-6": "linha-micro-4-5-e-6",
    "linha-micro-7-8-9": "linha-micro-7-8-e-9",
    "combo-final-girl-happy-trails": "final-girl-happy-trails", "combo-final-girl-mansao-creech": "final-girl-mansao-creech",
    "combo-final-girl-carnificina-no-circo": "final-girl-carnificina-no-circo",
    "combo-final-girl-maple-lane": "final-girl-maple-lane",
    "final-girl-2-filmes-a": "final-girl-2-filmes-happy-trails-e-mansao-creech",
    "final-girl-2-filmes-b": "final-girl-2-filmes-circo-e-maple-lane",
    "final-girl-maratona": "final-girl-a-maratona-base-4-filmes",
    "marvel-united-pantera-negra": "marvel-united-pantera-negra", "marvel-united-guerra-civil": "marvel-united-civil-war",
    "marvel-united-aranhaverso": "marvel-united-aranhaverso", "marvel-united-3-expansoes": "marvel-united-3-expansoes",
    "x-men-blue-team": "x-men-blue-team", "x-men-gold-team": "x-men-gold-team", "x-men-blue-gold": "x-men-blue-team-gold-team",
    "dungeon-fighter-fogo-neles": "dungeon-fighter-fogo-neles", "festa-hitster": "festa-hitster-3-edicoes",
    "convidados-indesejados-1-e-2": "convidados-indesejados-1-2", "faz-ou-bebe-completo": "faz-ou-bebe-2-expansoes",
}
GRUPOS = [  # (título, explicação, slugs)
    ("Linha Micro da PaperGames", "As caixinhas do Reiner Knizia vêm em trio. <b>Leva as 3 pelo preço de 1.</b> Joguinhos de 10 minutos que cabem no bolso.",
     ["linha-micro-1-2-3", "linha-micro-4-5-6", "linha-micro-7-8-9"]),
    ("Final Girl", "Você precisa do jogo base e escolhe o “filme” (a expansão com o assassino). <b>No combo, cada filme sai pela metade do preço.</b> Quer maratonar? Tem o combo com os 4 filmes.",
     ["combo-final-girl-happy-trails", "combo-final-girl-mansao-creech", "combo-final-girl-carnificina-no-circo",
      "combo-final-girl-maple-lane", "final-girl-2-filmes-a", "final-girl-2-filmes-b", "final-girl-maratona"]),
    ("Marvel United", "De 1 a 4 heróis contra o vilão, todo mundo junto. <b>As expansões saem pela metade</b> quando vão com o jogo base.",
     ["marvel-united-pantera-negra", "marvel-united-guerra-civil", "marvel-united-aranhaverso", "marvel-united-3-expansoes"]),
    ("Marvel United: X-Men", "O X-Men com as equipes Blue e Gold. <b>Expansões pela metade.</b>",
     ["x-men-blue-team", "x-men-gold-team", "x-men-blue-gold"]),
    ("Pra festa e pra galera", "Combos pra noite render.",
     ["festa-hitster", "convidados-indesejados-1-e-2", "dungeon-fighter-fogo-neles", "faz-ou-bebe-completo"]),
]


def brl(v):
    return f"R$ {v:.2f}".replace(".", ",")


def card(c):
    s = c["slug"]
    de, por, p = DV.soma(c["jogos"]), DV.por(c), G2.pct(c)
    return f"""
    <a class="card" href="{SITE}/combo/{URL[s]}">
      <img src="img/{s}.jpg" alt="{html.escape(c['nome'])}" loading="lazy" width="640" height="640">
      <div class="info">
        <h3>{html.escape(c['nome'])}{' · 18+' if 'faz-ou-bebe' in s else ''}</h3>
        <p class="preco"><s>{brl(de)}</s> <strong>{brl(por)} <span class="selo">-{p}%</span></strong><span>5 dias</span></p>
        <span class="btn">Ver no site</span>
      </div>
    </a>"""


def main():
    cb = {c["slug"]: c for c in C.combos()}
    assert set(URL) == set(cb), set(cb) ^ set(URL)
    secoes = "".join(f"""
  <section>
    <h2>{t}</h2>
    <p class="exp">{e}</p>
    <div class="grade">{''.join(card(cb[s]) for s in ss)}</div>
  </section>""" for t, e, ss in GRUPOS)
    page = f"""<!doctype html>
<html lang="pt-BR">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Combos da Sua Vez</title>
<meta name="description" content="Jogos que combinam, alugados juntos e com desconto. Até 66% off.">
<link rel="icon" href="img/logo.png">
<link href="https://fonts.googleapis.com/css2?family=Figtree:wght@500;700;900&family=Lilita+One&display=swap" rel="stylesheet">
<style>
:root{{--mar:#3F2412;--pet:#1C7C96;--lar:#F48825;--ama:#FFC71F;--br:#FAFAFA;--fundo:#E3F3F6;--verm:#D6242C}}
*{{box-sizing:border-box}}
body{{margin:0;background:var(--fundo);color:var(--mar);font-family:Figtree,system-ui,sans-serif;font-weight:500;line-height:1.45}}
.topo{{background:var(--lar);padding:28px 16px 34px;text-align:center;border-bottom:5px solid var(--mar)}}
.logo{{display:inline-block;background:#fff;border:4px solid var(--mar);border-radius:18px;padding:8px 14px;box-shadow:5px 5px 0 var(--mar)}}
.logo img{{height:64px;display:block}}
h1{{font-family:'Lilita One',sans-serif;font-weight:400;color:#fff;font-size:44px;line-height:1.02;margin:18px 0 10px;
  text-shadow:3px 3px 0 var(--mar),-2px -2px 0 var(--mar),2px -2px 0 var(--mar),-2px 2px 0 var(--mar)}}
.topo p{{margin:0 auto;max-width:520px;font-size:18px;font-weight:700;color:var(--mar)}}
.ate{{display:inline-block;margin-top:14px;background:var(--ama);border:4px solid var(--mar);border-radius:999px;padding:6px 18px;
  font-family:'Lilita One';font-size:24px;box-shadow:4px 4px 0 var(--mar);transform:rotate(-2deg)}}
main{{max-width:760px;margin:0 auto;padding:0 16px 40px}}
.como{{background:#fff;border:4px solid var(--mar);border-radius:22px;box-shadow:6px 6px 0 var(--mar);padding:18px 18px 8px;margin:26px 0}}
.como h2{{margin-top:0}}
.como ol{{padding-left:22px;margin:0 0 10px}}
.como li{{margin-bottom:8px}}
h2{{font-family:'Lilita One';font-weight:400;font-size:30px;margin:34px 0 6px;color:var(--pet)}}
.exp{{margin:0 0 14px;font-size:16px}}
.grade{{display:grid;grid-template-columns:1fr 1fr;gap:12px}}
@media(min-width:620px){{.grade{{grid-template-columns:1fr 1fr 1fr}}}}
.card{{position:relative;display:block;text-decoration:none;color:inherit;background:#fff;border:3px solid var(--mar);
  border-radius:16px;overflow:hidden;box-shadow:4px 4px 0 var(--mar);display:flex;flex-direction:column}}
.card:active{{transform:translate(3px,3px);box-shadow:2px 2px 0 var(--mar)}}
.card img{{width:100%;height:auto;display:block;border-bottom:3px solid var(--mar)}}
.selo{{display:inline-block;vertical-align:3px;background:var(--verm);color:#fff;font-family:'Lilita One';font-weight:400;font-size:14px;
  border:2px solid var(--mar);border-radius:999px;padding:0 7px;transform:rotate(-4deg)}}
.info{{padding:9px 10px 12px;display:flex;flex-direction:column;flex:1}}
h3{{margin:0 0 4px;font-size:14px;line-height:1.25;font-weight:900;flex:1}}
.preco{{margin:0 0 8px;font-size:13px}}
.preco s{{opacity:.6}}
.preco strong{{display:block;font-size:19px;font-weight:900;color:var(--pet)}}
.preco span{{font-size:12px;opacity:.8}}
.btn{{display:block;text-align:center;background:var(--ama);border:3px solid var(--mar);border-radius:999px;padding:7px 4px;font-size:13px;font-weight:900}}
.fim{{text-align:center;background:var(--pet);color:#fff;border:4px solid var(--mar);border-radius:22px;box-shadow:6px 6px 0 var(--mar);
  padding:22px 16px;margin-top:40px}}
.fim h2{{color:#fff;margin:0 0 8px}}
.fim a.grande{{display:inline-block;margin-top:12px;background:var(--ama);color:var(--mar);text-decoration:none;font-weight:900;
  border:3px solid var(--mar);border-radius:999px;padding:12px 22px;font-size:18px}}
.fim .zap{{display:block;margin-top:14px;color:#fff}}
small.nota{{display:block;margin-top:24px;text-align:center;opacity:.75}}
</style>
</head>
<body>
<header class="topo">
  <a class="logo" href="{SITE}"><img src="img/logo.png" alt="Sua Vez · Locação de Jogos de Tabuleiro"></a>
  <h1>CHEGARAM OS<br>COMBOS!</h1>
  <p>Jogos que combinam, alugados juntos e com desconto.</p>
  <span class="ate">ATÉ 66% OFF</span>
</header>
<main>
  <div class="como">
    <h2>Como funciona</h2>
    <ol>
      <li><b>Escolhe o combo</b> aqui embaixo e toca nele pra abrir no nosso site.</li>
      <li><b>Reserva online</b> e escolhe: retirada em Mauá ou entrega na sua casa.</li>
      <li><b>Joga com tudo junto</b> por 5 dias (ou escolhe 7 dias no site).</li>
    </ol>
  </div>
{secoes}
  <div class="fim">
    <h2>Ficou com dúvida?</h2>
    <p>Chama a gente que a gente ajuda a escolher o combo certo pro seu rolê.</p>
    <a class="grande" href="{SITE}">Ver todos os jogos</a>
    <a class="zap" href="https://wa.me/5511977933910">WhatsApp (11) 97793-3910</a>
  </div>
  <small class="nota">Preços de 5 dias de aluguel. Retirada em Mauá ou entrega em casa. @suavez_bg</small>
</main>
</body>
</html>
"""
    open(os.path.join(ROOT, "pagina", "index.html"), "w").write(page)
    print("ok")


if __name__ == "__main__":
    main()
