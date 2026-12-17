# SYBIL-Pomar v2 — rapport

Produit le 17 déc. 2026 selon le cahier des charges « SYBIL-Pomar v2 » de Thomas.
Chaque point du cahier a été **vérifié dans le code réel avant correction** ;
le cahier vient d'un audit externe et deux de ses diagnostics se sont révélés
faux (détail ci-dessous). Référence Fortran 0.6.0 relue pour trancher.

## Point de départ

- Les sources fournies par Thomas (`sybil-pomar-sources.zip`) sont
  **strictement identiques** aux sources de la v1 livrée le 16 déc.
  (`diff -r` : 0 écart). Travail fait sur une copie ; la v1 n'a pas été touchée.
- Compilateur Pomar 0.1.1 retrouvé dans les outils du chantier v1 (pas de
  réinstallation). Build : `pomar build . --release --cc=clang` (Linux),
  `pomar build . --target windows-x64 --release` (Windows, chaîne zig).

## Tableau point par point

| Point | Verdict | Ce qui a été fait |
|---|---|---|
| §1 Nommage | — | `id name SYBIL-Pomar v2`, info string v2, `version` → « SYBIL-Pomar v2 (portage Pomar de SYBIL Fortran 0.6.0) », binaires `sybil-pomar-v2` / `.exe`. |
| §3.1 SEE `F_EP`/`F_PROMO` | **Confirmé** (`board.pmr`, `see_ge` retournait `0 >= threshold`). Le bug existe aussi dans le Fortran : la correction dépasse donc le Fortran, comme le demande le cahier. | EP : victime = pion, pion capturé retiré de l'occupation (découvre les glissants). Promo : gain `sv[(flag&3)+1] − sv[PAWN]` ajouté au swap initial (victime incluse si `F_PROMO_CAP`), et la pièce posée sur la case d'arrivée vaut la pièce promue pour la suite de l'échange. |
| §3.2 FEN | **Confirmé** (aucun contrôle de rang complet ; ep accepté aux rangs 3/6 sans cohérence de camp). | Rejet si `f != 8` à chaque `/` et si `r != 0 ou f != 8` en fin de placement ; rejet si les chiffres font dépasser `f > 8` ; ep seulement si `(blancs et rang 6) ou (noirs et rang 3)` (indices `er == 5` / `er == 2`). |
| §3.3 NMP | **Infirmé comme bug.** Le « 3 » en dur n'est pas `nmp_base` : le Fortran écrit `r = sp(5) + depth/sp(6) + min((eval−beta)/sp(7), 3)` — le 3 plafonne le seul terme `(eval−beta)`. La v1 était mathématiquement équivalente au Fortran. La confusion vient de ce que les deux constantes valent 3 par défaut ; appliquer le cahier à la lettre aurait cassé la fidélité quand `nmp_base` est réglé via `dev_p_`. | Réécriture sous la forme exacte du Fortran (plafond appliqué au terme), lisible et de comportement identique dans tous les cas, réglages compris. |
| §3.4 `tt_store` | **Infirmé comme bug atteignable** : les scores sont bornés (INF = 32 000, MATE = 31 000), donc `score + 32768 ≤ 64 768 < 65 536`, aucun débordement dans le champ profondeur. | Masque `& 65535` appliqué en durcissement défensif (changement de comportement nul). |
| §3.5 `wlight`/`blight` | **Confirmé** (lisibilité seule : `(pieces & LIGHT_SQ) == 0` décrit un fou de cases noires). | Renommés `wdark`/`bdark` aux deux endroits (`evaluate`, `drawish_scale`) ; le troisième usage, en `!= 0`, renommé `slight`. Comportement inchangé (prouvé par l'éval 24/24 ci-dessous). |
| §4.1 `score_moves` | **Confirmé** (copie de 256 entiers par valeur à chaque nœud). | Signature `list: *[256]int`, `&list` / `&plist` aux 3 sites d'appel (negamax, qsearch, ProbCut). |
| §4.2 `kpk_init` | **Confirmé** (boucles sur 64 cases pour trouver les voisins du roi, dans `kpk_classify` et aussi `kpk_initial`). | Les 3 boucles parcourent les 8 déplacements adjacents du roi. Table KPK résultante inchangée (prouvé par l'éval 24/24, positions KPK comprises). |
| §4.3 Book | **Confirmé** (flottants inutiles). | `let pick = int(rng % u64(total))` — tirage entier exact. |
| §4.4 `lmr_init` | **Confirmé** (`set_param` recalculait la table pour tout paramètre). | `lmr_init()` seulement si le paramètre touché est `lmr_base` (k=11) ou `lmr_div` (k=12). |
| §4.5 `dev_p_` | **Confirmé** (double `parse_int()`). | Un seul parsing, réutilisé. |
| §5 `bb.pmr` | **Confirmé** (`n` jamais lu, `k` compteur mort). | Variables supprimées. |
| §5 `E_BACKWARD` | **Infirmé comme risque** : un pion n'est jamais sur sa rangée de départ adverse extrême ; `sq + 8*s` reste dans 0..63 et `PAWN_ATT` y vaut 0 (le Fortran n'a pas la garde non plus). | Garde `rr < 6` ajoutée comme demandé : sémantiquement neutre (le terme sauté vaut toujours 0), éval 24/24 inchangée. |
| §5 `is_repetition_ply` | **Déjà correct — rien changé.** Après conversion des indices (le Fortran stocke `u_key(h)` avant le coup `h` en base 1, Pomar en base 0 avec `k` démarrant à `hist_len − 2`), la condition Pomar `(hist_len − k) < ply` est exactement la condition Fortran `hist_len − (k−1) < ply` : même distance, même inégalité stricte. `ply` vaut 0 à la racine dans les deux codes. Passer à `<= ply` ferait diverger la recherche du Fortran de référence, que la v1 avait vérifiée quasi identique ; le point était « à vérifier », la vérification conclut à ne pas toucher. | Aucun changement. |

## Validation (ordre du §6 du cahier)

1. **Perft** : suite rapide **15 726 745 nœuds**, suite complète
   **577 249 005 nœuds** — « RESULTAT : TOUS LES TESTS REUSSIS », totaux
   identiques à la v1.
2. **UCI identité** : `id name SYBIL-Pomar v2` + `uciok` ✓.
3. **`version`** : `SYBIL-Pomar v2 (portage Pomar de SYBIL Fortran 0.6.0)` ✓.
4. **Évaluation statique** : **24/24 identique** au Fortran 0.6.0 et à la v1
   sur le même jeu de 24 positions que la v1 (ouvertures, milieux, finales,
   KPK) — les changements SEE n'ont pas touché l'éval statique, comme prévu.
5. **Validation FEN (§3.2)** : un rang de 7 cases est rejeté (« FEN INVALIDE ») ;
   une case en passant incohérente avec le camp au trait est ignorée
   (re-FEN affiche « - »).
6. **Vitesse** (séquentiel, même session) : bench perft 312 751 014 nœuds —
   v1 : 42,65 s (7 332 843 nps), **v2 : 41,26 s (7 580 274 nps), +3,4 %**.
   Recherche Kiwipete profondeur 14 : v1 1 114 036 nœuds / 699 771 nps ;
   v2 1 037 061 nœuds / 752 038 nps, même meilleur coup `d5e6`, score −85
   contre −118 (écart attendu : le SEE corrigé change la recherche, pas
   l'évaluation).
7. **Sanity UCI complet** : uci/isready/setoption Hash 2048 puis 64,
   position startpos+FEN, `go depth 10`, `go infinite` + `stop`, `quit`
   propre (code 0), aucun plantage. **10 parties v2 contre v1** arbitrées
   par python-chess (100 ms/coup, couleurs alternées) : **5,0 – 5,0,
   0 coup illégal, 1 483 demi-coups** — simple contrôle de santé, pas une
   mesure de force.
8. **Exe Windows** : construit (zig cc) et testé **sous Wine** : `id name
   SYBIL-Pomar v2`, Hash 1024 puis 2048 survivent (l'arène TT dédiée de la
   v1 est intacte), recherche profondeur 6 répond. **Le test sous Deep
   Fritz 8 sur un vrai Windows reste à faire par Thomas**, comme pour la v1.

## Ce qui n'a pas été fait

- **Le match cutechess de 100 parties du §6 n'a pas été lancé** :
  `cutechess-cli` est absent de cette machine. Il est remplacé ci-dessus
  par le contrôle python-chess (10 parties) ; le vrai match v1 contre v2
  reste à lancer, idéalement sous Fritz ou avec cutechess installé.
- Aucune mesure de force (Elo) v2 contre v1 : 10 parties à 100 ms/coup ne
  permettent pas de conclure. Le gain attendu du §3.1 (prises en passant et
  promotions enfin évaluées par le SEE) devra être mesuré sur un vrai match.

## Livrables

- `sybil-pomar-v2` : binaire Linux x86-64 (release, clang).
- `sybil-pomar-v2.exe` : Windows x86-64 (testé sous Wine seulement).
- `sybil-pomar-v2-sources/` et `.zip` : projet Pomar complet, rebuild par
  `pomar build . --release --cc=clang`.
- Journaux bruts : `~/workspace/sybil-pomar-v2/logs/`.
