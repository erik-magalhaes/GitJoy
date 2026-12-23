"""Capa do Reels "AI, MAS…" 2 (Erik, 23/dez/2026). Cara própria, diferente da 1ª (balão branco):
o close INDIGNADO dele no "fala que é igual War!" (111320, 82,6 s) com bordas vermelhas de raiva, "AI, MAS…" grande
em amarelo inclinado, selo "PARTE 2", pílula "TODA DESCULPA TEM UM JOGO!" e os 5 jogos do vídeo em leque no pé
(cobrem a caixa do Emblems). Tudo importante dentro de y 285–1635 (grade do perfil).

    /usr/bin/python3 capa_aimas2.py      # out/capa_aimas2.png
"""
import os
import subprocess
import sys

import imageio_ffmpeg
import numpy as np
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter

ROOT = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(ROOT)
sys.path.insert(0, os.path.join(REPO, "assinatura-reels"))
import estilo as E  # noqa: E402

W, H = 1080, 1920
OUT = os.path.join(ROOT, "out")
A = os.path.join(ROOT, "assets", "aimas")
BRUTO, T, Z, CX, TOPO = "111320", 82.77, 1.25, 560, 470
JOGOS = ["throw-throw-burrito", "marvel-united", "dracula-vs-van-helsing", "unicorn-fever", "trio"]


def quadro():
    o = os.path.join(OUT, f"_capa_aimas2_{BRUTO}_{T}.png")
    if not os.path.exists(o):
        subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(), "-y", "-loglevel", "error", "-ss", str(T), "-i",
                        os.path.join(ROOT, "brutos", "dez23", f"20261223_{BRUTO}.mp4"), "-frames:v", "1", o], check=True)
    return Image.open(o).convert("RGB")


def fundo():
    im = quadro()
    w, h = W / Z, H / Z
    x0 = min(max(0, CX - w / 2), im.width - w)
    y0 = min(max(0, TOPO), im.height - h)
    im = im.crop((int(x0), int(y0), int(x0 + w), int(y0 + h))).resize((W, H), Image.LANCZOS)
    im = ImageEnhance.Contrast(im).enhance(1.05)
    im = im.filter(ImageFilter.UnsharpMask(1.6, 40, 3)).convert("RGBA")
    # bordas vermelhas de raiva (vinheta radial)
    yy, xx = np.mgrid[0:H, 0:W]
    d = np.sqrt(((xx - W / 2) / (W * 0.62)) ** 2 + ((yy - H * 0.47) / (H * 0.55)) ** 2)
    a = (np.clip((d - 0.55) / 0.5, 0, 1) ** 1.4 * 210).astype(np.uint8)
    vermelho = Image.new("RGBA", (W, H), (200, 30, 30, 255))
    vermelho.putalpha(Image.fromarray(a))
    im.alpha_composite(vermelho)
    # pé escuro pra destacar os jogos
    g = np.clip((yy[:, :1] - 1250) / 500, 0, 1) ** 1.3 * 190
    sombra = Image.new("RGBA", (W, H), (40, 14, 8, 255))
    sombra.putalpha(Image.fromarray(np.repeat(g, W, 1).astype(np.uint8)))
    im.alpha_composite(sombra)
    return im


def capa():
    img = fundo()
    t = E.titulo("AI, MAS…", 200, E.AMARELO, E.MARROM, sw=14, sombra=12)
    E.cola(img, t, W / 2 - 10, 560, rot=-5)
    selo = E.pilula("PARTE 2", 54, (206, 38, 44), E.BRANCO, fonte_titulo=True)
    E.cola(img, selo, 850, 425, rot=8)
    p = E.pilula("TODA DESCULPA TEM UM JOGO!", 50, E.BRANCO, E.MARROM, fonte_titulo=True)
    E.cola(img, p, W / 2, 1345, rot=2)
    for i, j in enumerate(JOGOS):
        c = Image.open(os.path.join(A, j + ".jpg")).convert("RGB")
        c.thumbnail((200, 200))
        cart = E.bloco(c.width + 16, c.height + 16, E.BRANCO, raio=14, ow=5, sombra=7)
        cart.paste(c, (8, 8))
        x = W / 2 + (i - 2) * 196
        E.cola(img, cart, x, 1510 + abs(i - 2) * 22, rot=(-10, -5, 0, 5, 10)[i])
    E.cola(img, E.logo(170), 150, 140, rot=-4)
    return img


def enquadra(bruto, t, largura=380, yrosto=880):
    """acha o rosto (YuNet) e escolhe zoom/centro: rosto com `largura` px, centro em y = yrosto."""
    import cv2
    import numpy as np
    global BRUTO, T, Z, CX, TOPO
    BRUTO, T = bruto, t
    im = np.asarray(quadro())[:, :, ::-1].copy()
    det = cv2.FaceDetectorYN.create(os.path.join(ROOT, "assets", "modelos", "yunet.onnx"), "", (im.shape[1], im.shape[0]), 0.6)
    _, fc = det.detect(im)
    x, y, w, h = max(fc, key=lambda q: q[2])[:4]
    Z = max(1.0, largura / w)
    CX = x + w / 2
    TOPO = y + h / 2 - yrosto / Z


# fotos escolhidas da folha de opções (sorrindo e olhando pra câmera)
OPCOES = {"4": ("111655", 18.73), "12": ("111320", 52.17), "14": ("111013", 124.4)}


def main():
    os.makedirs(OUT, exist_ok=True)
    if len(sys.argv) > 1:
        for k in sys.argv[1:]:
            enquadra(*OPCOES[k])
            capa().convert("RGB").save(os.path.join(OUT, f"capa_aimas2_{k}.png"))
        print("ok")
        return
    enquadra(*OPCOES["4"])                    # escolhida por ele (opção 1 da folha)
    capa().convert("RGB").save(os.path.join(OUT, "capa_aimas2.png"))
    print("ok")


if __name__ == "__main__":
    main()
