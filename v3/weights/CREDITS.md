# Crédits et licence du fichier de poids

`elite-leela-v2-corrige.snn` (format SNN3 v4, 295 704 octets,
sha256 `bb41567c645053eaacd7fa4bef3056e4b509147df0d702018d5cc37605da9a92`)
est un réseau distillé (768→128, SCReLU, quantifié i16) produit le
18 décembre 2026 pour SYBIL-Pomar v3.

- **Professeur** : réseau **Elite-Leela-v2** du dépôt
  [CallOn84/LeelaNets](https://github.com/CallOn84/LeelaNets)
  (`Elite-Leela-v2-128x10x8h-1704000.pb.gz`), interrogé à 1 nœud par
  position via lc0 (Leela Chess Zero, https://github.com/LeelaChessZero/lc0).
  Les réseaux Elite Leela de CallOn84 dérivent des réseaux et de la
  technologie **Lc0 / Leela Chess Zero** et de la Lichess Elite Database.
- **Licence** : ce fichier de poids est publié sous **GNU GPL v3**
  (texte complet : `LICENSE-GPLv3.txt` dans ce dossier), comme le dépôt
  professeur dont il dérive.
- **Source du poids** : le script de distillation qui l'a produit est
  publié avec lui : `v3/tools/distill_v3_corrigee.py` (c'est la « source »
  du fichier binaire au sens de la GPL). Recette : 50 000 positions
  interrogées (corpus : match v1–v2 de ce dépôt, parties GroovyChess et
  parties d'auto-contrôle SYBIL-TOM, toutes déjà publiques ou produites
  localement), cibles du professeur écrêtées à ±1 000 cp, entraînement par
  mini-lots avec validation séparée, table de politique agrégée depuis les
  priors du professeur.
