"""Affiche les textes des prochains jours, sans voix ni vidéo : pour relire avant publication.

Usage : python src/apercu.py 8
"""
import datetime as dt
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import hadiths  # noqa: E402
import textes  # noqa: E402

jours = int(sys.argv[1]) if len(sys.argv) > 1 else 7
used = hadiths.load_used(Path(__file__).resolve().parent.parent / "data" / "used.json")
for j in range(1, jours + 1):
    jour = dt.date.today() + dt.timedelta(days=j)
    deja = []
    for i, h in enumerate(hadiths.pick(3, used, seed=jour.toordinal())):
        n = jour.toordinal() * 3 + i
        a = textes.accroche(h, n, deja)
        deja.append(a)
        used.append(h["id"])
        parties = textes.plan(h, a, textes.question(h, n) + " " + textes.abonne(n))
        print(f"APERCU {jour} {i + 1} | {h['id']} | {textes.longueur(parties)} car. | "
              + " | ".join(f"[{p}] {t}" for p, t in parties if t), flush=True)
