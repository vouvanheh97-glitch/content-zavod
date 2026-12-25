#!/usr/bin/env python3
"""Собирает чистый ролик после Muse: 1080x1920 и звук. Кладёт в работа/копилка/чистые/<имя>.mp4.
  python3 скрипты/sobrat.py <ролик из Muse.mp4> <имя> --zvuk <исходник.mp4> [--s 0]   звук исходника, для ролика без речи
  python3 скрипты/sobrat.py <дубль.mp4> <имя> --svoy                                  звук, как снял Muse, для говорящего
--nemoi: ролик без звука, к любой из двух строк выше.
--s: с какой секунды исходника брать звук, если начало обрезали."""
import argparse, subprocess, sys
from obshchee import KOPILKA, dlina

a = argparse.ArgumentParser()
a.add_argument("rolik"); a.add_argument("imya"); a.add_argument("--zvuk"); a.add_argument("--s", default="0"); a.add_argument("--svoy", action="store_true"); a.add_argument("--nemoi", action="store_true")
a = a.parse_args()
if bool(a.zvuk) == a.svoy:
    sys.exit("Нужно одно из двух: --zvuk <исходник> или --svoy")
out = KOPILKA / "чистые" / f"{a.imya}.mp4"
out.parent.mkdir(parents=True, exist_ok=True)
if out.exists():
    sys.exit(f"{out} уже есть. Старый переименуй сам, скрипт его не трогает.")
if a.zvuk:
    n, i = dlina(a.rolik), dlina(a.zvuk)
    print(f"наш {n:.2f} с, исходник {i:.2f} с." + (" Длина разная, проверь, что звук попадает в движение." if abs(n - i) > 0.2 else ""))
z = ["-ss", a.s, "-i", a.zvuk] if a.zvuk else []
ist = a.zvuk or a.rolik
if not subprocess.check_output(["ffprobe", "-v", "error", "-select_streams", "a", "-show_entries", "stream=index", "-of", "csv=p=0", ist]).strip():
    if not a.nemoi:
        sys.exit(f"В {ist} нет звука. Ролик немой специально: добавь --nemoi")
subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", "-i", a.rolik, *z, "-map", "0:v:0", *([] if a.nemoi else ["-map", "1:a:0" if a.zvuk else "0:a:0"]),
                "-vf", "scale=1080:1920:force_original_aspect_ratio=increase:flags=lanczos,crop=1080:1920,setsar=1", "-c:v", "libx264", "-preset", "medium", "-crf", "17",
                "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-t", str(dlina(a.rolik)), "-movflags", "+faststart", str(out)], check=True)
print("готово", out)
