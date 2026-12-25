#!/usr/bin/env python3
"""Календарь выкладки. Из настройки.json, работа/план.json и работа/копилка/список.md собирает:
  работа/слоты.json      что и когда выходит, это читает vykladka.py
  работа/план.md         тот же план текстом
  работа/страница.html   календарь и копилка с видео, открывается в браузере
Запуск: python3 скрипты/plan.py. Денег не тратит, в Postiz ничего не шлёт."""
import base64, html, json, subprocess
from datetime import date, timedelta
from obshchee import KOPILKA, KOREN, N, PERS, RABOTA, dlina, stroki_kopilki

WD = ["Пн", "Вт", "Ср", "Чт", "Пт", "Сб", "Вс"]
ST = {"ok": "готов", "cap": "ждёт надпись", "look": "ждёт твоего взгляда", "redo": "переделываем", "empty": "ролика нет"}
P = json.loads((RABOTA / "план.json").read_text(encoding="utf-8"))
K = {r["imya"]: r for r in stroki_kopilki()}
e = lambda x: html.escape(str(x), quote=True)


def status(r, rolik):
    if not rolik:
        return "empty"
    if r and r["st"] == "ok" and not (KOPILKA / f"{rolik}.mp4").exists():
        print(f"{rolik}: в списке «ок», а файла работа/копилка/{rolik}.mp4 нет. Скопируй его туда.")
        return "look"
    if not r:
        print(f"{rolik}: стоит в плане, а в списке копилки его нет. Имя должно совпадать буква в букву.")
    return r["st"] if r else "look"


def slot(d, kto, vremya, rolik, chast=""):
    r = K.get(rolik)
    return {"data": d.isoformat(), "den": WD[d.weekday()], "kto": kto, "vremya": vremya, "poyas": PERS[kto]["poyas"], "vid": "reel", "chast": chast,
            "rolik": rolik, "status": status(r, rolik),
            "podpis": P["podpisi"].get(rolik, ""), "zametka": "" if r or not rolik else "нет в списке копилки"}


def sloty():
    s, po = date.fromisoformat(N["plan"]["s"]), date.fromisoformat(N["plan"]["po"])
    ochered = {k: list(P["ochered"].get(k, [])) for k in PERS}
    out = []
    while s <= po:
        for kto, p in PERS.items():
            if WD[s.weekday()] in N["plan"]["dni"]:
                t = P["drugoe_vremya"].get(s.isoformat(), {}).get(kto, p["vremya"])
                out.append(slot(s, kto, t, ochered[kto].pop(0) if ochered[kto] else ""))
            out += [slot(s, kto, v["vremya"], v["rolik"], "2") for v in P["vtoroy"] if v["data"] == s.isoformat() and v["kto"] == kto]
        s += timedelta(days=1)
    for f in P["foto"]:
        d = date.fromisoformat(f["data"])
        out.append(dict(slot(d, f["kto"], f["vremya"], ""), vid="foto", chast="фото", rolik=f["fayl"], podpis=f["podpis"], status=f["status"]))
    lishnie = {k: v for k, v in ochered.items() if v}
    if lishnie:
        print("Не влезли в даты плана:", lishnie)
    return sorted(out, key=lambda x: (x["data"], list(PERS).index(x["kto"]), x["vremya"]))


def kadr(p, foto=False):
    t = RABOTA / "страница-кадры" / f"{p.stem}.jpg"
    t.parent.mkdir(exist_ok=True)
    if not t.exists() or t.stat().st_mtime < p.stat().st_mtime:
        ss = [] if foto else ["-ss", f"{dlina(p) * .45:.2f}"]
        subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", *ss, "-i", str(p), "-frames:v", "1", "-vf", "scale=300:-2", "-q:v", "5", str(t)], check=True)
    return "data:image/jpeg;base64," + base64.b64encode(t.read_bytes()).decode()


