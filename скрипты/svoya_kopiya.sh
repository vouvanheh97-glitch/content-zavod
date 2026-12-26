#!/bin/bash
# Проверяет, что папка твоя, а не общий репозиторий завода. Ничего не удаляет и на GitHub не отправляет.
#   bash скрипты/svoya_kopiya.sh
cd "$(dirname "$0")/.."
OBSHCHIY="vouvanheh97-glitch/content-zavod"
[ -e .git ] || { git init -q -b main && echo "Завёл историю правок в этой папке."; }
ADRES="$(git remote get-url origin 2>/dev/null)"
case "$ADRES" in
  "") echo "Своя копия, только на этом компьютере." ;;
  *"$OBSHCHIY"|*"$OBSHCHIY".git)
    KTO="$(gh api user -q .login 2>/dev/null)"
    if [ "$KTO" = "${OBSHCHIY%%/*}" ]; then
      echo "Это общий репозиторий, и ты его владелец. Не трогаю."
    else
      git remote remove origin
      echo "Папка была связана с общим репозиторием. Отвязал: теперь это твоя копия на этом компьютере."
    fi ;;
  *) echo "Своя копия: $ADRES" ;;
esac
