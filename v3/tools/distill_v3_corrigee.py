#!/usr/bin/env python3
"""
SYBIL-Pomar v3 — Pipeline de distillation CallOn84/LeelaNets -> SNN3 (.snn)
==========================================================================
Convertit les réseaux Lc0 du dépôt https://github.com/CallOn84/LeelaNets :
  - Nets/Elite Leela/Elite-Leela-v2-128x10x8h-1704000.pb.gz  (kind = 1)
  - Nets/Elite Leela/Elite-Leela-v1-128x10b-200000.pb.gz     (kind = 2)
  - Nets/Maia 2200/maia-2200.pb.gz                          (kind = 3)

En un fichier binaire compact SNN3 (~295 Ko) lisible directement par
SYBIL-Pomar v3 (CPU pur, zéro dépendance CUDA/ONNX à l'exécution) :
  1. Échantillonne des positions depuis PGN (ex: match/match-v1-v2.pgn + Lichess Elite)
  2. Interroge lc0 (--weights=<net>.pb.gz --nodes=1 --show-wdl --verbose-move-stats)
     pour extraire la tête Value (WDL -> cp) et la tête Policy (priors P%)
  3. Entraîne un NNUE 768 -> 128 -> 1 (SCReLU) sur la valeur absolue de Leela
     (cible sigmoïde(cp/400), cp du point de vue du camp au trait) et agrège
     la table de politique 12 x 64 x 64. [Correction v3.1 : le docstring
     d'origine parlait d'un « résidu (Value_Leela - HCE) » que le code
     n'a jamais calculé.]
  4. Quantifie en i16 (QA=255, QB=64) et écrit le binaire SNN3.

Usage :
  python3 tools/distill_leelanets.py \
    --lc0 ./lc0 \
    --weights Nets/Elite\ Leela/Elite-Leela-v2-128x10x8h-1704000.pb.gz \
    --pgn match/match-v1-v2.pgn \
    --out elite-leela-v2.snn \
    --kind 1
"""

import argparse
import math
import re
import struct
import subprocess
from pathlib import Path
from typing import Dict, List, Tuple

import chess
import chess.pgn
import numpy as np

try:
    import torch
    import torch.nn as nn
except ImportError:
    torch = None

_UCI_RE = re.compile(r"^[a-h][1-8][a-h][1-8][qrbn]?$")

NN_IN = 768
NN_HIDDEN = 128
NN_QA = 255
NN_QB = 64
NN_SCALE = 400


def board_to_features(board: chess.Board) -> Tuple[np.ndarray, np.ndarray]:
    """Encode une position en vecteurs binaires (White POV, Black POV) de taille 768."""
    fw = np.zeros(NN_IN, dtype=np.float32)
    fb = np.zeros(NN_IN, dtype=np.float32)
    piece_map = {
        chess.PAWN: 0, chess.KNIGHT: 1, chess.BISHOP: 2,
        chess.ROOK: 3, chess.QUEEN: 4, chess.KING: 5,
    }
    for sq, piece in board.piece_map().items():
        pt = piece_map[piece.piece_type]
        c = 0 if piece.color == chess.WHITE else 1
        fw[(c * 6 + pt) * 64 + sq] = 1.0
        fb[((1 - c) * 6 + pt) * 64 + (sq ^ 56)] = 1.0
    return fw, fb


