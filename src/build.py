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
import fonds  # noqa: E402
import textes  # noqa: E402
import video  # noqa: E402
import voice  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
PARIS = ZoneInfo("Europe/Paris")
SLOTS = ["07:00", "12:00", "20:00"]
HASHTAGS = "#hadith #islam #rappel #sunnah #islamfrance"
DUREE_MINI = 62  # secondes : TikTok ne rémunère que les vidéos de plus d'une minute
FONDS_PAR_VIDEO = 3
NAMES = {"bukhari": "Al-Bukhârî", "muslim": "Muslim"}


def reference_line(sources):
    return "Rapporté par " + " et ".join(NAMES[s] for s in sources)


def titre(h):
    """Titre sans guillemets orphelins aux extrémités."""
    t = h["title"].strip(" «»")
    return t.strip('" ') if t.count('"') % 2 else t


def caption(h):
    return (
        f"{h['accroche']}\n\n"
        f"« {titre(h)} » 🤍\n\n"
        f"📖 {reference_line(h['sources'])}\n"
        f"Source : HadeethEnc.com\n\n"
        f"💬 {h['question']}\n"
        f"➕ Abonne-toi : un nouveau hadith t'attend chaque jour.\n\n"
        f"{HASHTAGS}"
    )


def yt_title(h):
    t = titre(h)
    if len(t) > 80:  # titre trop long : l'accroche d'abord, puis le début du hadith
        t = f"{h['accroche']} « {t[:88 - len(h['accroche'])].rsplit(' ', 1)[0]}… »"
    return f"{t} #shorts"[:100]


def voix(h, work, parties):
    if eleven.available():
        try:
            return eleven.synthesize(h, work, parties)
        except Exception as e:  # quota épuisé, réseau… : on garde la voix gratuite
            print(f"ElevenLabs indisponible ({e}), voix gratuite utilisée", flush=True)
    return voice.synthesize(h, work, parties)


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
    items, accroches, courtes = [], [], []
    while len(items) < args.count and (candidates or courtes):
        i = len(items)
        n = today.toordinal() * 3 + i
        if candidates:
            h = candidates.pop(0)
            work = out / f"work{h['id']}"
            h["accroche"] = textes.accroche(h, n, accroches)
            h["question"] = textes.question(h, n)
            parties = textes.plan(h, h["accroche"], h["question"] + " " + textes.abonne(n))
            try:
                son = voix(h, work, parties)
            except Exception as e:  # un hadith qui pose problème : on passe au suivant
                print(f"Ignoré (voix) {h['id']}: {e}", flush=True)
                used.append(h["id"])
                continue
            if son[2] + 1.2 < DUREE_MINI:
                print(f"Trop court ({son[2]:.0f}s) {h['id']}, gardé en secours", flush=True)
                courtes.append((h, work, parties, son))
                continue
        else:  # mieux vaut une vidéo un peu courte que pas de vidéo
            h, work, parties, son = courtes.pop(0)
        wav, timeline, dur, debuts = son
        noms, bgs = [], []
        for _ in range(FONDS_PAR_VIDEO):
            bg_name, bg = fonds.choisir(ROOT / "backgrounds", history, work)
            history.append(bg_name)
            noms.append(bg_name)
            bgs.append(bg)
        name = f"hadith-{today.isoformat()}-{i + 1}.mp4"
        total = video.render(wav, timeline, dur, reference_line(h["sources"]), bgs, out / name, work, debuts, h["accroche"])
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
            "background": ", ".join(noms),
        })
        used.append(h["id"])
        accroches.append(h["accroche"])
        print("TEXTE | " + " | ".join(f"[{p}] {t}" for p, t in parties) + f" | {noms}", flush=True)
        print(f"OK {name} ({total:.1f}s) – {h['title']}", flush=True)

    if len(items) < args.count:
        raise SystemExit(f"Seulement {len(items)} vidéos fabriquées")
    manifest = {"date": today.isoformat(), "items": items}
    (out / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    hadiths.save_used(used_path, used)
    hist_path.write_text(json.dumps(history[-200:], indent=0))


if __name__ == "__main__":
    main()
