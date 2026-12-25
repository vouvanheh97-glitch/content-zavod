#!/bin/bash
# Ставит всё, что нужно скриптам: Python-библиотеки в .venv и Remotion. Около 2 ГБ, минут десять.
#   bash скрипты/ustanovit.sh
set -e
cd "$(dirname "$0")/.."
for p in ffmpeg node; do command -v $p >/dev/null || { echo "Нет $p. Поставь: brew install $p"; NET=1; }; done
[ -n "$NET" ] && exit 1
PY="$(command -v python3.11 || command -v python3.12 || command -v python3.13 || command -v python3)"
echo "Python: $($PY --version)"
[ -x .venv/bin/python ] || "$PY" -m venv .venv
.venv/bin/pip install -q --upgrade pip
.venv/bin/pip install -q -r скрипты/requirements.txt
(cd remotion && npm ci --silent)
mkdir -p работа/{персонажи,рилсы,замена,разговорные,фото,надписи,копилка/чистые}
[ -f работа/копилка/список.md ] || cp шаблоны/список.md работа/копилка/список.md
[ -f работа/план.json ] || cp шаблоны/план.json работа/план.json
[ -f работа/фото/задания.json ] || cp шаблоны/задания-фото.json работа/фото/задания.json
.venv/bin/python скрипты/proverit.py
