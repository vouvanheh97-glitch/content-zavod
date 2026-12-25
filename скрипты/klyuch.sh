#!/bin/zsh
# Кладёт ключ в ~/.content_zavod/. Ключ на экране не виден и в чат не попадает.
#   zsh скрипты/klyuch.sh fal
#   zsh скрипты/klyuch.sh postiz
case $1 in
  fal) otkuda="fal.ai, раздел API Keys";;
  postiz) otkuda="Postiz, Settings, Developers, Public API";;
  *) echo "Какой ключ? zsh скрипты/klyuch.sh fal   или   zsh скрипты/klyuch.sh postiz"; exit 1;;
esac
read -rs "k?Вставь ключ ($otkuda) и нажми Enter: "; echo
k="${k//[[:space:]]/}"
[[ -z $k ]] && { echo "Пусто, ничего не сохранил."; exit 1; }
if [[ $1 == fal ]]; then
  # Чужой ключ получает 401. С верным приходит другой ответ: такого запуска нет.
  code=$(print -r -- "header = \"Authorization: Key $k\"" | curl -s -m 25 -o /dev/null -w "%{http_code}" -K - "https://queue.fal.run/meta/muse-video-2/requests/00000000-0000-0000-0000-000000000000/status")
  [[ $code == 401 || $code == 403 ]] && plohoy=1
else
  code=$(print -r -- "header = \"Authorization: $k\"" | curl -s -m 25 -o /dev/null -w "%{http_code}" -K - https://api.postiz.com/public/v1/integrations)
  [[ $code != 200 ]] && plohoy=1
fi
if [[ $code == 000 || $code == 5* ]]; then echo "Нет ответа от сервиса (код $code), ключ не сохранил. Запусти ещё раз."
elif [[ -n $plohoy ]]; then echo "Ключ не подошёл (код $code). Скопируй его ещё раз и запусти снова."
else mkdir -p ~/.content_zavod; (umask 077; print -r -- "$k" > ~/.content_zavod/$1); echo "Готово, ключ сохранён. Напиши в чат «положил»."; fi
unset k
