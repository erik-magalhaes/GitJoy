#!/usr/bin/env python3
"""Stories de resposta à CAIXINHA de perguntas (29/nov/2026): perguntaram do Santorini e das miniaturas do Dead by
Daylight. Ele gravou só as peças na mesa (brutos `brutos/nov29/`, Drive de brutos 20261129_144011 = Santorini,
20261129_143332 = Dead by Daylight, fora do git; sem narração). Igual ao `marvel-reels/story_caixinha.py`: o vídeo dele
acelerado + uma frase curta por trecho num cartão (visual da Jéssica). Sai SEM som (ele põe música no Instagram).

    /usr/bin/python3 stories_caixinha.py santorini|dbd [--frame T ...]     # out/story_<nome>.mp4
"""
import os
import subprocess
import sys

from PIL import Image

ROOT = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(ROOT)
sys.path.insert(0, os.path.join(REPO, "assinatura-reels"))
import estilo as E  # noqa: E402
import imageio_ffmpeg  # noqa: E402

FF = imageio_ffmpeg.get_ffmpeg_exe()
BR = os.path.join(ROOT, "brutos", "nov29")
OUT = os.path.join(ROOT, "out")
W, H, FPS = 1080, 1920, 30
VERM = (200, 30, 40)

# trechos do bruto: (ini, fim, selo, frase) — cada trecho mostra uma frase
STORIES = {
    "santorini": dict(bruto="144011", vel=1.6, trechos=[
        (0.5, 4.5, "VOCÊS PEDIRAM:", "COMO É O\nSANTORINI?"),
        (6.0, 12.5, "1", "Cada um tem 2 construtores\nnuma ilha grega"),
        (12.5, 20.0, "2", "Na sua vez: move 1 casa\ne constrói do ladinho"),
        (21.0, 30.0, "3", "As torres sobem andar por andar,\nmas só dá pra subir 1 de cada vez"),
        (31.0, 37.0, "4", "A cúpula azul fecha a torre:\nninguém sobe mais ali!"),
        (39.0, 47.0, "5", "Chegou no 3º andar?\nGANHOU!"),
        (48.0, 58.3, "TEM NA SUA VEZ!", "E as cartas de deuses\nmudam as regras!\n2 a 4 jogadores · 20 min"),
    ]),
    "dbd": dict(bruto="143332", vel=1.3, y=1520, trechos=[  # legenda EMBAIXO: em cima tampava o rosto das miniaturas
        (0.0, 5.0, "VOCÊS PEDIRAM:", "MOSTRA AS MINIATURAS\nDO DEAD BY DAYLIGHT!"),
        (5.0, 11.5, "1", "Vem tudo em miniatura:\nassassinos e sobreviventes!"),
        (11.5, 17.0, "2", "É 1 contra 4: um jogador\né o ASSASSINO"),
        (17.0, 24.0, "3", "Os sobreviventes consertam\n4 geradores pra abrir a saída..."),
        (24.0, 31.0, "4", "...e o assassino caça todo mundo\npra pendurar nos ganchos!"),
        (31.0, 38.0, "TEM NA SUA VEZ!", "Você seria o assassino\nou um sobrevivente?\n3 a 5 jogadores · 60 min · 18+"),
    ]),
    "tikal": dict(bruto="145810", vel=1.15, trechos=[
        (0.3, 4.5, "VOCÊS PEDIRAM:", "COMO É O\nTIKAL?"),
        (4.5, 10.5, "1", "Vocês são exploradores numa\nselva cheia de templos perdidos"),
        (10.5, 17.0, "2", "10 pontos de ação por turno:\nandar, escavar, achar TESOUROS..."),
        (17.0, 22.0, "3", "Quem tem mais exploradores\nnum templo leva os pontos dele"),
        (22.0, 27.0, "4", "Pôs um GUARDIÃO no topo?\nO templo fica seu até o fim!"),
        (27.0, 30.5, "5", "Quando um vulcão aparece,\ntodo mundo pontua"),
        (30.5, 33.4, "TEM NA SUA VEZ!", "2 a 4 jogadores · 90 min\nreserve pelo link na bio"),
    ]),
}