def stranica(S):
    kal, nedelya = "", None
    for d in dict.fromkeys(s["data"] for s in S):
        w = date.fromisoformat(d) - timedelta(days=date.fromisoformat(d).weekday())
        if w != nedelya:
            ws = [s for s in S if s["vid"] == "reel" and w.isoformat() <= s["data"] < (w + timedelta(days=7)).isoformat()]
            kal += f'<h3>Неделя с {w:%d.%m} <small>готовы {sum(s["status"] == "ok" for s in ws)} из {len(ws)}</small></h3>'
            nedelya = w
        ds = [s for s in S if s["data"] == d]
        kal += f'<div class="day"><b>{ds[0]["den"]} {date.fromisoformat(d):%d.%m}</b>'
        for kto in PERS:
            kal += '<div class="col">' + "".join(
                f'<div class="c {s["status"]}"><b>{e(s["rolik"].split("/")[-1] or "пусто")}</b><span class="st">{ST[s["status"]]}</span><span>{e(s["podpis"])}</span><span class="dim">{e(kto)}, {s["vremya"]}, {e(PERS[kto]["gorod"])}</span></div>'
                for s in ds if s["kto"] == kto) + "</div>"
        kal += "</div>"
    karty = ""
    for r in K.values():
        f = KOPILKA / f"{r['imya']}.mp4"
        pic = f'<button class="play" data-v="копилка/{e(r["imya"])}.mp4" aria-label="Смотреть {e(r["imya"])}"><img src="{kadr(f)}" alt=""></button>' if f.exists() else '<div class="play net">файла нет</div>'
        karty += (f'<article data-st="{r["st"]}" data-who="{e(r["kto"])}">{pic}<div><span class="st {r["st"]}">{e(r["status"])}</span><h2>{e(r["imya"])}</h2><p>{e(r["o_chem"])}</p>'
                  f'<dl><dt>Надпись</dt><dd>{e(r["nadpis"] or "нет")}</dd><dt>Что изменили</dt><dd>{e(r["izmenili"])}</dd></dl></div></article>')
    knopki = '<button aria-pressed="true" data-k="">Все</button>' + "".join(f'<button aria-pressed="false" data-k="{e(k)}">{e(k)}</button>' for k in PERS)
    t = (KOREN / "шаблоны/страница.html").read_text(encoding="utf-8")
    return t.replace("{{N}}", str(max(1, len(PERS)))).replace("{{KAL}}", kal or "<p>В плане пока пусто.</p>").replace("{{KNOPKI}}", knopki).replace("{{KARTY}}", karty or "<p>Роликов пока нет.</p>")


def tekst(S):
    out = ["# План выкладки", "", "Собирает `скрипты/plan.py`, руками не правим.", "", "| День | Кто | Время | Что | Статус | Подпись |", "|---|---|---|---|---|---|"]
    return "\n".join(out + [f"| {s['den']} {s['data'][8:]}.{s['data'][5:7]} | {s['kto']} | {s['vremya']} | {s['rolik'] or 'пусто'} | {ST[s['status']]} | {s['podpis'].replace(chr(10), ' / ')} |" for s in S]) + "\n"


if __name__ == "__main__":
    if not PERS or not N["plan"]["s"] or not N["plan"]["po"]:
        raise SystemExit("Сначала персонажи и даты плана в настройки.json")
    S = sloty()
    (RABOTA / "слоты.json").write_text(json.dumps(S, ensure_ascii=False, indent=1), encoding="utf-8")
    (RABOTA / "план.md").write_text(tekst(S), encoding="utf-8")
    (RABOTA / "страница.html").write_text(stranica(S), encoding="utf-8")
    print(len(S), "мест:", ", ".join(f"{v} {sum(s['status'] == k for s in S)}" for k, v in ST.items()))
    bez = [s["rolik"] for s in S if s["status"] == "ok" and not s["podpis"]]
    if bez:
        print("Нет подписи:", ", ".join(bez))
