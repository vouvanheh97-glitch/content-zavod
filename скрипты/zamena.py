#!/usr/bin/env python3
"""Ролик без речи: меняет человека и место в рилсе. Muse Video 2 на fal.ai, video-to-video.
  python3 скрипты/zamena.py <исходник.mp4> <прямо.jpg,рост.jpg> <промпт.txt> <выход.mp4>            проверка и цена, без трат
  python3 скрипты/zamena.py ... --pusk      снять, это платно
  python3 скрипты/zamena.py ... --zabrat    забрать уже запущенный, без новой траты
Фото через запятую, в промпте они @Image1, @Image2 и дальше, исходник это @Video1.
Журнал лежит рядом с выходом: <выход>.zapusk.json. Пока он есть, второй раз не снимаем."""
import json, os, re, sys
from pathlib import Path
from obshchee import OCHERED, cena_sekundy, cena_strokoy, dlina, zalit, zapisat_tratu, zapros, zhdat

EP = "meta/muse-video-2/video-to-video"


def main():
    a = [x for x in sys.argv[1:] if not x.startswith("--")]
    if len(a) != 4:
        sys.exit(__doc__)
    vid, foto, ptxt, out = a[0], a[1].split(","), a[2], a[3]
    for p in [vid, ptxt] + foto:
        if not os.path.exists(p):
            sys.exit("нет файла " + p)
    prompt = Path(ptxt).read_text(encoding="utf-8").strip()
    if "{{" in prompt:
        sys.exit("В промпте остались незаполненные поля: " + ", ".join(sorted(set(re.findall(r"\{\{.*?\}\}", prompt)))))
    for m in ["@Video1"] + [f"@Image{i + 1}" for i in range(len(foto))]:
        if m not in prompt:
            sys.exit(f"в промпте нет {m}")
    if f"@Image{len(foto) + 1}" in prompt:
        sys.exit(f"в промпте есть @Image{len(foto) + 1}, а такого фото не дали")
    d = dlina(vid)
    if d > 30.4:
        sys.exit(f"Исходник {d:.0f} с. Muse снимает до 30, порежь на куски от 4 секунд.")
    s = max(4, round(d))
    cena = 2 * s * cena_sekundy()
    zh = Path(out + ".zapusk.json")
    if "--zabrat" in sys.argv:
        return zhdat(zh, out) if zh.exists() else sys.exit("Журнала нет, забирать нечего.")
    if "--pusk" not in sys.argv:
        print(f"{d:.1f} с, фото {len(foto)}. {cena_strokoy(2 * s)}. Платим за секунды входа и выхода. Не запускал.")
        return
    if zh.exists():
        sys.exit("Запуск уже был. Забрать: --zabrat. Для нового дубля дай другое имя выхода.")
    o = zapros(OCHERED + EP, {"prompt": prompt, "video_urls": [zalit(vid)], "reference_image_urls": [zalit(f) for f in foto],
                              "duration": s, "aspect_ratio": "9:16"}, 300)
    zh.write_text(json.dumps(o, indent=1))
    zapisat_tratu(f"замена {Path(out).stem}", cena)
    print("запущен", o["request_id"], flush=True)
    zhdat(zh, out)


if __name__ == "__main__":
    main()
