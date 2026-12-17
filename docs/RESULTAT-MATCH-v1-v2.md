# Match SYBIL-Pomar v2 vs SYBIL-Pomar 1.0 — résultat

Match demandé par Thomas le 17 décembre 2026 (« tu peux le faire toi depuis Linux ? »),
joué ici même selon le §6 du cahier des charges v2, avec l'arbitre maison
python-chess à la place de cutechess-cli (absent de la machine).

## Score final

| | Victoires | Nulles | Défaites | Score |
|---|---|---|---|---|
| **SYBIL-Pomar v2** | **26** | 59 | **15** | **55,5 / 100 (55,5 %)** |
| SYBIL-Pomar 1.0 | 15 | 59 | 26 | 44,5 / 100 |

- **Écart estimé : +38 Elo pour la v2** par rapport à la v1 (formule standard
  400·log₁₀(p/(1−p)) sur p = 0,555).
- **Intervalle de confiance à 95 % : [−5 ; +83] Elo.** Cent parties, c'est peu :
  la fourchette est large et inclut encore (de justesse) l'égalité parfaite.
  Le signe est encourageant — la v2 gagne nettement plus de parties qu'elle
  n'en perd (26 contre 15) — mais ce match seul ne prouve pas le gain au sens
  statistique strict. Il faudrait de l'ordre de 400 parties pour resserrer
  la fourchette autour de ±40 Elo.
- Par couleur, très équilibré : v2 avec les Blancs 13 V / 29 N / 8 D (27,5/50),
  v2 avec les Noirs 13 V / 30 N / 7 D (28/50).

## Conditions

- 100 parties, cadence **10 s + 0,1 s/coup** par moteur (le tc=10+0.1 du §6),
  horloges tenues par l'arbitre ; dépassement = défaite.
- **50 ouvertures imposées** variées (lignes classiques courtes, 4 à 10 demi-coups),
  chacune jouée deux fois avec les couleurs échangées — l'équivalent du `-repeat`
  de cutechess. Suite écrite dans le dossier du match (`openings.txt`).
- Options par défaut des deux moteurs ; **livre d'ouvertures désactivé des deux
  côtés** (`OwnBook=false`, qui est de toute façon le défaut des deux moteurs) :
  le match mesure les moteurs, pas les livres.
- Règles complètes : mat, pat, matériel insuffisant, triple répétition et règle
  des 50 coups adjugées par l'arbitre dès qu'elles sont atteintes ; aucun plafond
  de demi-coups. Une seule partie à la fois, aucune mesure en parallèle.
- Identités UCI vérifiées avant le départ : `SYBIL-Pomar 1.0` et `SYBIL-Pomar v2`.

## Déroulement et fins de partie

- Durée totale : **44 min 56 s** (17 déc. 2026, 08:29:22 → 09:14:18, heure de la machine),
  aucune interruption, aucune reprise nécessaire.
- Terminaisons : **41 mats**, 49 triples répétitions, 9 matériels insuffisants,
  1 règle des 50 coups — soit 41 parties décisives et 59 nulles.
- **0 dépassement de temps, 0 coup illégal, 0 erreur ou plantage moteur.**
  Les deux moteurs ont tenu la cadence de bout en bout.

## Validation indépendante

Le PGN a été relu après coup par un script séparé (`valider.py`, python-chess) :
100 parties relues, **13 801 demi-coups rejoués un à un, 0 coup illégal,
0 incohérence** entre le résultat annoncé, la raison de fin et la position finale,
et score recompté depuis les en-têtes **identique** à celui de l'arbitre
(26 / 59 / 15). Le match est donc déclaré **valide** (marqueur FIN valide
dans l'état du match).

## Fichiers

- PGN complet : `match-v1-v2.pgn` (à côté de ce rapport).
- Dossier de travail : `~/workspace/sybil-pomar-v2/match-v1-v2/` — arbitre
  (`arbitre.py`), suite d'ouvertures (`openings.py` / `openings.txt`), PGN
  d'origine, état partie par partie (`etat.json`, `ETAT.md`), journal
  (`arbitre.log`) et validation (`valider.py`).
