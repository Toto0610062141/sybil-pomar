# SYBIL-Pomar 1.0 — rapport de portage

Portage de **SYBIL-Fortran 0.6.0** (moteur d'échecs UCI de Thomas) vers le
langage **Pomar**. Tout ce qui suit a été exécuté et mesuré dans la session
de travail ; les journaux bruts sont dans `hidden_files/logs/` du dossier
du chantier.

## Outillage

- Compilateur **Pomar 0.1.1** (dépôt `bbodi/pomarlang`, construit depuis
  les sources le 16 déc. 2026 ; `pomar doctor` : « all good »).
- Build de développement : backend tinygen (`pomar build .`).
- Build de livraison : `pomar build . --release --cc=clang`.
  Note : avec le compilateur C par défaut (gcc), l'édition de liens
  `--release` échoue sur cette machine (`undefined symbol: main`,
  reproduit sur un hello world : interaction gcc + LTO + lld de
  l'environnement, pas du code porté). `--cc=clang` contourne proprement.
- Le brouillon Pomar produit par Gemini dans la conversation partagée n'a
  **pas** été réutilisé : l'extraction automatique de la page partagée a
  échoué (Google ferme la connexion aux clients non-navigateur depuis
  cette machine ; 4 essais réels journalisés), et le portage a été fait
  directement depuis les sources Fortran, module par module.

## Justesse — perft (écart zéro)

Suite de validation du Fortran, exécutée par les deux moteurs :

| Position | Profondeurs testées | Nœuds (référence = Pomar) |
|---|---|---|
| Initiale | 1–5 | 20 / 400 / 8 902 / 197 281 / 4 865 609 |
| Kiwipete | 1–4 | 48 / 2 039 / 97 862 / 4 085 603 |
| Position 3 (finales de pions) | 1–5 | 14 / 191 / 2 812 / 43 238 / 674 624 |
| Position 4 | 1–4 | 6 / 264 / 9 467 / 422 333 |
| Position 5 | 1–4 | 44 / 1 486 / 62 379 / 2 103 487 |
| Position 6 | 1–4 | 47 / 1 845 / 81 467 / 3 065 277 |

Suite rapide : **15 726 745 nœuds, écart zéro**. Suite complète
(`perft-suite full`, binaire release) : **577 249 005 nœuds, tous les
contrôles OK** (perft, clés Zobrist aller-retour, évaluation incrémentale
contre évaluation complète, intégrité après annulation de chaque coup).

L'assembleur PEXT du Fortran n'est pas portable : il est remplacé par les
**magic bitboards classiques** prévus dans le même fichier Fortran
(recherche des magiques au démarrage, graine fixe, donc comportement
déterministe).

## Justesse — évaluation

Comparaison directe des scores statiques sur **24 positions variées**
(ouvertures, milieux de partie, finales, positions KPK gagnantes et
nulles) entre SYBIL-Pomar et la commande `d` du binaire Fortran :
**24/24 identiques, écart zéro**. Les 493 poids et les tables de pièces
ont été transcrits mécaniquement depuis les fichiers `.inc` du Fortran
(script de génération, aucune recopie à la main). La base KPK est
recalculée à l'identique (les positions KPK nulles donnent 0 des deux
côtés, les gagnantes aussi).

Contrôles croisés supplémentaires, tous identiques au Fortran :

- clé Zobrist de la position initiale : `BEC7B4EF42CA4390` des deux côtés ;
- clé Polyglot de la position initiale : `0x463b96181691fc9c` (constante
  connue du format Polyglot) ;
- FEN aller-retour (`d`) identique.

## Justesse — recherche

- Position après 1.e4 e5, `go depth 10` : les **11 lignes `info` et le
  `bestmove` sont identiques** au Fortran (profondeurs, seldepth, scores,
  nombres de nœuds, lignes principales), à `nps`/`time` près.
- Kiwipete, `go depth 14` : même score (−118), même ligne principale,
  nœuds 1 114 036 (Pomar) contre 1 113 957 (Fortran) — écart de 79 nœuds
  (0,007 %), attribuable à l'ordre de génération des coups capturants
  (assembleur côté Fortran).
- Toutes les techniques de la 0.6.0 sont portées avec les mêmes valeurs
  par défaut : aspiration, NMP, RFP, razoring, IIR, futilité, LMP, LMR
  (table recalculée par logarithmes), pruning SEE, extension singulière,
  qsearch avec pruning delta/SEE, table de transposition 2 voies à
  packing identique, paramètres SPSA et interrupteurs `dev_*` inclus.

## UCI et parties

- Dialogue UCI complet testé par script : `uci`, `isready`, `setoption`
  (Hash, Clear Hash, Ponder, OwnBook, BookFile, SyzygyPath, Threads,
  Move Overhead, options `dev_*`), `position` (startpos et FEN, avec
  coups), `go` (depth, movetime, infinite + `stop`, perft), `d`,
  `polykey`, `tbprobe`, `quit` — aucun plantage.
- Livre Polyglot fonctionnel : `SYBIL_MASTER_book.bin` (52 029 entrées)
  chargé, 19 coups connus sur la position initiale, coup de livre joué.
- **20 parties complètes** contre le binaire Fortran (150 ms/coup,
  couleurs alternées), arbitrées par python-chess (chaque coup vérifié
  légal) : **0 coup illégal**, 3 002 demi-coups joués. Score à temps
  fixe : 1 victoire Pomar, 9 nulles, 10 victoires Fortran — cohérent avec
  l'écart de vitesse ci-dessous (à profondeur fixe, les recherches sont
  quasi identiques ; à temps fixe, le moteur le plus lent cherche moins
  profond).

