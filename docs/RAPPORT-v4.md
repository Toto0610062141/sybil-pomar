# SYBIL-Pomar v4 — correctif du livre Polyglot et livraison

Date : 25 décembre 2026. Chantier demandé par Thomas le 25 décembre 2026 :
corriger le défaut du livre Polyglot de SYBIL-Pomar (prouvé en phase 5 du
chantier SYBIL-Koka, `RAPPORT-phase5-polyglot.md` §5) et livrer une v4.
Base : SYBIL-Pomar v3 (sources `~/workspace/sybil-pomar-v3-integration/src/`,
préservées intactes — travail sur la copie `~/workspace/sybil-pomar-v4/src/`).
Chaîne : Pomar 0.1.2 (`~/workspace/tools/pomar-0.1.2/`), recettes identiques
au chantier de reconstruction 0.1.2 du 21 décembre 2026.
**Aucune publication GitHub** : la mise en ligne attend le mot de Thomas.

## 1. Le défaut, confirmé dans les sources

`src/uci/book.pmr`, fonction `key_lt` (v3) :

```pomar
fn key_lt(a: u64, b: u64) -> bool {
    return (a ^ 0x8000000000000000) < (b ^ 0x8000000000000000)
}
```

Bascule du bit de poids fort puis comparaison : le tour classique ne vaut
que si la comparaison qui suit est **signée**. Or la comparaison `u64` de
Pomar est **non signée** (prouvé par le comportement du binaire, phase 5
SYBIL-Koka : la simulation « bascule + non signé » reproduit toutes les
observations). Résultat : les clés sont triées dans un ordre « pivoté »
(les clés ≥ 2⁶³ passent avant les autres), et la recherche binaire de
`book_probe` ne retrouve qu'environ la moitié des positions des livres,
qui eux sont triés en non signé ordinaire.

## 2. Audit — aucune autre comparaison du même type

Vérifié dans tous les modules des sources v3 (recherche de motifs par
`grep`, lecture des passages concernés) :

- `0x8000000000000000` : **une seule occurrence** dans tout le code —
  `book.pmr:52`, le défaut lui-même.
- `chess/pgkey.pmr` (clé Polyglot) : aucune comparaison — accumulation
  par XOR des constantes `PG_RANDOM` seulement.
- `search/tt.pmr` (table de transposition) : les clés ne sont comparées
  que par **égalité** (`(kk ^ dd) == key`) ; la politique de remplacement
  compare des profondeurs converties en `int`, pas des clés.
- `chess/nnue.pmr:79` : `if u >= 2147483648 { u = u - 4294967296 }` —
  réinterprétation u32→i32 volontaire et correcte, sans rapport avec un
  tri de clés.
- La **seule recherche binaire** sur des clés triées du code est
  `book_probe` (`book.pmr`) ; `search/syzygy.pmr` est une coquille
  inactive (`tb_max = 0`) des deux côtés.
- Bitboards, Zobrist interne, cache de pions : égalités et opérations
  bit à bit uniquement, aucun ordre sur des `u64`.

Conclusion d'audit : le défaut est unique et localisé ; le correctif
d'une ligne suffit, aucun autre module n'est touché.

## 3. Le correctif et le diff complet v3 → v4

Correctif (`book.pmr`) — comparer les clés brutes en non signé, qui est
l'ordre réel du fichier :

```pomar
fn key_lt(a: u64, b: u64) -> bool {
    return a < b
}
```

