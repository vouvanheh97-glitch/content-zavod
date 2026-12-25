#!/usr/bin/env python3
"""Надпись поверх готового ролика через Remotion.
  python3 скрипты/nadpis.py работа/надписи/<ролик>.json [--kadry 0-89] [--out путь.mp4]
json: {"video": "../копилка/чистые/<ролик>.mp4", "audio": "../копилка/чистые/<ролик>.mp4", "size": 56, "y": 275, "text": [[0, 60, "Первая строка|вторая строка"]]}
Пути от папки json. Строка в text: [с, по, "слова", y, x середины, размер], с и по в секундах, последние три по желанию, кадр 1080x1920. Знак | переносит строку.
Надпись появляется и убирается резко. Remotion рисует только буквы на прозрачном фоне, на ролик их кладёт ffmpeg: картинка не портится. Звук aac не пережимаем.
--kadry считает в кадрах, кусок ложится отдельно, с хвостом «-проба».
Без --out кладёт в работа/надписи/готово/. В копилку переносим после «ок» человека.
Поле font: "kino" это титры как в кино (Prata), без него обычный белый (Geologica). Поле ten: сила тени, 1 обычная, больше для светлого фона.
Поле sleva: левый край строк, без него по центру. Поле brosok: слово, которое герой берёт пальцами и выкидывает: {"t": "слово", "x": правый край, "y": верх, "put": [[кадр, сдвиг x, сдвиг y], ...]}.
Поле nemoi: true, если ролик немой специально. Без него источник без звука останавливает сборку."""
import argparse, json, os, shutil, subprocess, tempfile
KOREN = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); HERE = os.path.join(KOREN, "remotion")
a = argparse.ArgumentParser(); a.add_argument("json"); a.add_argument("--kadry"); a.add_argument("--out"); a = a.parse_args()
j = json.load(open(a.json, encoding="utf-8")); B = os.path.dirname(os.path.abspath(a.json)); P = lambda p: os.path.join(B, p)
def probe(f, s, e): return subprocess.run(["ffprobe", "-v", "error", "-select_streams", s, "-show_entries", f"stream={e}", "-of", "csv=p=0", f], capture_output=True, text=True, check=True).stdout.strip().strip(",").split(",")
fr, n = probe(P(j["video"]), "v:0", "r_frame_rate,nb_frames"); x, y = map(int, fr.split("/")); fps = x / y
au = probe(P(j["audio"]), "a:0", "codec_name")[0]
if not au and not j.get("nemoi"): raise SystemExit(f"Нет звука в источнике: {j['audio']}. Укажи audio со звуком. Ролик немой специально: добавь в json \"nemoi\": true.")
for t in j["text"]:
    for stroka in t[2].split("|"):
        if len(stroka) * (t[5] if len(t) > 5 else j.get("size", 52)) * 0.6 > 1040: print(f"Строка может не влезть в кадр, перенеси знаком | или уменьши size: {stroka}")
name = os.path.splitext(os.path.basename(a.json))[0]; out = os.path.abspath(a.out) if a.out else os.path.join(KOREN, "работа", "надписи", "готово", f"{name}{'-проба' if a.kadry else ''}.mp4")
os.makedirs(os.path.dirname(out), exist_ok=True)
with tempfile.TemporaryDirectory() as t:
    pub = os.path.join(t, "public"); os.mkdir(pub); [shutil.copy(os.path.join(KOREN, "шрифты", f), pub) for f in ("Geologica.ttf", "Prata.ttf")]
    props = os.path.join(t, "props.json"); json.dump(dict(fps=fps, frames=int(n), size=j.get("size", 52), y=j.get("y", 300), fon=False, font=j.get("font", "obychnyi"), ten=j.get("ten", 1), text=j["text"], **{k: j[k] for k in ("sleva", "brosok") if k in j}), open(props, "w"), ensure_ascii=False)
    raw = os.path.join(t, "raw.mov")
    subprocess.run(["npx", "remotion", "render", "Nadpis", raw, f"--props={props}", f"--public-dir={pub}", "--muted", "--codec=prores", "--prores-profile=4444", "--pixel-format=yuva444p10le", "--image-format=png", "--log=error"] + ([f"--frames={a.kadry}"] if a.kadry else []), cwd=HERE, check=True)
    ss = ["-ss", str(int(a.kadry.split("-")[0]) / fps)] if a.kadry else []; dl = str(int(probe(raw, "v:0", "nb_frames")[0]) / fps)
    snd = ["-map", "2:a:0", "-c:a", "copy"] if au == "aac" else ["-map", "2:a:0", "-c:a", "aac", "-b:a", "192k"] if au else []
    subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y"] + ss + ["-i", P(j["video"]), "-i", raw] + (ss + ["-i", P(j["audio"])] if snd else [])
        + ["-filter_complex", f"[0:v]scale=1080:1920:flags=lanczos,setsar=1{j.get('vf', '')}[b];[1:v]scale=in_color_matrix=bt709:out_color_matrix=bt709,format=yuva420p[n];[b][n]overlay=0:0:eof_action=pass,format=yuv420p[o]", "-map", "[o]"]
        + snd + ["-t", dl, "-c:v", "libx264", "-preset", "fast", "-crf", "18", "-movflags", "+faststart", out], check=True)
k = lambda f: int(probe(f, "v:0", "nb_frames")[0])
if not a.kadry and k(out) != int(n): raise SystemExit(f"Кадров {k(out)}, а было {n}. В копилку нельзя: {out}")
if snd and not probe(out, "a:0", "codec_name")[0]: raise SystemExit(f"НЕТ ЗВУКА, в копилку нельзя: {out}")
print("готово:", out, "| кадров", k(out), "| звук", "есть" if snd else "немой специально")