def query_lc0_teacher(lc0_bin: str, weights: str, fens: List[str],
                      cache_fh=None, already: int = 0) -> List[Tuple[str, float, Dict[str, float]]]:
    """Interroge lc0 à 1 nœud (évaluation réseau pur Value + Policy) pour chaque FEN.

    Reprise (ajout reprise 18 déc.) : chaque position interrogée est écrite
    immédiatement dans le fichier cache (une ligne JSON par position, flush
    à chaque ligne), pour qu'un arrêt brutal du processus ne perde que la
    position en cours, pas tout le corpus déjà interrogé.
    """
    import json as _json
    proc = subprocess.Popen(
        [lc0_bin, f"--weights={weights}", "--verbose-move-stats", "--show-wdl"],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.DEVNULL,
        text=True,
        bufsize=1,
    )
    assert proc.stdin and proc.stdout
    proc.stdin.write("uci\nisready\n")
    proc.stdin.flush()
    while True:
        line = proc.stdout.readline().strip()
        if line == "readyok":
            break

    dataset: List[Tuple[str, float, Dict[str, float]]] = []
    for i, fen in enumerate(fens):
        proc.stdin.write(f"position fen {fen}\ngo nodes 1\n")
        proc.stdin.flush()
        cp_val = 0.0
        priors: Dict[str, float] = {}
        while True:
            line = proc.stdout.readline().strip()
            if line.startswith("info string") and "(P:" in line:
                parts = line.split()
                mv_uci = parts[2]
                # Correctif : lc0 émet aussi une ligne récapitulative
                # « info string node (...) (P: 0.00%) » qui n'est pas un coup.
                # Ne garder que les jetons au format UCI strict.
                if not _UCI_RE.match(mv_uci):
                    continue
                p_str = line.split("(P:")[1].split("%")[0].strip()
                priors[mv_uci] = float(p_str) / 100.0
            elif "score cp" in line:
                toks = line.split()
                idx = toks.index("cp")
                cp_val = float(toks[idx + 1])
            elif line.startswith("bestmove"):
                break
        dataset.append((fen, cp_val, priors))
        if cache_fh is not None:
            cache_fh.write(_json.dumps([fen, cp_val, priors]) + "\n")
            cache_fh.flush()
        if (already + i + 1) % 1000 == 0:
            print(f"  lc0 : {already + i + 1} positions interrogées", flush=True)

    proc.stdin.write("quit\n")
    proc.stdin.flush()
    proc.wait()
    return dataset


def load_teacher_cache(cache_path: Path, fens: List[str]) -> List[Tuple[str, float, Dict[str, float]]]:
    """Relit le cache d'interrogation lc0 ; ne garde que le préfixe dont les
    FEN correspondent exactement, dans le même ordre, aux positions du corpus."""
    import json as _json
    cached: List[Tuple[str, float, Dict[str, float]]] = []
    if not cache_path.exists():
        return cached
    for line in cache_path.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        fen, cp_val, priors = _json.loads(line)
        if len(cached) >= len(fens) or fens[len(cached)] != fen:
            break
        cached.append((fen, float(cp_val), {k: float(v) for k, v in priors.items()}))
    return cached


FORMAT_VERSION = 4  # v4 : OUT_B en i32 (v3 : i16, écrêtage silencieux si |biais| > 2,008)


def _quantize_i16(values: np.ndarray, scale: float, name: str) -> np.ndarray:
    """Quantifie en i16 en SIGNALANT tout écrêtage (jamais silencieux)."""
    raw = np.round(values * scale)
    n_clip = int(np.count_nonzero((raw < -32767) | (raw > 32767)))
    if n_clip:
        print(f"  [WARN] {name} : {n_clip} valeur(s) écrêtée(s) vers i16 "
              f"(plage brute {raw.min():.0f}..{raw.max():.0f})")
    return np.clip(raw, -32767, 32767).astype("<i2")


def export_snn3(
    out_path: Path,
    kind: int,
    ft_w: np.ndarray,
    ft_b: np.ndarray,
    out_w: np.ndarray,
    out_b: float,
    policy_table: np.ndarray,
) -> None:
    """Écrit le fichier binaire SNN3 (format v4) lu par src/chess/nnue.pmr et policy.pmr."""
    assert ft_w.shape == (NN_IN, NN_HIDDEN), ft_w.shape
    assert ft_b.shape == (NN_HIDDEN,), ft_b.shape
    assert out_w.shape == (2 * NN_HIDDEN,), out_w.shape
    assert policy_table.size == 12 * 64 * 64, policy_table.size
    q_ft_w = _quantize_i16(ft_w, NN_QA, "FT_W")
    q_ft_b = _quantize_i16(ft_b, NN_QA, "FT_B")
    q_out_w = _quantize_i16(out_w, NN_QB, "OUT_W")
    # CORRECTION (point (b)) : le biais de sortie vaut biais * QA * QB = biais * 16320.
    # En i16 (format v3), tout |biais| > 2,008 était écrêté en silence.
    # Format v4 : i32 signé, exact pour |biais| < 131 072.
    q_out_b = int(round(out_b * NN_QA * NN_QB))
    assert -2**31 <= q_out_b < 2**31
    q_pol = _quantize_i16(policy_table.reshape(-1), 1, "POLICY")

    with open(out_path, "wb") as f:
        f.write(b"SNN3")
        f.write(struct.pack("<IIII", FORMAT_VERSION, NN_HIDDEN, NN_QA, kind))
        f.write(q_ft_w.tobytes())
        f.write(q_ft_b.tobytes())
        f.write(q_out_w.tobytes())
        f.write(struct.pack("<i", q_out_b))
        f.write(q_pol.tobytes())
    print(f"[OK] SNN3 v{FORMAT_VERSION} exporté : {out_path} ({out_path.stat().st_size:,} octets)")


