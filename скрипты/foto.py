#!/usr/bin/env python3
"""Фото персонажа, предмета или фото-поста через fal, Nano Banana Pro.
  python3 скрипты/foto.py <имя>          показать, что уйдёт, без трат
  python3 скрипты/foto.py <имя> --pusk   сделать фото, это платно, около $0,15
Задания в работа/фото/задания.json: {"имя": {"opora": ["персонажи/Имя/прямо.jpg"], "prompt": "...", "format": "4:5"}}.
opora это фото, от которых отталкиваемся, пути от папки работа/. Без них картинка делается по тексту. Готовое ложится в работа/фото/<имя>.jpg."""
import base64, json, mimetypes, sys, urllib.request
from obshchee import RABOTA, zapisat_tratu, zapros

EP = "https://fal.run/fal-ai/nano-banana-pro"


def uri(p):
    return f"data:{mimetypes.guess_type(p.name)[0]};base64," + base64.b64encode(p.read_bytes()).decode()


def main():
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    imya, D = sys.argv[1], RABOTA / "фото"
    vse = json.loads((D / "задания.json").read_text(encoding="utf-8"))
    if imya not in vse:
        sys.exit(f"В работа/фото/задания.json нет «{imya}». Есть: {', '.join(vse)}")
    z = vse[imya]
    opora = [RABOTA / p for p in z.get("opora", [])]
    if "{{" in z["prompt"]:
        sys.exit("В промпте остались незаполненные поля {{...}}")
    out = D / f"{imya}.jpg"
    if "--pusk" not in sys.argv:
        for p in opora:
            if not p.exists():
                print(f"Опоры ещё нет: {p}")
        print(f"{imya}\nопора: {z.get('opora', [])}\n{z['prompt']}\nНе запускал. Цена около $0,15.")
        return
    for p in opora:
        if not p.exists():
            sys.exit(f"нет файла {p}")
    if out.exists():
        sys.exit(f"{out.name} уже есть. Для нового дубля переименуй старый.")
    d = {"prompt": z["prompt"], "num_images": 1, "aspect_ratio": z.get("format", "4:5"), "resolution": "2K", "output_format": "jpeg"}
    if opora:
        d["image_urls"] = [uri(p) for p in opora]
    o = zapros(EP + ("/edit" if opora else ""), d, 300)
    zapisat_tratu(f"фото {imya}", 0.15)
    urllib.request.urlretrieve(o["images"][0]["url"], out)
    print("готово", out)


if __name__ == "__main__":
    main()
