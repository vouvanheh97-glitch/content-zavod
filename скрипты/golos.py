#!/usr/bin/env python3
"""Проверка говорящего дубля: какие слова слышны, где паузы, как ходит голос.
  .venv/bin/python скрипты/golos.py <ролик.mp4 или wav> [<образец голоса.wav>]
Первый запуск скачивает модель whisper, около 500 МБ. Живо ли звучит, решает человек на слух."""
import os, subprocess, sys, tempfile, warnings
import numpy as np, librosa
from faster_whisper import WhisperModel
from obshchee import N

warnings.filterwarnings("ignore")
if len(sys.argv) < 2:
    sys.exit(__doc__)
model = WhisperModel("small", device="cpu", compute_type="int8", cpu_threads=4)


def razbor(p):
    with tempfile.TemporaryDirectory() as t:
        w = os.path.join(t, "g.wav")
        subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", "-i", p, "-vn", "-ac", "1", "-ar", "16000", w], check=True)
        seg, _ = model.transcribe(w, language=N["yazyk"] or None, beam_size=5, word_timestamps=True)
        slova = [x for s in seg for x in s.words]
        a = librosa.load(w, sr=16000)[0]
    f, v, _ = librosa.pyin(a, fmin=60, fmax=450, sr=16000, frame_length=1024, hop_length=160)
    g = 20 * np.log10(librosa.feature.rms(y=a, frame_length=400, hop_length=160)[0] + 1e-6)
    n = min(len(f), len(g))
    return slova, f[:n], v[:n] & (g[:n] > -38), g[:n]


slova, f, ok, g = razbor(sys.argv[1])
konec = 0.0
for w in slova:
    if w.start - konec > 0.3:
        print(f"      пауза {w.start - konec:.1f} с")
    i = slice(int(w.start * 100), max(int(w.end * 100), int(w.start * 100) + 1))
    t = f[i][ok[i]]
    ton = f"{np.median(t):.0f} Гц" if len(t) > 3 else "без тона"
    print(f"{w.start:5.2f}-{w.end:5.2f} {w.word.strip():18s} {ton:9s} громкость {g[i].max() if len(g[i]) else 0:4.0f} дБ" + ("  слышно плохо, проверь на слух" if w.probability < 0.6 else ""))
    konec = w.end
print("\nТекст:", "".join(w.word for w in slova).strip())
t = f[ok]
if len(t):
    lo, me, hi = np.percentile(t, [5, 50, 95])
    print(f"Голос: обычно {me:.0f} Гц, ходит от {lo:.0f} до {hi:.0f}, это {12 * np.log2(hi / lo):.0f} полутонов. У живого принятого дубля было 11.")
if len(sys.argv) > 2:
    _, f2, ok2, _ = razbor(sys.argv[2])
    me2 = np.median(f2[ok2])
    print(f"Образец: обычно {me2:.0f} Гц. Разница {12 * np.log2(np.median(t) / me2):+.1f} полутона.")
