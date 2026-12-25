#!/usr/bin/env python3
"""Проверка ролика замены: чужой человек ни на одном кадре, частота кадров, повторы.
  .venv/bin/python скрипты/proverka.py оригинал.mp4 наш.mp4 [сдвиг_с]
сдвиг: с какой секунды оригинала начинается наш ролик, если начало обрезали.
1. Чужой человек: кадр у нас совпадает с оригиналом, а в оригинале YOLO видит человека.
2. Частота кадров как в оригинале (до 30), без повторов.
Первый запуск скачивает модель yolo11n.pt, около 5 МБ.
Швы и рывки скрипт не видит, их смотрим глазами: скрипты/kadry.py.
Печатает ИТОГ: ок или список замечаний с секундами."""
import os, sys, cv2, numpy as np
from ultralytics import YOLO
src, our = sys.argv[1:3]; off = float(sys.argv[3]) if len(sys.argv) > 3 else 0.0
def frames(p, start=0.0):
    c = cv2.VideoCapture(p); fps = c.get(5); c.set(0, start * 1000); F = []
    while True:
        ok, f = c.read()
        if not ok: break
        F.append(f)
    return F, fps
A, fa = frames(src, off); B, fb = frames(our)
n = min(len(B), int(round(len(A) * fb / fa)) if fa else len(A))
idx = lambda i: min(len(A) - 1, int(round(i * fa / fb)))
bad = []
if abs(fb - min(fa, 30)) > 0.5 and fb < 29: bad.append(f"частота {fb:.0f} к/с, в оригинале {fa:.0f}")
g = lambda f: cv2.resize(cv2.cvtColor(f, cv2.COLOR_BGR2GRAY), (360, 640)).astype(np.float32)
GA = [g(A[idx(i)]) for i in range(n)]; GB = [g(B[i]) for i in range(n)]
K = np.ones((15, 15), np.uint8)
# место персонажа: где наш кадр отличается от оригинала
MK = [cv2.dilate((np.abs(GA[i] - GB[i]) > 25).astype(np.uint8), K) > 0 for i in range(n)]
da, db = np.zeros(n), np.zeros(n)
for i in range(1, n):
    M = MK[i] | MK[i - 1]
    if M.sum() < 500: continue
    da[i] = np.abs(GA[i] - GA[i - 1])[M].mean(); db[i] = np.abs(GB[i] - GB[i - 1])[M].mean()
dup = (np.abs(np.diff(np.array(GB), axis=0)).mean(axis=(1, 2)) < 0.15) & (np.abs(np.diff(np.array(GA), axis=0)).mean(axis=(1, 2)) > 1.0)
if dup.mean() > 0.05: bad.append(f"повторы кадров: {dup.mean():.0%} кадров стоят, а в оригинале движение")
m = YOLO(os.path.join(os.path.dirname(os.path.abspath(__file__)), "yolo11n.pt"))
for i in range(0, n, 3):  # чужой человек: кадр у нас почти как в оригинале, а в оригинале есть человек
    same = np.abs(GA[i] - GB[i]).mean() < 2.5
    if same and len(m(A[idx(i)], classes=[0], conf=0.4, verbose=False)[0].boxes):
        bad.append(f"{i / fb:.2f} с: в кадре человек из оригинала")
print("ИТОГ:", "ок" if not bad else f"{len(bad)} замечаний"); [print(" ", b) for b in bad[:30]]
