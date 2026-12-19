"""Fabrique les 3 vidéos du jour et le fichier manifest.json lu par Make/Zernio.

Usage : python src/build.py --out out --count 3
"""
import argparse
import datetime as dt
import json
import sys
from pathlib import Path
from zoneinfo import ZoneInfo

sys.path.insert(0, str(Path(__file__).parent))
import hadiths  # noqa: E402
import eleven  # noqa: E402
import video  # noqa: E402
import voice  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
PARIS = ZoneInfo("Europe/Paris")
SLOTS = ["07:00", "12:00", "20:00"]
INTROS = [
    "Un rappel pour ta journée.",
    "Écoute bien ce hadith.",
    "Voici une parole du Prophète à méditer.",
    "Prends trente secondes pour ce rappel.",
    "Un hadith qui fait du bien au cœur.",
    "Arrête-toi un instant, et écoute.",
    "Une perle de la Sunna pour aujourd'hui.",
    "Ce hadith, beaucoup ne le connaissent pas.",
]
HASHTAGS = "#hadith #islam #sunnah #rappel #prophete #muslim #islamfrance"
NAMES = {"bukhari": "Al-Bukhârî", "muslim": "Muslim"}


def reference_line(sources):
    return "Rapporté par " + " et ".join(NAMES[s] for s in sources)


def caption(h):
    return (
        f"{h['title']} 🤍\n\n"
        f"📖 {reference_line(h['sources'])}\n"
        f"Source : HadeethEnc.com\n\n"
        f"{HASHTAGS}"
    )


def yt_title(h):
    t = h["title"]
    if len(t) > 80:
        t = t[:77].rsplit(" ", 1)[0] + "…"
    return f"{t} #shorts"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="out")
    ap.add_argument("--count", type=int, default=3)
    ap.add_argument("--date", default=None, help="AAAA-MM-JJ (défaut : aujourd'hui, heure de Paris)")
    ap.add_argument("--base-url", required=True, help="URL où les vidéos seront publiées")
    args = ap.parse_args()

    today = dt.date.fromisoformat(args.date) if args.date else dt.datetime.now(PARIS).date()
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    used_path = ROOT / "data" / "used.json"
    used = hadiths.load_used(used_path)
    hist_path = ROOT / "data" / "backgrounds_history.json"
    history = json.loads(hist_path.read_text()) if hist_path.exists() else []

    candidates = hadiths.pick(args.count * 3, used, seed=today.toordinal())
    items = []
    for h in candidates:
        if len(items) == args.count:
            break
        i = len(items)
        work = out / f"work{h['id']}"
        intro = INTROS[(today.toordinal() * 3 + i) % len(INTROS)]
        try:
            if eleven.available():
                try:
                    wav, timeline, dur = eleven.synthesize(h, work, intro)
                except Exception as e:  # quota épuisé, réseau… : on garde la voix gratuite
                    print(f"ElevenLabs indisponible ({e}), voix gratuite utilisée", flush=True)
                    wav, timeline, dur = voice.synthesize(h, work, intro)
            else:
                wav, timeline, dur = voice.synthesize(h, work, intro)
        except Exception as e:  # un hadith qui pose problème : on passe au suivant
            print(f"Ignoré (voix) {h['id']}: {e}", flush=True)
            used.append(h["id"])
            continue
        bg = video.pick_background(ROOT / "backgrounds", history, seed=today.toordinal() * 10 + i)
        history.append(bg.name)
        name = f"hadith-{today.isoformat()}-{i + 1}.mp4"
        total = video.render(wav, timeline, dur, reference_line(h["sources"]), bg, out / name, work)
        hh, mm = map(int, SLOTS[i % len(SLOTS)].split(":"))
        when = dt.datetime.combine(today, dt.time(hh, mm), PARIS).astimezone(dt.timezone.utc)
        items.append({
            "video": f"{args.base_url}/{name}",
            "file": name,
            "caption": caption(h),
            "title": yt_title(h),
            "scheduledFor": when.strftime("%Y-%m-%dT%H:%M:%S.000Z"),
            "hadith_id": h["id"],
            "source_url": h["url"],
            "duration": round(total, 1),
            "background": bg.name,
        })
        used.append(h["id"])
        print(f"OK {name} ({total:.1f}s) – {h['title']}", flush=True)

    if len(items) < args.count:
        raise SystemExit(f"Seulement {len(items)} vidéos fabriquées")
    manifest = {"date": today.isoformat(), "items": items}
    (out / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    hadiths.save_used(used_path, used)
    hist_path.write_text(json.dumps(history[-60:], indent=0))


if __name__ == "__main__":
    main()
