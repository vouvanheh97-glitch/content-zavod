#!/usr/bin/env python3
"""Что готово и чего не хватает. Денег не тратит, ключи не показывает: python3 скрипты/proverit.py"""
import importlib.util, shutil, sys
from obshchee import KLYUCHI, KOREN, N, PERS, RABOTA

net = 0


def st(chto, est, delat=""):
    global net
    net += not est
    print(f"  {'есть ' if est else 'нет  '} {chto}" + ("" if est else f". {delat}"))


print("Программы:")
st("ffmpeg", shutil.which("ffmpeg"), "brew install ffmpeg")
st("node", shutil.which("node"), "brew install node")
venv = KOREN / ".venv/bin/python"
st("окружение .venv", venv.exists(), "bash скрипты/ustanovit.sh")
if sys.prefix != sys.base_prefix:
    for m, z in (("cv2", "проверка роликов"), ("faster_whisper", "расшифровка речи"), ("librosa", "проверка голоса"), ("ultralytics", "поиск чужого человека"), ("yt_dlp", "скачивание рилсов")):
        st(f"{m}, {z}", importlib.util.find_spec(m), "bash скрипты/ustanovit.sh")
st("Remotion для надписей", (KOREN / "remotion/node_modules/remotion").exists(), "bash скрипты/ustanovit.sh")

print("Ключи:")
st("fal, съёмка", (KLYUCHI / "fal").exists(), "zsh скрипты/klyuch.sh fal")
st("postiz, выкладка", (KLYUCHI / "postiz").exists(), "zsh скрипты/klyuch.sh postiz")

print("Настройки (настройки.json):")
for k, z in (("nisha", "ниша"), ("strana", "страна"), ("kto_govorit_da", "кто говорит «да»"), ("kanal", "канал с исходниками")):
    st(z, bool(N.get(k)), "спроси у человека и впиши")
st(f"персонажи: {', '.join(PERS) or 'ни одного'}", bool(PERS), "навык personazh")
for imya, p in PERS.items():
    d = RABOTA / "персонажи" / imya
    st(f"{imya}: карточка", (d / "карточка.md").exists(), "навык personazh")
    st(f"{imya}: фото", all((d / f).exists() for f in ("прямо.jpg", "рост.jpg")), f"работа/персонажи/{imya}/прямо.jpg и рост.jpg")
    st(f"{imya}: аккаунт в Postiz", bool(p.get("postiz")), "python3 скрипты/vykladka.py akkaunty")
print("Всё готово." if not net else f"Не хватает: {net}. Идём сверху вниз.")
