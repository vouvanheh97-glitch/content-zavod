#!/usr/bin/env python3
"""Новые рилсы из твоего открытого Telegram-канала. Читает веб-версию t.me/s, вход не нужен.
  .venv/bin/python скрипты/kanal.py            новые посты в работа/рилсы/канал.json
  .venv/bin/python скрипты/kanal.py --skachat  то же и скачать рилсы в работа/рилсы/
  .venv/bin/python скрипты/kanal.py --ssylka <ссылка>  скачать один рилс без канала
Под ссылкой можно подписать имя персонажа и слово «голос», если блогер в ролике должен говорить."""
import html, json, re, subprocess, sys, urllib.request
from obshchee import KOREN, N, PERS, RABOTA

D = RABOTA / "рилсы"
BAZA = D / "канал.json"


def stranica(kanal, before=None):
    url = f"https://t.me/s/{kanal}" + (f"?before={before}" if before else "")
    return urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"}), timeout=30).read().decode()


def posty(s):
    for m in re.finditer(r'data-post="[^"/]+/(\d+)".*?(?=data-post="|\Z)', s, re.S):
        t = re.search(r'tgme_widget_message_text[^>]*>(.*?)</div>', m.group(0), re.S)
        txt = html.unescape(re.sub(r"<br/?>", "\n", re.sub(r"<(?!br)[^>]+>", "", t.group(1)))) if t else ""
        yield int(m.group(1)), txt


def razobrat(txt):
    ssylki = re.findall(r"https?://(?:www\.)?(?:instagram\.com/reels?/[\w-]+|tiktok\.com/\S+|youtube\.com/shorts/[\w-]+)", txt)
    ost = re.sub(r"https?://\S+", "", txt).strip()
    return ssylki, ost, [k for k in PERS if k.lower() in ost.lower()], "голос" in ost.lower()


def skachat(url):
    r = subprocess.run([str(KOREN / ".venv/bin/python"), "-m", "yt_dlp", "-q", "-f", "bv*+ba/b", "--merge-output-format", "mp4", "-o", str(D / "%(id)s.%(ext)s"), "--", url])
    print("скачал" if r.returncode == 0 else "не скачался, попроси файл у человека:", url)


def main():
    D.mkdir(parents=True, exist_ok=True)
    if "--ssylka" in sys.argv:
        return skachat(sys.argv[sys.argv.index("--ssylka") + 1])
    kanal = N["kanal"].rstrip("/").split("/")[-1].lstrip("@")
    if not kanal:
        sys.exit("В настройки.json пустое поле kanal. Канал должен быть открытым.")
    baza = json.loads(BAZA.read_text(encoding="utf-8")) if BAZA.exists() else {"posty": {}}
    vse, before = {}, None
    while True:
        p = dict(posty(stranica(kanal, before)))
        if not p or min(p) == before:
            break
        vse.update(p)
        before = min(p)
        if before <= 2:
            break
    novye = []
    for n in sorted(vse):
        ssylki, ost, kto, golos = razobrat(vse[n])
        if ssylki and str(n) not in baza["posty"]:
            z = {"ssylka": ssylki[0].split("?")[0], "podpis": ost, "kto": kto, "golos": golos, "status": "новый"}
            baza["posty"][str(n)] = z
            novye.append((n, z))
    BAZA.write_text(json.dumps(baza, ensure_ascii=False, indent=1), encoding="utf-8")
    for n, z in novye:
        print(n, z["ssylka"], "|", z["podpis"].replace("\n", " / ") or "без подписи", "|", ", ".join(z["kto"]) or "персонаж не указан", "| с голосом" if z["golos"] else "")
    print("новых:", len(novye), "всего:", len(baza["posty"]))
    if "--skachat" in sys.argv:
        for n, z in novye:
            skachat(z["ssylka"])


if __name__ == "__main__":
    main()
