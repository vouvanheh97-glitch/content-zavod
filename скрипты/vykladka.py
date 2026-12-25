#!/usr/bin/env python3
"""Ролики в Instagram через Postiz по плану работа/слоты.json (собирает plan.py).
  python3 скрипты/vykladka.py                    показать, что уже стоит и что встанет, в Postiz ничего не уходит
  python3 скрипты/vykladka.py akkaunty           аккаунты в Postiz и их номера для настройки.json
  python3 скрипты/vykladka.py draft              черновики в календаре Postiz
  python3 скрипты/vykladka.py schedule           поставить на публикацию
  python3 скрипты/vykladka.py stories [--go]     то же видео в сторис через 5 минут после поста
Уточнить: --s 2027-01-11 --po 2027-01-15, --zamenit <ролик>: снять старый файл и поставить новый на то же время.
Берёт только места со статусом «готов». Метку ИИ ставит всегда. Что уже стоит, пишет в работа/postiz.json и второй раз не ставит.
draft, schedule и stories --go запускаем только после слова человека."""
import argparse, json, subprocess, sys, time, urllib.error, urllib.request, uuid
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo
from obshchee import KOPILKA, PERS, RABOTA, klyuch

API = "https://api.postiz.com/public/v1"
STORE = RABOTA / "postiz.json"
KESH = Path.home() / ".cache" / "content_zavod"


def call(method, path, body=None, files=None):
    headers, data = {"Authorization": klyuch("postiz")}, None
    if files:
        b = uuid.uuid4().hex
        name, raw, ctype = files
        data = f"--{b}\r\nContent-Disposition: form-data; name=\"file\"; filename=\"{name}\"\r\nContent-Type: {ctype}\r\n\r\n".encode() + raw + f"\r\n--{b}--\r\n".encode()
        headers["Content-Type"] = f"multipart/form-data; boundary={b}"
    elif body is not None:
        data = json.dumps(body, ensure_ascii=False).encode()
        headers["Content-Type"] = "application/json"
    try:
        with urllib.request.urlopen(urllib.request.Request(API + path, data=data, headers=headers, method=method), timeout=1800) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        raise SystemExit(f"Postiz {method} {path}: {e.code} {e.read().decode()[:400]}")


def upload(name, raw, ctype):
    """Повторяем только загрузку файла: повтор /posts поставил бы ролик два раза."""
    for n in range(3):
        try:
            return call("POST", "/upload", files=(name, raw, ctype))
        except (OSError, SystemExit) as err:
            print(f"загрузка {name} оборвалась, попытка {n + 1}: {err}", flush=True)
            time.sleep(5)


def legkiy(f):
    """До 20 МБ файл уходит как есть, тяжелее сжимаем: на больших Postiz обрывал загрузку. В копилке ничего не меняем."""
    raw = f.read_bytes()
    if len(raw) < 20_000_000:
        return raw
    KESH.mkdir(parents=True, exist_ok=True)
    out = KESH / f.name
    if not out.exists() or out.stat().st_mtime < f.stat().st_mtime:
        tmp = KESH / f"делаю-{f.name}"
        subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", "-i", str(f), "-c:v", "libx264", "-preset", "medium", "-crf", "24", "-maxrate", "5M", "-bufsize", "10M",
                        "-pix_fmt", "yuv420p", "-c:a", "copy", "-movflags", "+faststart", str(tmp)], check=True)
        tmp.replace(out)
    return min(raw, out.read_bytes(), key=len)


def foto_v_storis(f):
    """Фото 4:5 в кадр 9:16: само фото целиком, сверху и снизу оно же размытое."""
    KESH.mkdir(parents=True, exist_ok=True)
    out = KESH / f"{f.stem}-сторис.jpg"
    subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", "-i", str(f), "-filter_complex",
                    "[0]scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,boxblur=40:3[b];[0]scale=1080:-2[p];[b][p]overlay=0:(H-h)/2",
                    "-frames:v", "1", "-q:v", "3", str(out)], check=True)
    return out


def postavit(tip, at, kto, tekst, media, vid):
    for_ig = {"__type": "instagram-standalone", "post_type": vid, "is_trial_reel": False, "made_with_ai": True, "collaborators": []}
    res = call("POST", "/posts", {"type": tip, "date": at.astimezone(ZoneInfo("UTC")).strftime("%Y-%m-%dT%H:%M:%S.000Z"), "shortLink": False, "tags": [],
                                  "posts": [{"integration": {"id": PERS[kto]["postiz"]}, "value": [{"content": tekst, "image": [{"id": media["id"], "path": media["path"]}]}], "settings": for_ig}]})
    time.sleep(2)
    return [r.get("postId") or r.get("id") for r in (res if isinstance(res, list) else [res])]


def chitat():
    return json.loads(STORE.read_text(encoding="utf-8")) if STORE.exists() else {}


