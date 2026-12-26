# Hadith auto

Chaque jour, ce dépôt fabrique **3 vidéos TikTok/YouTube Shorts de hadiths authentiques**
(Al-Bukhârî et Muslim), puis Make + Zernio les publient à **7 h, 12 h et 20 h** (heure de Paris).

## Comment ça marche
1. **GitHub Actions** (`.github/workflows/daily.yml`) tourne chaque nuit :
   - choisit 3 hadiths authentiques jamais publiés sur [HadeethEnc](https://hadeethenc.com) (`data/used.json` garde la liste) ;
   - fabrique la voix off (français, noms et ﷺ prononcés en arabe) ;
   - monte la vidéo verticale de plus d'une minute (accroche, hadith, explication, à retenir, question et
     abonnement) : trois fonds réalistes, référence et partie en haut, sous-titres ;
   - dépose les vidéos et `manifest.json` sur la release **daily** (les anciennes sont effacées).
2. **Make** lit `manifest.json` chaque matin et programme les posts dans **Zernio** (TikTok + YouTube).

## Ajouter des fonds
Ajoutez une ligne `nom URL-de-la-vidéo` dans `backgrounds/sources.txt` : le workflow
« Ajouter des fonds » télécharge et prépare la vidéo automatiquement.

## Lancer à la main
Onglet **Actions** → « Hadiths du jour » → **Run workflow**.
