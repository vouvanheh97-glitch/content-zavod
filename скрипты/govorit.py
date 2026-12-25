#!/usr/bin/env python3
"""Ролик, где персонаж говорит: лицо, губы и голос за один запуск. Muse Video 2 на fal.ai.
  python3 скрипты/govorit.py <папка>            проверка и цена, без трат
  python3 скрипты/govorit.py <папка> --pusk     снять, это платно
  python3 скрипты/govorit.py <папка> --zabrat   забрать уже запущенный, без новой траты
В папке muse.txt с промптом и muse.json: {"kadry": ["лицо.jpg", "комната.png"], "golosa": [], "sekund": 15, "format": "9:16"}.
Пути от папки ролика. Снимаем с нуля по фото. Поле "video" ставим, только если переделываем готовый ролик: цена вдвое выше."""
import json, re, sys
from pathlib import Path
from obshchee import OCHERED, cena_sekundy, cena_strokoy, zalit, zapisat_tratu, zapros, zhdat

EP = "meta/muse-video-2/"


def main():
    a = [x for x in sys.argv[1:] if not x.startswith("--")]
    if len(a) != 1:
        sys.exit(__doc__)
    d = Path(a[0])
    z = json.loads((d / "muse.json").read_text(encoding="utf-8"))
    prompt = (d / "muse.txt").read_text(encoding="utf-8").strip()
    if "{{" in prompt:
        sys.exit("В промпте остались незаполненные поля: " + ", ".join(sorted(set(re.findall(r"\{\{.*?\}\}", prompt)))))
    kadry, golosa = [d / p for p in z["kadry"]], [d / p for p in z["golosa"]]
    video = [d / z["video"]] if z.get("video") else []
    for p in kadry + golosa + video:
        if not p.exists():
            sys.exit(f"нет файла {p}")
    if not 4 <= z["sekund"] <= 30:
        sys.exit("sekund: от 4 до 30")
    for vid, spisok in (("Image", kadry), ("Audio", golosa), ("Video", video)):
        est = {int(x) for x in re.findall(rf"@{vid}(\d+)", prompt)}
        if est != set(range(1, len(spisok) + 1)):
            sys.exit(f"@{vid}: в промпте {sorted(est) or 'нет'}, файлов {len(spisok)}")
    cena = z["sekund"] * (2 if video else 1) * cena_sekundy()
    zh = d / "muse-zapusk.json"
    if "--pusk" in sys.argv:
        if zh.exists():
            sys.exit("Запуск уже был. Забрать: --zabrat. Для нового дубля сделай новую папку.")
        q = {"prompt": prompt, "duration": z["sekund"], "resolution": "720p", "aspect_ratio": z["format"],
             "reference_image_urls": [zalit(p) for p in kadry]}
        if golosa:
            q["reference_audio_urls"] = [zalit(p) for p in golosa]
        if video:
            q["video_urls"] = [zalit(p) for p in video]
        o = zapros(OCHERED + EP + ("video-to-video" if video else "reference-to-video"), q, 300)
        zh.write_text(json.dumps(o, indent=1))
        zapisat_tratu(f"говорящий {d.name}", cena)
        print("запущен", o["request_id"], flush=True)
    elif "--zabrat" not in sys.argv:
        print(f"{z['sekund']} с, кадров {len(kadry)}, голосов {len(golosa)}, видео {len(video)}. {cena_strokoy(z['sekund'] * (2 if video else 1))}. Не запускал.")
        return
    if not zh.exists():
        sys.exit("Журнала нет, забирать нечего.")
    zhdat(zh, d / "дубль.mp4")


if __name__ == "__main__":
    main()