Diff total des sources (3 fichiers, intégralement reproduit dans
`tests/diff-v3-v4.txt` de l'atelier) :

- `src/uci/book.pmr` : le correctif ci-dessus (+ commentaire explicatif).
- `src/uci/uci.pmr` : `id name SYBIL-Pomar v3` → `v4`, et la ligne
  `info string SYBIL-Pomar v3 : …` → `v4`.
- `src/main.pmr` : la ligne `version` → `SYBIL-Pomar v4 (…)`.

Rien d'autre : aucun paramètre, aucune constante, aucun comportement.
(Le libellé `Eval v3 (hybride)` de la commande `d` est conservé tel quel :
il nomme le mode d'évaluation hybride hérité de la v3 — fonction
`evaluate_v3` —, pas le nom du moteur ; les commentaires historiques
« v3 » des fragments intégrés sont également inchangés.)

## 4. Porte — couverture du livre, avant / après

Méthode : simulation exacte de `book_probe` (recherche binaire + balayage,
les deux comparateurs) écrite indépendamment (`tests/coverage_sim.py`),
**validée par le fait qu'elle reproduit au nombre près les chiffres
mesurés en phase 5** pour l'ancien comparateur ; puis épreuve sur les
moteurs réels (ci-dessous).

| Livre | Positions distinctes | Trouvées par la v3 | Trouvées par la v4 |
|---|---|---|---|
| SYBIL_MASTER_book.bin (52 029 entrées) | 38 973 | **19 365 (49,7 %)** | **38 973 (100,0 %)** |
| SYBIL_FUSION.bin (117 976 entrées) | 83 245 | **41 727 (50,1 %)** | **83 245 (100,0 %)** |

Épreuve moteur (harnais indépendant `tests/book_engine_test.py` :
python-chess fait foi pour les clés, la légalité et le décodage ;
le tirage pondéré de Pomar — xorshift64, graine 2463534242, inchangée —
est simulé pour prédire chaque coup servi) :

- **v4 + MASTER : 22/22 sondes conformes** (10× position initiale,
  11 lignes d'ouverture, 1 position hors livre) — compte de candidats
  exact et **chaque bestmove prédit juste par la simulation du RNG**.
- **v4 + FUSION : 22/22 conformes** (20× départ, après 1.e4, après
  1.e4 e5 2.♘f3).
- **v3 + MASTER : 22/22 conformes au modèle « pivoté »** — la v3 échoue
  exactement là où le modèle fautif le prédit, ce qui attribue
  l'écart au seul comparateur.
- **Le cas témoin, après 1.e4** (MASTER) : le fichier contient un bloc de
  17 entrées pour cette position ; la v3 n'en trouvait **aucune** (repli
  recherche). La v4 atteint le bloc et sert un coup de livre —
  13 candidats servables (poids > 0 et coup légal), bestmove servi
  dès la première sonde. Sur FUSION, même position : 17 candidats.

## 5. Non-régressions (binaire Linux v4, référence = binaire v3 relancé)

Harnais `tests/regress.py`, échecs : **0**.

- **Perft complet : 577 249 005 nœuds, « TOUS LES TESTS REUSSIS »,
  code retour 0** (242,1 s sur machine partagée).
- **Évaluation classique : 24/24** — `evalfen` de la v4 égale les valeurs
  de référence v2/Fortran sur les 24 positions (la v3 relancée : 24/24
  aussi).
- **Recherche classique** : session UCI ancre (après 1.e4 e5, profondeur
  12) **identique ligne à ligne** à la v3 hors nom et champs temps/nps —
  cp 21, 183 537 nœuds, `bestmove g1f3`.
- **Réseau** : évaluation hybride par la commande `d` sur les 24 positions,
  **24/24 identique à la v3 aux mélanges 65 et 25** ; recherches réseau
  témoins à profondeur 12, identiques au nœud près :
  départ mélange 65 → cp 29, 177 962, d2d4 ; départ mélange 25 → cp 11,
  222 292, d2d4 ; ancre mélange 65 → cp 49, 229 300, d2d4 ; Kiwipete
  mélange 65 → cp −81, 688 728, e2a6.
- **Session UCI diverse** (FEN invalide, coup illégal, `go nodes 5000`,
  `perft 3`, `d`, commande inconnue) : stdout **et** stderr identiques
  à la v3 (hors nom/temps).

## 6. Binaires livrés et vérifications par plateforme

Construits avec Pomar 0.1.2 ; le build Linux est **reproductible à
l'octet près** (deux builds indépendants, même sha256).

| Binaire | Taille | sha256 | Vérifications |
|---|---|---|---|
| `sybil-pomar-v4` (Linux x86-64) | 204 600 o | `d9e5bf085119bcc8da58f2bcbf229e2d48cc12f61f82f43cacae83e05a33a02a` | Toutes les portes du §5 |
| `sybil-pomar-v4.exe` (Windows x86-64) | 423 424 o | `da3f64d37b850ab1481cdc66bc5350301c4b655ddb94806ed3947e08c6da480d` | Sous Wine : `id name SYBIL-Pomar v4`, livre chargé (52 029 entrées), après 1.e4 « 13 coup(s) connu(s) » + coup de livre servi, perft 3 = 8 902, recherche prof. 10 identique au natif (cp 19, 62 531 nœuds, g1f3) |
| `sybil-pomar-v4-arm64` (ARM64, statique musl) | 266 168 o | `4b41e098ad448142dd1cdc3e60c1d6d63666a117cbec272ba870edac6b6a4888` | Sous qemu-aarch64 : version v4, UCI + Hash 1024 accepté, perft 3 = 8 902, suite rapide 15 726 745 nœuds « TOUS LES TESTS REUSSIS », recherche ancre prof. 12 identique (cp 21, 183 537, g1f3), .snn chargé et sonde livre après 1.e4 servie |

ARM64 : ELF 64-bit AArch64 EXEC, **lié statiquement en musl** (zig cc
`-target aarch64-linux-musl` via le wrapper `cc-arm64-stack.sh` des
v2/v3, copié dans l'atelier), strippé, **aucun segment INTERP** —
jamais de glibc, comme exigé pour Android.

Note d'environnement ARM : avec le plafond `ulimit -v` de 100 Gio du
script de vérification du 21 décembre, qemu refuse la réservation de
l'arène TT pour ce binaire (panique `main.pmr:31`) — l'empreinte
virtuelle totale (qemu + arènes du moteur, 16 Gio pour la TT seule)
passe juste au-dessus du plafond là où la v3 passait juste en dessous.
Sans ce plafond artificiel, le même binaire passe **toutes** les
vérifications ci-dessus. C'est un plafond du harnais d'émulation, pas
une exigence du binaire sur un appareil réel ; il est signalé pour
éviter qu'un futur test ne le confonde avec un défaut du moteur.

## 7. Limites honnêtes

- Windows : vérifié **sous Wine seulement** ; Deep Fritz sur vrai
  Windows reste la porte finale de Thomas.
- ARM64 : vérifié **sous qemu-aarch64 seulement** ; l'import et une
  partie sur son vrai téléphone restent sa porte finale.
- Aucun match de force : le correctif ne change ni l'évaluation ni la
  recherche ; il rend seulement le livre joignable à 100 %. L'effet en
  parties (le moteur jouera désormais ses coups de livre sur toutes les
  positions couvertes, y compris celles que la v3 manquait) n'est pas
  mesuré ici.
- Aucune publication GitHub faite ni préparée au-delà de cette archive.

## 8. Contenu de l'archive `SYBIL-Pomar-v4.zip`

- Les trois binaires ci-dessus + `elite-leela-v2-corrige.snn` (le fichier
  de poids de la v3, inchangé — empreinte md5 `3372a67a…`, à charger via
  l'option UCI `LeelaWeights` pour le mode hybride).
- `src/` : les sources v4 complètes (le diff du §3 s'y vérifie).
- `README.md` et le présent rapport.
