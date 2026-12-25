# SYBIL-Pomar

Portage en langage **Pomar** de **SYBIL Fortran 0.6.0**, le moteur d'échecs UCI
de Thomas. Le moteur parle le protocole UCI et s'annonce sous le nom
`SYBIL-Pomar v2` (version courante) ; la version 1.0 est conservée dans le
dépôt pour permettre la comparaison directe entre les deux versions.

## Contenu du dépôt

- `src/` — sources Pomar de la **v2** (version courante).
- `v1/` — sources Pomar de la **1.0**, inchangées depuis leur livraison.
- `docs/RAPPORT-v1.md` — rapport du portage Fortran → Pomar (décembre 2026).
- `docs/RAPPORT-v2.md` — rapport de la v2 : audit point par point du code v1,
  corrections appliquées et mesures de validation.

Les binaires (Linux et Windows) ne sont pas dans le dépôt : ils sont joints à
leurs releases GitHub (`v2`, `v3`).

## Versions

### 1.0 (16 décembre 2026)

Portage complet du Fortran 0.6.0 : bitboards magiques (l'assembleur PEXT du
Fortran n'est pas portable), évaluation et recherche fidèles à la référence,
livre Polyglot, table KPK exacte. Détail et mesures dans
`docs/RAPPORT-v1.md`. L'exécutable Windows de la 1.0 a été confirmé par Thomas
sous Deep Fritz 8.

### v2 (17 décembre 2026)

Corrections issues d'un audit externe, chaque point vérifié dans le code réel
avant d'être corrigé (deux diagnostics de l'audit se sont révélés faux, un
point était déjà correct — voir le rapport) :

- **SEE corrigé** pour la prise en passant et les promotions (le défaut
  existait aussi dans le Fortran d'origine) ;
- **validation FEN renforcée** (rangs complets, cohérence de la case en
  passant avec le camp au trait) ;
- optimisations : passage de la liste de coups par pointeur dans le tri,
  initialisation KPK sur les 8 cases voisines du roi, tirage du livre en
  entier exact, recalcul de la table LMR limité aux paramètres concernés.

### v3 « LeelaNets » (18 décembre 2026)

Évaluation hybride : l'évaluation classique de la v2 mélangée (option
`LeelaBlend`) à un petit réseau 768→128 distillé depuis le réseau
Elite-Leela-v2 du dépôt CallOn84/LeelaNets, plus une table de politique
distillée pour le tri des coups. Sans fichier de poids chargé, la v3 est
**strictement identique à la v2** (prouvé à profondeur fixe, 5/5
positions ; perft complet 577 249 005 à écart zéro, avec et sans poids).

- Sources : `v3/src/` ; script de distillation : `v3/tools/` ;
  poids distillé : `v3/weights/` (publié sous **GPLv3**, crédits dans
  `v3/weights/CREDITS.md`) ; parties du match : `v3/match/`.
- Recette corrigée (deuxième distillation) : 50 000 positions interrogées
  dans lc0, cibles écrêtées à ±1 000 cp, mini-lots avec validation.
  La compression des scores du premier essai est réparée (position
  tactique : +283 contre +310 en repli ; dame de plus : +1 139 contre
  +1 049).
- **Force mesurée : négative.** Match v3 (blend 25) contre v2, 40 parties
  à 200 ms/coup, ouvertures imposées dans les deux couleurs :
  **2,5/40** (0 V, 5 N, 35 D), écart estimé **−470 Elo** (IC 95 % approx.
  [−788 ; −356]). Cause principale suspectée : avec le réseau, le moteur
  est ~5 fois plus lent (accumulateur recalculé, pas incrémental), donc
  cherche bien moins profond à temps égal. Détail : `docs/RAPPORT-v3.md`.
  La v2 reste la version de référence.

### v4 (26 décembre 2026)

