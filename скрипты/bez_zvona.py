#!/usr/bin/env python3
"""Убирает звон из голоса в готовом ролике Muse и кладёт в паузы тихий шум комнаты. Картинку не трогает.
  .venv/bin/python скрипты/bez_zvona.py ролик.mp4 вышло.mp4 [--sila 1.0] [--shum -52]
Звон ищем сам: узкие пики 1,5-8 кГц глушим только в те моменты, когда они торчат, верх после 3 кГц опускаем полкой."""
import argparse, os, subprocess, tempfile
import numpy as np, librosa, soundfile as sf
from scipy.ndimage import median_filter, gaussian_filter
a = argparse.ArgumentParser(); a.add_argument("vhod"); a.add_argument("vyhod"); a.add_argument("--sila", type=float, default=1.0); a.add_argument("--shum", type=float, default=-52); a = a.parse_args()
R, N, H = 48000, 2048, 512
raw = subprocess.run(["ffmpeg", "-v", "error", "-i", a.vhod, "-vn", "-ac", "1", "-ar", str(R), "-f", "f32le", "-"], capture_output=True, check=True).stdout
x = np.frombuffer(raw, np.float32).copy(); X = librosa.stft(x, n_fft=N, hop_length=H); f = librosa.fft_frequencies(sr=R, n_fft=N); M = np.abs(X); db = 20 * np.log10(M + 1e-7)
# 1. верх опускаем только до уровня живой записи на телефон, глуше не делаем: одинаковый срез для всех делает голос глухим
GR = [(2000, 3000, -20), (3000, 4000, -27), (4000, 5500, -27), (5500, 8000, -36), (8000, 12000, -46)]
en = (M ** 2).sum(0); L = (M[:, en > np.percentile(en, 55)] ** 2).mean(1); ref = L[(f > 250) & (f < 1000)].mean()
srez = [min(0, max(-12, c - 10 * np.log10(L[(f >= l) & (f < h)].mean() / ref))) for l, h, c in GR]; print("срезал по полосам, дБ:", [round(float(s), 1) for s in srez])
polka = np.interp(f, [0, 60, 90, 1700] + [(l * h) ** .5 for l, h, _ in GR] + [24000], [-12, -6, 0, 0] + srez + [srez[-1]]) * a.sila
# 2. торчащие пики: сравниваем с соседними частотами, лишнее выше 5 дБ прижимаем
fon = median_filter(db, size=(41, 1)); lish = np.clip(db - fon - 7, 0, 9) * ((f > 2200) & (f < 8000))[:, None]; lish = gaussian_filter(lish, (0.7, 1.2))
# 3. громкие моменты: когда 2,5-6 кГц вылезает против 300-1500 Гц, прижимаем ещё
v = 10 * np.log10((M[(f > 2500) & (f < 6000)] ** 2).mean(0) + 1e-12); n = 10 * np.log10((M[(f > 300) & (f < 1500)] ** 2).mean(0) + 1e-12)
rech = n > np.percentile(n, 40); obych = np.median((v - n)[rech]); vyl = gaussian_filter(np.clip(v - n - obych - 3, 0, 8) * rech, 2)
pol = np.exp(-(np.log2(np.maximum(f, 1) / 4000) / 0.8) ** 2)[:, None]
Y = X * 10 ** ((polka[:, None] - a.sila * lish - a.sila * 0.6 * vyl * pol) / 20); y = librosa.istft(Y, hop_length=H, length=len(x))
# 4. ровный глухой шум комнаты, чтобы пауза не была пустой. Эхо не добавляем: от него голос гулкий
rng = np.random.default_rng(7); W = np.fft.rfft(rng.standard_normal(len(y))); ff = np.fft.rfftfreq(len(y), 1 / R); W *= 1 / (1 + (ff / 350) ** 1.1); W[ff < 60] = 0
w = np.fft.irfft(W, len(y)); y += w / np.sqrt((w ** 2).mean()) * 10 ** (a.shum / 20)
y *= np.sqrt((x ** 2).mean() / (y ** 2).mean()); y *= min(1, .97 / np.abs(y).max())
with tempfile.TemporaryDirectory() as t:
    p = os.path.join(t, "a.wav"); sf.write(p, y, R)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", a.vhod, "-i", p, "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest", a.vyhod], check=True)
print("готово", a.vyhod)