def main() -> None:
    ap = argparse.ArgumentParser(description="Distille CallOn84/LeelaNets vers SYBIL-Pomar v3 (.snn)")
    ap.add_argument("--lc0", required=True, help="Chemin vers l'exécutable lc0")
    ap.add_argument("--weights", required=True, help="Fichier .pb.gz (Elite Leela v2 / v1 / Maia 2200)")
    ap.add_argument("--pgn", required=True, help="Corpus PGN de positions d'entraînement")
    ap.add_argument("--out", default="elite-leela-v2.snn", help="Sortie binaire SNN3")
    ap.add_argument("--kind", type=int, default=1, choices=[1, 2, 3], help="1=EliteV2, 2=EliteV1, 3=Maia2200")
    ap.add_argument("--max-pos", type=int, default=50000, help="Nombre max de positions")
    ap.add_argument("--epochs", type=int, default=30, help="Époques d'entraînement PyTorch")
    args = ap.parse_args()

    # 1. Extraction des FEN non-tactiques depuis le PGN
    fens: List[str] = []
    with open(args.pgn, encoding="utf-8", errors="ignore") as f:
        while len(fens) < args.max_pos:
            game = chess.pgn.read_game(f)
            if game is None:
                break
            board = game.board()
            for ply, mv in enumerate(game.mainline_moves()):
                board.push(mv)
                if ply >= 8 and not board.is_check() and len(fens) < args.max_pos:
                    fens.append(board.fen())

    print(f"[1/3] {len(fens)} positions extraites, interrogation de LeelaNet ({args.weights})...", flush=True)
    # Reprise : cache JSONL à côté du .snn visé (une ligne par position).
    cache_path = Path(str(args.out) + ".teacher.jsonl")
    teacher = load_teacher_cache(cache_path, fens)
    if teacher:
        print(f"  reprise : {len(teacher)} positions déjà interrogées retrouvées dans {cache_path}", flush=True)
    if len(teacher) < len(fens):
        # Réécrire le cache avec le seul préfixe valide, puis appendre.
        import json as _json
        with open(cache_path, "w", encoding="utf-8") as fh:
            for fen, cp_val, priors in teacher:
                fh.write(_json.dumps([fen, cp_val, priors]) + "\n")
        with open(cache_path, "a", encoding="utf-8") as cache_fh:
            teacher += query_lc0_teacher(args.lc0, args.weights, fens[len(teacher):],
                                         cache_fh=cache_fh, already=len(teacher))
    print(f"[1/3] {len(teacher)} positions interrogées au total.", flush=True)

    # 2. Agrégation de la table de politique 12 x 64 x 64 (log-odds quantifiés)
    pol_sum = np.zeros((12, 64, 64), dtype=np.float64)
    pol_cnt = np.zeros((12, 64, 64), dtype=np.float64)
    pmap = {chess.PAWN: 0, chess.KNIGHT: 1, chess.BISHOP: 2, chess.ROOK: 3, chess.QUEEN: 4, chess.KING: 5}

    for fen, _cp, priors in teacher:
        b = chess.Board(fen)
        for uci, prob in priors.items():
            if not _UCI_RE.match(uci):
                continue  # pseudo-clé « node » des anciens caches lc0
            mv = chess.Move.from_uci(uci)
            piece = b.piece_at(mv.from_square)
            if piece is None:
                continue
            pc_idx = (0 if piece.color == chess.WHITE else 6) + pmap[piece.piece_type]
            logit = math.log(max(prob, 1e-4) / max(1.0 - prob, 1e-4)) * 900.0
            pol_sum[pc_idx, mv.from_square, mv.to_square] += logit
            pol_cnt[pc_idx, mv.from_square, mv.to_square] += 1.0

    policy_table = np.where(pol_cnt > 0, pol_sum / np.maximum(pol_cnt, 1.0), 0.0)

    # 3. Entraînement NNUE 768 -> 128 -> 1 (SCReLU) sur les cibles WDL/cp de LeelaNet
    if torch is None:
        raise SystemExit("PyTorch requis pour l'entraînement NNUE (pip install torch python-chess numpy).")

    # RECETTE CORRIGÉE (décision Thomas, 18 déc. 2026, 7h59) :
    #  - cibles écrêtées à +/-1000 cp avant conversion sigmoïde ;
    #  - entraînement par mini-lots avec jeu de validation séparé (1/10,
    #    déterministe : positions d'indice multiple de 10).
    CLIP_CP = 1000.0
    print(f"[2/3] Entraînement NNUE 768->{NN_HIDDEN}->1 sur {len(teacher)} positions ({args.epochs} époques, mini-lots, cibles écrêtées à ±{CLIP_CP:.0f} cp)...")
    torch.manual_seed(20261217)
    ft = nn.Linear(NN_IN, NN_HIDDEN)
    out_layer = nn.Linear(NN_HIDDEN * 2, 1)
    opt = torch.optim.AdamW(list(ft.parameters()) + list(out_layer.parameters()), lr=2e-3, weight_decay=1e-4)

    xs_stm, xs_opp, ys = [], [], []
    n_clipped = 0
    for fen, cp, _ in teacher:
        b = chess.Board(fen)
        fw, fb = board_to_features(b)
        if b.turn == chess.WHITE:
            xs_stm.append(fw); xs_opp.append(fb)
        else:
            xs_stm.append(fb); xs_opp.append(fw)
        if abs(cp) > CLIP_CP:
            n_clipped += 1
        cp_c = max(-CLIP_CP, min(CLIP_CP, cp))
        ys.append(1.0 / (1.0 + math.exp(-cp_c / 400.0)))
    print(f"  cibles écrêtées : {n_clipped}/{len(teacher)} positions à |cp| > {CLIP_CP:.0f}", flush=True)

    t_stm = torch.tensor(np.array(xs_stm))
    t_opp = torch.tensor(np.array(xs_opp))
    t_y = torch.tensor(np.array(ys, dtype=np.float32)).unsqueeze(1)
    val_idx = torch.tensor([i for i in range(len(teacher)) if i % 10 == 0])
    tr_idx = torch.tensor([i for i in range(len(teacher)) if i % 10 != 0])
    print(f"  répartition : {len(tr_idx)} entraînement / {len(val_idx)} validation", flush=True)

    def _forward(idx):
        h1 = torch.clamp(ft(t_stm[idx]), 0.0, 1.0).pow(2)
        h2 = torch.clamp(ft(t_opp[idx]), 0.0, 1.0).pow(2)
        return torch.sigmoid(out_layer(torch.cat([h1, h2], dim=1)))

    BATCH = 256
    g = torch.Generator().manual_seed(20261218)
    for ep in range(args.epochs):
        perm = tr_idx[torch.randperm(len(tr_idx), generator=g)]
        tot, nb = 0.0, 0
        for s in range(0, len(perm), BATCH):
            idx = perm[s:s + BATCH]
            opt.zero_grad()
            loss = nn.functional.mse_loss(_forward(idx), t_y[idx])
            loss.backward()
            opt.step()
            tot += loss.item() * len(idx); nb += len(idx)
        if (ep + 1) % 5 == 0 or ep == 0:
            with torch.no_grad():
                vloss = nn.functional.mse_loss(_forward(val_idx), t_y[val_idx]).item()
            print(f"  époque {ep + 1:02d}/{args.epochs} — loss train = {tot / nb:.6f} — loss validation = {vloss:.6f}", flush=True)

    print("[3/3] Quantification int16 et export SNN3...")
    export_snn3(
        Path(args.out),
        args.kind,
        ft.weight.detach().numpy().T,
        ft.bias.detach().numpy(),
        out_layer.weight.detach().numpy().squeeze(0),
        float(out_layer.bias.detach().item()),
        policy_table.reshape(-1),
    )


if __name__ == "__main__":
    main()