Correctif ciblé de la v3 : la sonde du livre d'ouvertures Polyglot.
Dans la v3, la comparaison de clés du livre (`key_lt`, `src/uci/book.pmr`)
basculait le bit de poids fort puis comparait en non signé : les clés
étaient triées dans un ordre « pivoté » fautif, et la recherche binaire
ne retrouvait qu'environ la moitié des positions des livres, pourtant
triés correctement. La v4 corrige cette comparaison (une ligne) ; le
tirage pondéré du coup de livre et sa graine sont inchangés.

- Sources : `v4/src/` ; détail et preuves : `docs/RAPPORT-v4.md`.
- Couverture mesurée sur les livres réels : SYBIL_MASTER passe de
  19 365/38 973 positions trouvées (49,7 %) à **38 973/38 973 (100 %)** ;
  SYBIL_FUSION de 41 727/83 245 (50,1 %) à **83 245/83 245 (100 %)**.
  Exemple : après 1.e4, SYBIL_MASTER contient 17 entrées — la v3 n'en
  trouvait aucune, la v4 sert un coup de livre.
- **Aucune régression** : perft complet 577 249 005 à écart zéro,
  évaluation classique 24/24, recherche classique et réseau identiques
  à la v3 au nœud près. Le fichier de poids est inchangé depuis la v3.

## Chiffres vérifiés

- **Perft** (suite complète) : **577 249 005 nœuds**, identique entre la 1.0
  et la v2, et conforme au Fortran de référence (« TOUS LES TESTS
  REUSSIS »). Suite rapide : 15 726 745 nœuds.
- **Évaluation statique** : **24/24 identique** au Fortran 0.6.0 (et entre v1
  et v2) sur un jeu de 24 positions variées.
- **Vitesse** : bench perft de la v2 à 7 580 274 nœuds/s contre 7 332 843
  pour la v1, soit **+3,4 %** (mesures séquentielles, même machine). En
  recherche, la v1 tournait à environ 72 % de la vitesse du Fortran.
- Contrôle de santé v2 : dialogue UCI complet sans plantage, 10 parties
  d'auto-contrôle contre la v1 (5,0–5,0, aucun coup illégal) — simple
  vérification de bon fonctionnement, pas une mesure de force.

**Force mesurée (match v1 contre v2)** : le match prévu a été joué — 100
parties, cadence 10 s + 0,1 s/coup, ouvertures variées jouées avec les deux
couleurs, arbitre indépendant (python-chess), PGN relu et vérifié (0 coup
illégal). **La v2 l'emporte 55,5–44,5** (26 victoires, 59 nulles, 15
défaites), soit un écart estimé à **+38 Elo**, avec un intervalle de
confiance à 95 % de **[−5 ; +83]**. C'est un signe favorable pour la v2 —
notamment pour le SEE corrigé — mais l'intervalle inclut zéro : ce n'est
pas une preuve définitive de supériorité. Détail complet :
`docs/RESULTAT-MATCH-v1-v2.md` ; parties : `match/match-v1-v2.pgn`.

## Ce qui n'est pas porté

- **Syzygy** : l'option UCI `SyzygyPath` est acceptée mais les sondes
  répondent « non disponible » (branchement Fathom non fait, jamais de faux
  positif).
- **Recherche multi-fil** : l'option `Threads` est acceptée mais sans effet ;
  la recherche est mono-fil.
- **datagen** (génération de données d'entraînement du Fortran) : non porté,
  la commande le signale explicitement.

## Compilation

Compilateur **Pomar 0.1.1** (dépôt `bbodi/pomarlang`), depuis le dossier des
sources (`src/` pour la v2, `v1/` pour la 1.0) :

```bash
# Linux
pomar build . --release --cc=clang

# Windows (compilation croisée, chaîne zig)
pomar build . --target windows-x64 --release
```

Sur la machine de développement, le build `--release` avec le compilateur C
par défaut (gcc) échoue à l'édition de liens ; `--cc=clang` contourne
proprement.
