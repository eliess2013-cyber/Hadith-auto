"""Choix du fond : le moins récemment utilisé parmi les fonds du dépôt et la liste Mixkit."""
import re
from pathlib import Path

import requests

URL = "https://assets.mixkit.co/videos/{0}/{0}-1080.mp4"


def liste(bg_dir):
    bg_dir = Path(bg_dir)
    noms = []
    f = bg_dir / "mixkit.txt"
    if f.exists():
        for ligne in f.read_text(encoding="utf-8").splitlines():
            if not ligne.startswith("#"):
                noms += [f"mixkit-{i}" for i in re.findall(r"\d+", ligne)]
    return noms + sorted(p.name for p in bg_dir.glob("*.mp4"))


def ordre(noms, history):
    """Jamais utilisés d'abord (dans l'ordre de la liste), puis du plus ancien au plus récent."""
    dernier = {n: i for i, n in enumerate(history)}
    return sorted(noms, key=lambda n: dernier.get(n, -1))


def choisir(bg_dir, history, workdir):
    """Renvoie (nom, chemin). Si un téléchargement échoue, on prend un fond du dépôt."""
    workdir = Path(workdir)
    workdir.mkdir(parents=True, exist_ok=True)
    echecs = 0
    for nom in ordre(liste(bg_dir), history):
        if not nom.startswith("mixkit-"):
            return nom, Path(bg_dir) / nom
        if echecs >= 2:
            continue
        dest = workdir / f"{nom}.mp4"
        try:
            with requests.get(URL.format(nom.split("-")[1]), stream=True, timeout=60) as r:
                r.raise_for_status()
                with open(dest, "wb") as f:
                    for bloc in r.iter_content(1 << 20):
                        f.write(bloc)
            if dest.stat().st_size > 1_000_000:
                return nom, dest
            raise ValueError("fichier trop petit")
        except Exception as e:
            echecs += 1
            print(f"Fond {nom} indisponible ({e})", flush=True)
    raise RuntimeError("Aucun fond vidéo disponible")