## Vitesse (mesures séquentielles, jamais les deux moteurs en parallèle)

| Mesure | SYBIL-Pomar | SYBIL-Fortran | Ratio |
|---|---|---|---|
| Bench perft (312 751 014 nœuds) | 34,08 s — 9 175 848 nps | 14,51 s — 21 559 498 nps | ≈ 0,43 |
| Recherche Kiwipete prof. 14 | 814 353 nps | 1 130 920 nps | ≈ 0,72 |
| Suite perft complète (release) | 9,14 M nps | — | — |

Le déficit perft vient de PEXT (instruction matérielle, assembleur) côté
Fortran contre magic bitboards côté Pomar ; le déficit recherche, plus
faible, vient du code généré C -O2 de Pomar contre gfortran -O3.

## Ce qui n'est PAS porté (dit sans maquillage)

- **Syzygy** : non branché. L'option UCI `SyzygyPath` est acceptée, les
  sondes répondent « non disponible » (tb_max = 0 en permanence, comme le
  Fortran sans tables) — jamais de faux positif. Le FFI vers Fathom n'a
  pas été tenté.
- **Recherche multi-fil (Lazy SMP)** : l'option `Threads` est acceptée
  mais sans effet ; la recherche est mono-fil. `bench-threads` non porté.
- **datagen** (génération de données d'entraînement du Fortran) : non
  porté ; la commande répond explicitement « non portée ».
- `lite.pmr` et l'outil de tuning annoncés par Gemini n'existaient pas
  dans le Fortran de référence ; ils ne sont donc pas « portés » mais
  tout simplement hors périmètre.
- Écart de comportement : pendant une recherche, un `isready` n'est
  répondu qu'à la fin du `go` (le Fortran répond pendant). `stop`,
  `quit` et `ponderhit` restent immédiats (fil lecteur dédié, comme le
  Fortran).

## Livrables

- `sybil-pomar` : binaire Linux x86-64 (build release, clang).
- `sybil-pomar-sources/` et `sybil-pomar-sources.zip` : projet Pomar
  complet (`main.pmr`, modules `chess/`, `search/`, `uci/`), qui se
  reconstruit avec `pomar build .` (debug) ou
  `pomar build . --release --cc=clang`.
- Sans argument, le binaire démarre en mode UCI ; `perft-suite [full]`,
  `perft N [FEN]`, `bench` et `version` sont aussi disponibles.

## Ajout du 16 décembre au soir — version Windows (.exe)

- `sybil-pomar.exe` : Windows x86-64 (409 Ko), construit avec
  `pomar build . --target windows-x64 --release` (chaîne zig cc).
- Testé sous Wine 9.0 (pas un vrai Windows) : dialogue UCI complet
  (`uciok`, `readyok`), recherche en profondeur 6 identique au
  Fortran (mêmes scores, nœuds et PV, `bestmove g1f3`),
  `go infinite` + `stop` OK, sortie propre. Le test sous Fritz sur un
  vrai Windows reste à faire.
- Deux défauts trouvés et corrigés à cette occasion :
  1. un premier essai compilé avec MinGW plantait au démarrage sous
     Wine (dépassement de pile) — la voie officielle zig règle cela ;
  2. la lecture de l'entrée standard ouvrait « /dev/stdin », qui
     n'existe pas sous Windows : l'exe se fermait aussitôt, sans rien
     afficher. Corrigé dans `uci/uci.pmr` (descripteur 0 via
     `os::File.from_handle`, valable sur les deux systèmes) ; le
     binaire Linux a été reconstruit depuis la même source et
     retesté (recherche identique).

## Ajout du 16 décembre, 20 h — « could not load » sous Fritz, correctif v2

- Retour de Thomas (photo d'écran, Fritz au travail) : l'exe démarre
  et son info string arrive bien dans les messages techniques de
  Fritz, mais Fritz affiche ensuite « SYBIL-Pomar 1.0: could not
  load ».
- Suspect principal traité : la recherche des nombres magiques à
  chaque démarrage (0,35 s mesurées, et un premier `uciok` à 0,74 s
  sous Linux / 3,8 s sous Wine). Les magiques trouvés sont maintenant
  des constantes dans `chess/bb.pmr` ; démarrage mesuré après
  correction : `uciok` à 0,29 s sous Linux, 2,0 s sous Wine (le reste
  est le démarrage de Wine lui-même).
- Re-vérifié après correction : suite perft complète « TOUS LES
  TESTS REUSSIS » (15 726 745 nœuds, inchangée), et sous Wine la
  séquence type Fritz complète (uci, isready, setoption Hash 256,
  ucinewgame, position, go à la pendule) passe sans accroc.
- Cause racine non prouvée tant que le nouvel essai sous Fritz n'a
  pas eu lieu : si la v2 est encore refusée, il faudra la version de
  Fritz utilisée et le moment exact de l'erreur (création du moteur
  ou lancement d'une partie).

## Ajout du 16 décembre, 20 h 25 — la vraie cause probable, prouvée (v3)

- Précisions de Thomas : l'erreur survient **au lancement d'une
  partie**, et l'interface est **Deep Fritz 8**.
- Bug trouvé et reproduit chez nous (sous Wine) : la table de
  transposition était allouée dans l'arène générale du moteur,
  limitée à 1 024 Mo et jamais libérée. À `setoption Hash 1024` ou
  plus, le moteur mourait net : « panic: allocation of … bytes
  failed: engine is full », code de sortie 101. À la création du
  moteur, Fritz ne règle pas le Hash : tout va bien. Au lancement
  d'une partie, il applique sa taille de hash — si elle est de
  1 024 Mo ou plus, le moteur meurt pendant le chargement :
  « could not load ». Le Fortran, lui, ne plafonne pas ainsi.
- Correctif : la TT a maintenant sa propre arène (réserve
  d'adresses de 16 384 Mo, pages consommées à l'usage seulement),
  vidée avant chaque redimensionnement — un changement de Hash ne
  cumule plus les anciennes tables.
- Re-vérifié : sous Linux, Hash 2048 puis 4096 puis 64 d'affilée,
  `readyok` et `bestmove` à chaque fois, suite perft « TOUS LES
  TESTS REUSSIS » ; sous Wine, Hash 1024 et 2048 survivent
  (avant : mort immédiate), et la séquence type Fritz complète
  repasse.
- **Confirmé le 16 décembre au soir par Thomas sur son poste du
  travail : la v3 se charge et joue sous Deep Fritz 8 (« Nickel ça
  marche »).** Le « could not load » est réglé.
