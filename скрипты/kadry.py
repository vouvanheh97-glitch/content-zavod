#!/usr/bin/env python3
"""Лист кадров, чтобы смотреть глазами. Сверху оригинал, под ним наш ролик, секунды печатает рядом.
  python3 скрипты/kadry.py <наш.mp4> [--orig <исходник.mp4>] [--v_sekundu 3] [--s 0 --po 5]
Листы ложатся рядом с роликом: <ролик>-кадры-1.jpg и дальше. Начало, стыки и быстрые движения смотри с --v_sekundu 10."""
import argparse, math, subprocess
from pathlib import Path
from obshchee import dlina

a = argparse.ArgumentParser()
a.add_argument("rolik"); a.add_argument("--orig"); a.add_argument("--v_sekundu", type=float, default=3); a.add_argument("--s", type=float, default=0); a.add_argument("--po", type=float)
a = a.parse_args()
KOL = 8
po = min(a.po or 1e9, dlina(a.rolik))
ryadov = 2 if a.orig else 4
na_liste = KOL * ryadov
vsego = max(1, math.ceil((po - a.s) * a.v_sekundu))
f = f"fps={a.v_sekundu},scale=240:426:force_original_aspect_ratio=decrease,pad=240:426:-1:-1"
if a.orig:
    cep = f"[0:v]{f},drawbox=0:0:iw:6:color=red:t=fill[a];[1:v]{f}[b];[a][b]vstack,tile={KOL}x{ryadov}[o]"
else:
    cep = f"[0:v]{f},tile={KOL}x{ryadov}[o]"
vhod = [x for v in ([a.orig] if a.orig else []) + [a.rolik] for x in ("-ss", str(a.s), "-t", str(po - a.s), "-i", v)]
nach = str(Path(a.rolik).with_suffix("")) + "-кадры-"
for p in Path(a.rolik).parent.glob(Path(nach).name + "*.jpg"):
    p.unlink()
subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", *vhod, "-filter_complex", cep, "-map", "[o]", "-q:v", "4", nach + "%d.jpg"], check=True)
for i in range(math.ceil(vsego / na_liste)):
    t = a.s + i * na_liste / a.v_sekundu
    print(f"{nach}{i + 1}.jpg: с {t:.1f} с, в ряду {KOL} кадров по {1 / a.v_sekundu:.2f} с" + (", красная полоса у оригинала" if a.orig else ""))
