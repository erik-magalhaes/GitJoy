"""Capa do Reels do boop. (foto da Jéssica, desespelhada) — out/capa_boop.png"""
from PIL import Image, ImageDraw, ImageFont
F = "../assinatura-reels/assets/fonts/LilitaOne.ttf"
MARROM, AMARELO, BRANCO, NAVY = (63, 36, 18), (255, 199, 31), (250, 250, 250), (30, 36, 82)

im = Image.open("assets/capa_jess.jpg").convert("RGB")
# degradê azul-marinho no alto para o título ficar legível
g = Image.new("L", (1, 1920))
for y in range(1920):
    g.putpixel((0, y), int(225 * max(0, min(1, (720 - y) / 420))))
cor = Image.new("RGB", im.size, (20, 24, 58))
im = Image.composite(cor, im, g.resize(im.size))
d = ImageDraw.Draw(im)

def txt(s, y, tam, cor, sombra=10):
    f = ImageFont.truetype(F, tam)
    w = d.textlength(s, font=f)
    x = (1080 - w) / 2
    d.text((x + sombra, y + sombra), s, font=f, fill=MARROM, stroke_width=12, stroke_fill=MARROM)
    d.text((x, y), s, font=f, fill=cor, stroke_width=12, stroke_fill=MARROM)

txt("APRENDA A JOGAR", 290, 84, BRANCO)
txt("EM 1 MINUTO", 380, 132, AMARELO)
txt("OU MENOS!", 520, 84, BRANCO)

logo = Image.open("../hobby-reels/assets/logo_suavez.png").convert("RGBA")
logo.thumbnail((190, 190))
card = Image.new("RGBA", (logo.width + 24, logo.height + 24), (250, 250, 250, 255))
card.paste(logo, (12, 12), logo)
ImageDraw.Draw(card).rectangle([0, 0, card.width - 1, card.height - 1], outline=MARROM, width=5)
im.paste(card, (1080 - card.width - 40, 60), card)
im.save("out/capa_boop.png")