def caixa_texto(peq, frase):
    tx = E.texto(frase, 52, E.MARROM, 900, larg_max=900, entre=1.12)
    w, h = max(tx.width + 90, 700), tx.height + 110
    b = E.bloco(w, h, (255, 250, 238), raio=34, ow=7, sombra=12).copy()
    b.alpha_composite(tx, ((w - tx.width) // 2, 62))
    pl = E.pilula(peq, 38, VERM, (255, 255, 255), fonte_titulo=True)
    out = Image.new("RGBA", (max(w, pl.width) + 20, h + pl.height // 2 + 20), (0, 0, 0, 0))
    out.alpha_composite(b, ((out.width - w) // 2, pl.height // 2))
    out.alpha_composite(pl, ((out.width - pl.width) // 2, 0))
    return out


def cronologia(cfg):
    t, tl = 0.0, []
    for a, b, p, f in cfg["trechos"]:
        d = (b - a) / cfg["vel"]
        tl.append((t, t + d, p, f))
        t += d
    return tl, t


def render(nome, frames=None):
    cfg = STORIES[nome]
    os.makedirs(OUT, exist_ok=True)
    tl, dur = cronologia(cfg)
    caixas = [caixa_texto(p, f) for _, _, p, f in tl]
    logo = E.logo(170)
    src = os.path.join(BR, cfg["bruto"] + ".mp4")
    fc = [f"[0:v]trim={a}:{b},setpts=PTS-STARTPTS[v{k}]" for k, (a, b, _, _) in enumerate(cfg["trechos"])]
    n_ = len(cfg["trechos"])
    gv = ";".join(fc) + ";" + "".join(f"[v{k}]" for k in range(n_)) + f"concat=n={n_}:v=1:a=0," + \
        f"setpts=PTS/{cfg['vel']},fps={FPS},scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H}," + \
        "hqdn3d=2:2:3:3,eq=contrast=1.03:saturation=1.04[v]"
    vid = os.path.join(OUT, f"story_{nome}.mp4")
    rd = subprocess.Popen([FF, "-v", "error", "-i", src, "-filter_complex", gv, "-map", "[v]",
                           "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
    if frames is None:
        wr = subprocess.Popen([FF, "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r",
                               str(FPS), "-i", "-", "-t", f"{dur:.3f}", "-c:v", "libx264", "-b:v", "7000k",
                               "-maxrate", "9000k", "-bufsize", "14000k", "-preset", "medium", "-pix_fmt", "yuv420p",
                               "-movflags", "+faststart", vid], stdin=subprocess.PIPE)
    ims = []
    for i in range(int(dur * FPS)):
        raw = rd.stdout.read(W * H * 3)
        if len(raw) < W * H * 3:
            break
        t = i / FPS
        if frames is not None and not any(abs(t - f) < 0.5 / FPS for f in frames):
            continue
        img = Image.frombytes("RGB", (W, H), raw).convert("RGBA")
        k = max(j for j, f in enumerate(tl) if f[0] <= t)
        u = min(1.0, (t - tl[k][0]) / 0.25)
        c = caixas[k]
        s = 0.85 + 0.15 * u
        cc = c.resize((int(c.width * s), int(c.height * s)), Image.BICUBIC) if s < 1 else c.copy()
        cc.putalpha(cc.getchannel("A").point(lambda v: int(v * u)))
        yc = cfg.get("y", 450)
        img.alpha_composite(cc, ((W - cc.width) // 2, int(yc - cc.height / 2)))
        img.alpha_composite(logo, (W - logo.width - 36, 1680 if yc < 1000 else 60))
        if frames is None:
            wr.stdin.write(img.convert("RGB").tobytes())
        else:
            ims.append(img.convert("RGB"))
    rd.stdout.close()
    rd.wait()
    if frames is None:
        wr.stdin.close()
        wr.wait()
        print("ok", vid, round(dur, 1))
    else:
        sh = Image.new("RGB", (360 * len(ims), 640))
        for k, im in enumerate(ims):
            sh.paste(im.resize((360, 640)), (k * 360, 0))
        sh.save(os.path.join(OUT, f"frames_story_{nome}.jpg"), quality=85)


if __name__ == "__main__":
    a = sys.argv[1:]
    render(a[0], [float(x) for x in a[a.index("--frame") + 1:]] if "--frame" in a else None)
