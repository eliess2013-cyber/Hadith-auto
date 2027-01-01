"""Affiche les textes des prochains jours, sans voix ni vidéo : pour relire avant publication.

Usage : python src/apercu.py 8
"""
import datetime as dt
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import hadiths  # noqa: E402
import textes  # noqa: E402
import variete  # noqa: E402

jours = int(sys.argv[1]) if len(sys.argv) > 1 else 7
used = hadiths.load_used(Path(__file__).resolve().parent.parent / "data" / "used.json")
mem = variete.charger(Path(__file__).resolve().parent.parent / "data" / "recents.json")
hadiths.completer_textes(mem["textes"], used)
for j in range(1, jours + 1):
    jour = dt.date.today() + dt.timedelta(days=j)
    for i, h in enumerate(hadiths.pick(3, used, seed=jour.toordinal(), publies=mem["textes"].values())):
        h["accroche"], h["question"], h["fin"] = variete.accroche(h, mem), variete.question(h, mem), variete.fin(mem)
        used.append(h["id"])
        mem["textes"][str(h["id"])] = h["title"]
        for cle, v in (("accroches", "accroche"), ("questions", "question"), ("fins", "fin")):
            mem[cle].append(h[v])
        parties = textes.plan(h, h["accroche"], h["question"] + " " + h["fin"])
        print(f"APERCU {jour} {i + 1} | {h['id']} | {textes.longueur(parties)} car. | "
              + " | ".join(f"[{p}] {t}" for p, t in parties if t), flush=True)
        print("TITRE  " + variete.titre_youtube(h))
        print("LEGENDE " + variete.legende(h, h["title"].strip(" «»"), "Rapporté par …", h["fin"], mem["legendes"]).replace("\n", " / "))
        mem["legendes"] += 1
