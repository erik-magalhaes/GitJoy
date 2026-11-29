"""Filtro de pele (29/nov/2026, pedido dela: "disfarçar a alergia na mão").
Só mexe onde é pele (faixa de Cr/Cb da pele no YCrCb, máscara suavizada): as manchas vermelhas são Cr acima da média
da pele em volta → puxa o Cr de volta para essa média local (manchas somem, cor da mão fica) + tira um pouco do
vermelho geral + alisa de leve a textura (bilateral). Peças vermelhas saturadas (Cr > 178) e o resto ficam intactos."""
import cv2
import numpy as np


def filtra(bgr):
    ycc = cv2.cvtColor(bgr, cv2.COLOR_BGR2YCrCb).astype(np.float32)
    Y, Cr, Cb = ycc[..., 0], ycc[..., 1], ycc[..., 2]
    pele = ((Cr > 136) & (Cr < 178) & (Cb > 82) & (Cb < 128) & (Y > 55)).astype(np.float32)
    pele = cv2.morphologyEx(pele, cv2.MORPH_OPEN, np.ones((5, 5), np.uint8))
    m = cv2.GaussianBlur(pele, (0, 0), 3)
    # média local do Cr só sobre a pele (convolução normalizada)
    num = cv2.GaussianBlur(Cr * pele, (0, 0), 18)
    den = cv2.GaussianBlur(pele, (0, 0), 18) + 1e-3
    base = num / den
    excesso = np.clip(Cr - base - 1.0, 0, None)
    cr2 = Cr - excesso * 0.9                       # manchas → média da pele em volta
    cr2 = cr2 - np.clip(cr2 - 141, 0, None) * 0.3   # um pouco menos vermelha no geral
    # pintinhas escuras: Y abaixo da média local (pequena) da pele → sobe de volta
    ybase = cv2.GaussianBlur(Y * pele, (0, 0), 5) / (cv2.GaussianBlur(pele, (0, 0), 5) + 1e-3)
    falta = np.clip(ybase - Y - 2.0, 0, 18)
    y1 = Y + falta * 0.75 * (excesso > 0.5).astype(np.float32) + falta * 0.35
    lisa = cv2.bilateralFilter(np.clip(y1, 0, 255).astype(np.uint8), 9, 22, 7).astype(np.float32)
    y2 = y1 * 0.35 + lisa * 0.65
    ycc[..., 1] = Cr * (1 - m) + cr2 * m
    ycc[..., 0] = Y * (1 - m) + y2 * m
    return cv2.cvtColor(np.clip(ycc, 0, 255).astype(np.uint8), cv2.COLOR_YCrCb2BGR)


if __name__ == "__main__":
    import sys
    for f in sys.argv[1:]:
        im = cv2.imread(f)
        cv2.imwrite(f.replace(".png", "_pele.png"), filtra(im))
