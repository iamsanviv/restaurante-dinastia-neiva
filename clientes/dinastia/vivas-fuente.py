"""Saca del video las tomas reales de los tres más pedidos (sin rótulos ni personas en cuadro).
Uso: python3 vivas-fuente.py video.mp4"""
import cv2, sys, pathlib
# plato: (primer cuadro, último, x, y) — recorte 4:5 de 648x810
T = dict(paella=(738, 781, 0, 196), entrana=(482, 522, 40, 90), carpaccio=(175, 239, 40, 196)); N = 41
v = cv2.VideoCapture(sys.argv[1]); F = {}; i = 0
while True:
    ok, f = v.read(); i += 1
    if not ok: break
    if any(a <= i <= b for a, b, *_ in T.values()): F[i] = f
for n, (a, b, x, y) in T.items():
    d = pathlib.Path(__file__).parent / 'vivas' / n; d.mkdir(parents=True, exist_ok=True)
    for k in range(N): cv2.imwrite(str(d / f'{k:02d}.webp'), F[round(a + (b - a) * k / (N - 1))][y:y + 810, x:x + 648], [cv2.IMWRITE_WEBP_QUALITY, 74])
