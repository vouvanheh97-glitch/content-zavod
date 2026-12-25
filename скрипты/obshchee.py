"""Общее для скриптов завода: настройки, папки, ключи, fal. Сам ничего не запускает."""
import datetime, json, mimetypes, os, subprocess, sys, time, urllib.error, urllib.request
from pathlib import Path

KOREN = Path(__file__).resolve().parent.parent
RABOTA = KOREN / "работа"
KOPILKA = RABOTA / "копилка"
KLYUCHI = Path.home() / ".content_zavod"
OCHERED = "https://queue.fal.run/"
N = json.loads((KOREN / "настройки.json").read_text(encoding="utf-8"))
PERS = {p["imya"]: p for p in N["personazhi"]}


def klyuch(imya):
    f = KLYUCHI / imya
    if not f.exists() or not f.read_text().strip():
        sys.exit(f"Нет ключа {imya}. В терминале: zsh скрипты/klyuch.sh {imya}")
    return f.read_text().strip()


def cena_sekundy():
    """Muse Video 2 на fal, 720p. Цена проверена 25.12.2026. Перед большой пачкой сверь на странице модели."""
    return 0.04 if datetime.date.today() < datetime.date(2027, 1, 1) else 0.08


def cena_strokoy(sekund):
    c = sekund * cena_sekundy()
    return f"Цена около ${c:.2f}" + (f", с 1 января 2027 будет ${sekund * 0.08:.2f}" if cena_sekundy() < 0.08 else "")


def zapros(url, dannye=None, t=120):
    r = urllib.request.Request(url, json.dumps(dannye).encode() if dannye else None,
                               {"Authorization": "Key " + klyuch("fal"), "Content-Type": "application/json"})
    try:
        return json.load(urllib.request.urlopen(r, timeout=t))
    except urllib.error.HTTPError as e:
        sys.exit(f"fal ответил {e.code}: {e.read().decode()[:800]}")


def zalit(p):
    """Файл в хранилище fal, бесплатно. При слабой сети до 6 повторов."""
    p = str(p)
    tip = {".wav": "audio/wav"}.get(os.path.splitext(p)[1]) or mimetypes.guess_type(p)[0]
    o = zapros("https://rest.fal.ai/storage/upload/initiate?storage_type=fal-cdn-v3",
               {"content_type": tip, "file_name": "in" + os.path.splitext(p)[1]})
    subprocess.run(["curl", "-sS", "-f", "--retry", "6", "--retry-all-errors", "--http1.1", "-X", "PUT", "-H", "Content-Type: " + tip,
                    "--data-binary", "@" + p, o["upload_url"]], check=True, stdout=subprocess.DEVNULL)
    return o["file_url"]


def zhdat(zhurnal, vyhod):
    """Ждёт готовый ролик по журналу запуска и скачивает. Денег не тратит."""
    o = json.loads(Path(zhurnal).read_text())
    for _ in range(120):
        if zapros(o["status_url"], t=30)["status"] == "COMPLETED":
            break
        time.sleep(10)
    else:
        sys.exit("Ещё не готов. Запусти позже с --zabrat, новой траты не будет.")
    urllib.request.urlretrieve(zapros(o["response_url"])["video"]["url"], vyhod)
    print("готово", vyhod)


def zapisat_tratu(chto, skolko):
    f = RABOTA / "траты.csv"
    if not f.exists():
        f.write_text("дата,что,долларов по прайсу\n", encoding="utf-8")
    with f.open("a", encoding="utf-8") as w:
        w.write(f"{datetime.date.today():%d.%m.%Y},{str(chto).replace(',', ' ')},{skolko:.2f}\n")


def dlina(p):
    return float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(p)]))


def stroki_kopilki():
    """Таблица работа/копилка/список.md: ролик, кто, надпись, исходник, что изменили, статус, о чём."""
    f = KOPILKA / "список.md"
    out = []
    for l in f.read_text(encoding="utf-8").splitlines() if f.exists() else []:
        c = [x.strip() for x in l.strip().strip("|").split("|")]
        if l.startswith("|") and len(c) == 7 and not c[0].startswith(("---", "Ролик")):
            s = c[5].lower()
            st = "ok" if s.startswith("ок ") else "redo" if s.startswith("переделываем") else "cap" if s.startswith("ждёт надпись") else "look"
            out.append(dict(imya=c[0].removesuffix(".mp4"), kto=c[1], nadpis="" if c[2] in ("нет", "без надписи") else c[2], ishodnik=c[3], izmenili=c[4], status=c[5], st=st, o_chem=c[6]))
    return out
