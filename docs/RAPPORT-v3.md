# SYBIL-Pomar v3 « LeelaNets » — distillation corrigée et match contre la v2

Date : 18 décembre 2026. Chantier exécuté sur le feu vert de Thomas du
18 déc. 2026 (7h54, avancé de demain à aujourd'hui à 8h32), selon la
**recette corrigée** décidée le 18 déc. à 7h59 : cibles écrêtées, plus gros
corpus, mélange à 25 %. Ce rapport fait suite à
`RAPPORT-INTEGRATION-v3.md` et `RAPPORT-DISTILLATION-MATCH-v3.md`
(premier essai : 0,0/40 à mélange 65, cause = compression des scores par
l'évaluation hybride).

## Verdict en une phrase

La recette corrigée **répare le défaut mesuré** (les scores ne sont plus
compressés : la porte de qualité passe sur les magnitudes), **mais la v3
perd toujours le match à temps égal : 2,5/40 contre la v2** (0 victoire,
5 nulles, 35 défaites), soit un écart estimé à **−470 Elo** (IC 95 %
approx. [−788 ; −356]). Le suspect principal restant est la vitesse :
avec le réseau chargé, le moteur tourne à ~100 000 nœuds/s contre
~650 000 en repli (accumulateur recalculé à chaque évaluation), donc à
200 ms/coup la v3 cherche beaucoup moins profond. La v3 n'est **pas**
présentée comme validée en force ; la configuration sûre reste la v2
(ou la v3 sans `.snn`, strictement identique — prouvé ci-dessous).

## 1. Distillation corrigée

- **Professeur** : Elite-Leela-v2 (dépôt CallOn84/LeelaNets, fichier
  vérifié à l'intégration : 8 921 755 octets) chargé dans lc0 v0.32.1,
  1 nœud par position.
- **Corpus élargi : 50 000 positions interrogées** (contre 11 914 au
  prototype), fichier `corpus-v3-corrige.pgn` (5 144 parties) :
  match v1–v2 (100 parties, en tête — le cache professeur du premier
  essai, 11 914 positions, a été **réutilisé tel quel**), parties
  GroovyChess contre Stockfish (340), parties d'auto-contrôle SYBIL-TOM
  des runs SPRT phase 6a (le solde). Le `SYBIL_MASTER` présent sur la
  machine est un fichier binaire `.bin` (pas un PGN) : il n'a pas été
  utilisé, faute de lecteur PGN ; les PGN ci-dessus sont ceux déjà
  présents et autorisés pour les moteurs SYBIL.
- **Cibles écrêtées à ±1 000 cp** avant conversion en sigmoïde :
  13 047 positions sur 50 000 (26 %) dépassaient ±1 000 cp chez le
  professeur et ont été écrêtées.
- **Entraînement** : mini-lots de 256, 30 époques, AdamW, graine fixée ;
  répartition 45 000 entraînement / 5 000 validation (déterministe).
  Perte MSE (cible sigmoïde) : époque 1 train 0,0334 / val 0,0124 ;
  époque 10 train 0,00227 / val 0,00441 ; époque 20 train 0,00113 /
  val 0,00413 ; **époque 30 train 0,00074 / val 0,00422** (la validation
  plafonne dès l'époque ~20 : léger sur-apprentissage en fin de course,
  consigné tel quel). À comparer au premier essai : perte finale 0,0236
  (lot complet, 11 914 positions, pas de validation).
- **Incident** : un redémarrage du service a tué l'interrogation à
  40 551 positions ; le cache JSONL position-par-position a permis une
  reprise exacte, sans perte ni réinterrogation.
- **`.snn` produit** : `elite-leela-v2-corrige.snn`, SNN3 v4,
  295 704 octets, sha256
  `bb41567c645053eaacd7fa4bef3056e4b509147df0d702018d5cc37605da9a92`.
  Aucun avertissement d'écrêtage à l'export.
- Script publié : `tools/distill_v3_corrigee.py` (dépôt GitHub, dossier
  `v3/tools/`) — c'est la « source » du fichier de poids.

## 2. Binaires v3 (nom distinct de la v2)

- `sybil-pomar-v3` (Linux x86-64, Pomar 0.1.1, `--release --cc=clang`),
  sha256 `2e5a6a2cf2dd7a58ef5204c0d6205d27947e9a094ce859f8269e318215048b72` ;
  `sybil-pomar-v3.exe` (Windows x86-64, compilation croisée zig),
  sha256 `dab6ce369a28c4bc5ad64fdf8309254633eee47ab0f360792dc88fd47a4c9d07`.
- Identité UCI : `id name SYBIL-Pomar v3` (la v2 s'annonce
  `SYBIL-Pomar v2`) — vérifié sur le binaire Linux et sur l'exe sous Wine.
  Sources et binaires v2 intacts.

## 3. Preuves

1. **Perft complet** (nouveau binaire, sans poids) : **577 249 005
   nœuds, « TOUS LES TESTS REUSSIS »**, écart zéro avec la v2/Fortran.
2. **Perft avec le `.snn` chargé** (UCI, blend 25) : position initiale
   perft 5 = 4 865 609 ; Kiwipete perft 5 = 193 690 690 — identiques
   aux références.
3. **Repli strict** (aucun `.snn`, profondeur 12, 5 positions) :
   score, nœuds, PV et meilleur coup **identiques à la v2 sur 5/5**
   (script `tools/compare_fallback.py`, journal
   `logs/fallback-compare-corrige.txt`).
4. **Dialogue UCI** propre (uci/uciok, options, chargement explicite du
   `.snn` avec format v4, kind=1, blend et politique).

## 4. Porte de qualité AVANT le match (profondeur fixe 12, blend 25)

| Position | Repli v2 | Premier `.snn` (blend 65) | `.snn` corrigé (blend 25) |
|---|---|---|---|
| Tactique (Bxh6) | +310, joue e3h6 | +68, rate le coup | **+283**, joue a2a4 |
| Dame contre roi nu (Blancs) | +1 049 | +565 (hybride) | **+1 139** |
| Kiwipete | −147 | −10 | −102 |
| Position initiale | +19 | +30 | +11 |

Lecture honnête : **le critère « pas de compression aberrante » passe**
(+283 contre +310 ; +1 139 contre +1 049 — le réseau corrigé ne tasse
plus les scores, il a même tendance à surestimer la dame de plus :
composante NNUE implicite ≈ +1 400 cp). **Le critère « garde le coup
gagnant » ne passe pas au sens strict** : à profondeur 12, 14, 16 et 18,
la v3 corrigée choisit a2a4 (avantage stable ~+280 à +295) au lieu de
Bxh6. Elle garde un avantage gagnant, mais pas le coup de référence.
Conformément à la consigne, le `.snn` n'est donc **pas présenté comme
validé par la porte** ; le match a quand même été joué pour chiffrer,
comme la recette le permettait.

Vitesse à profondeur fixe 12 : ~95 000–173 000 nœuds/s avec réseau
contre ~520 000–1 010 000 en repli selon la position (facteur ~4 à ~6,5)
— l'accumulateur est toujours recalculé, pas incrémental.

## 5. Match v3 corrigée (blend 25) contre v2

Protocole : harnais python-chess `tools/run_match_v3_corrige.py`,
**40 parties, 200 ms/coup, 20 ouvertures imposées chacune jouée dans
les deux couleurs, OwnBook false des deux côtés**, journal
`logs/match-v3-corrige.jsonl`, PGN `match-v3-corrige.pgn` (relu :
40 parties, **0 coup illégal**).

| Mesure | Valeur |
|---|---|
| Score v3 | **2,5 / 40** (0 V, 5 N, 35 D) |
| Longueur | 59 à 252 demi-coups, moyenne 123,0 |
| Elo estimé | **−470**, IC 95 % approx. normale [−788 ; −356] |

L'intervalle est une approximation (score extrême) ; ce qu'on peut dire
sans risque : l'écart est **largement négatif** (la borne haute reste
très en dessous de 0) — à 40 parties, aucune lecture favorable n'est
possible. Progrès réel par rapport au premier essai (0,0/40, parties
perdues par mat en 36–97 demi-coups) : les parties sont longues et
disputées (moyenne 123 demi-coups), mais la v3 ne gagne toujours aucune
partie à temps égal.

**Attribution prudente** : à profondeur fixe, les scores du réseau
corrigé sont sains (§4) ; à temps égal, la v3 perd ~5/6 de sa vitesse
(accumulateur recalculé), ce qui coûte plusieurs demi-profondeurs à
200 ms/coup. La part exacte de la vitesse contre celle de la qualité
d'évaluation n'est pas séparée par ce match — un match à profondeur
fixe égale la séparerait, il n'a pas été joué.

## 6. Publication GitHub et licence

- Dépôt **public** https://github.com/Toto0610062141/sybil-pomar
  (compte actif `gh` revérifié : Toto0610062141 avant la poussée) :
  dossier `v3/` (sources, `tools/` dont le script de distillation,
  `weights/`, `match/match-v3-corrige.pgn`), rapport dans `docs/`,
  et **release `v3`** avec les binaires Linux et Windows et le `.snn`.
- **Licence — conditions remplies** : le `.snn` distillé est publié
  sous **GPLv3** (décision de Thomas du 18 déc. 2026), avec dans le
  dépôt le texte complet de la licence (`v3/weights/LICENSE-GPLv3.txt`),
  le crédit explicite à CallOn84/LeelaNets et à Lc0/Leela Chess Zero
  (`v3/weights/CREDITS.md`), et le script de distillation publié avec
  le poids (sa « source »). Aucun élément n'a dû partir en fork privé.

## 7. Suite proposée (à décider par Thomas)

1. **Brancher l'accumulateur incrémental** (`nnue_add/sub` déjà présents
   dans les sources) pour supprimer le facteur ~×5 de lenteur, re-prouver
   perft + identité d'évaluation, puis **rematch à temps égal** : c'est
   le test qui sépare la vitesse de la qualité du réseau.
2. Si le réseau perd encore à vitesse égale : match à **profondeur fixe**
   pour juger la seule évaluation ; et/ou nouvel entraînement (validation
   plafonne à l'époque ~20 : arrêter plus tôt, ou corpus encore élargi).
3. En attendant, la v2 reste la version de référence ; la v3 sans `.snn`
   lui est strictement identique.

## Fichiers

- Travail : `~/workspace/sybil-pomar-v3-integration/` (`elite-leela-v2-corrige.snn`,
  cache professeur 50 000 positions, `corpus-v3-corrige.pgn`, outils,
  journaux dans `logs/` : distillation, porte, perft, match).
- Binaires : `~/workspace/sybil-pomar-v3-build/` et release GitHub `v3`.
- Livrables de ce dossier : ce rapport et `match-v3-corrige.pgn`.