def zapisat(key, rec):
    s = chitat()
    s[key] = rec
    STORE.write_text(json.dumps(s, ensure_ascii=False, indent=2), encoding="utf-8")


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("chto", nargs="?", default="", choices=["", "akkaunty", "draft", "schedule", "stories"])
    p.add_argument("--s", default="0"); p.add_argument("--po", default="9"); p.add_argument("--zamenit"); p.add_argument("--go", action="store_true")
    a = p.parse_args()
    if a.chto == "akkaunty":
        for i in call("GET", "/integrations"):
            print(i.get("id"), i.get("identifier"), i.get("name"), i.get("profile") or "")
        return
    if not (RABOTA / "слоты.json").exists():
        sys.exit("Нет плана. Сначала python3 скрипты/plan.py")
    slots = [s for s in json.loads((RABOTA / "слоты.json").read_text(encoding="utf-8")) if a.s <= s["data"] <= a.po or s["data"].startswith(a.po)]
    if not a.chto:
        bez = sorted({s["kto"] for s in slots if s["status"] == "ok" and not PERS[s["kto"]].get("postiz")})
        if bez:
            print("Сначала подключи Postiz, пустое поле postiz у:", ", ".join(bez))
    for s in slots:
        key = f"{s['data']}-{s['kto']}" + (f"-{s['chast']}" if s["chast"] else "")
        at = datetime.fromisoformat(f"{s['data']}T{s['vremya']}").replace(tzinfo=ZoneInfo(s["poyas"]))
        tag = f"{s['den']} {s['data']} {s['vremya']} {s['kto']:10} {s['rolik'] or 'пусто'}"
        rec = chitat().get(key, {})
        if a.chto == "stories":
            st = chitat().get(key + "-сторис", {})
            at += timedelta(minutes=5)
            if rec.get("mode") != "schedule" or at <= datetime.now(at.tzinfo):
                continue
            if st.get("src") == rec["media"]["id"] and st.get("at") == at.isoformat():
                print("стоит   ", tag)
                continue
            if not a.go:
                print("встанет в сторис", tag)
                continue
            media = rec["media"]
            if s["vid"] == "foto":
                media = upload("story.jpg", foto_v_storis(RABOTA / s["rolik"]).read_bytes(), "image/jpeg")
                if not media:
                    print("НЕ ВСТАЛ", tag, flush=True)
                    continue
            for pid in st.get("ids", []):
                call("DELETE", f"/posts/{pid}")
            zapisat(key + "-сторис", {"rolik": s["rolik"], "at": at.isoformat(), "mode": "story", "ids": postavit("schedule", at, s["kto"], "", media, "story"), "src": rec["media"]["id"]})
            print("сторис  ", tag, flush=True)
            continue
        if a.zamenit and s["rolik"] != a.zamenit:
            continue
        if s["status"] != "ok":
            print("пропуск ", tag, "не готов")
            continue
        if not a.chto:
            if rec.get("rolik") == s["rolik"] and rec.get("at") == at.isoformat():
                print("стоит   " if rec.get("mode") == "schedule" else "черновик", tag)
                continue
            if rec:
                print("поменяется, сейчас там", rec.get("rolik"))
            print("встанет ", tag, "| метка ИИ: да |", s["podpis"] or "БЕЗ ПОДПИСИ")
            continue
        if not PERS[s["kto"]].get("postiz"):
            sys.exit(f"У {s['kto']} пустое поле postiz. Номер покажет: python3 скрипты/vykladka.py akkaunty")
        if at <= datetime.now(at.tzinfo):
            print("пропуск ", tag, "время прошло")
            continue
        if not a.zamenit and rec.get("mode") == a.chto and rec.get("rolik") == s["rolik"] and rec.get("at") == at.isoformat():
            print("стоит   ", tag)
            continue
        foto = s["vid"] == "foto"
        f = RABOTA / s["rolik"] if foto else KOPILKA / f"{s['rolik']}.mp4"
        uzhe = {r["rolik"]: r["media"] for r in chitat().values() if r.get("media")}
        media = (not a.zamenit and uzhe.get(s["rolik"])) or upload(f.name, f.read_bytes() if foto else legkiy(f), "image/jpeg" if foto else "video/mp4")
        if not media:
            print("НЕ ВСТАЛ", tag, "файл не загрузился за 3 попытки", flush=True)
            continue
        for pid in rec.get("ids", []):
            call("DELETE", f"/posts/{pid}")
        ids = postavit(a.chto, at, s["kto"], s["podpis"], media, "post")
        zapisat(key, {"rolik": s["rolik"], "at": at.isoformat(), "mode": a.chto, "ids": ids, "media": {"id": media["id"], "path": media["path"]}})
        print(f"{a.chto:8}", tag, flush=True)


if __name__ == "__main__":
    main()
