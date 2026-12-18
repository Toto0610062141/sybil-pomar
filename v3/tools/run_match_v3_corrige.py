#!/usr/bin/env python3
"""Match v3 corrigée (.snn écrêté, LeelaBlend 25) contre v2.

Protocole (celui du match v1-v2, adapté) : 20 ouvertures imposées, chacune
jouée dans les deux couleurs = 40 parties ; 200 ms/coup ; OwnBook false des
deux côtés ; arbitre python-chess ; journal JSONL reprenable ; PGN écrit à
la fin depuis le journal.
Usage : run_match_v3_corrige.py <snn> <journal.jsonl> <sortie.pgn>
"""
import json
import math
import os
import subprocess
import sys

import chess
import chess.pgn

V2 = "/home/hatch/workspace/goals/sybil-pomar-v2/files/sybil-pomar-v2"
V3 = "/home/hatch/workspace/sybil-pomar-v3-integration/sybil-pomar-v3"
ROOT = "/home/hatch/workspace/sybil-pomar-v3-integration"

OPENINGS = [
    "e2e4 e7e5 g1f3 b8c6 f1b5 a7a6",
    "e2e4 e7e5 g1f3 b8c6 d2d4 e5d4",
    "e2e4 c7c5 g1f3 d7d6 d2d4 c5d4",
    "e2e4 c7c5 c2c3 g8f6 e4e5 f6d5",
    "e2e4 e7e6 d2d4 d7d5 b1c3 g8f6",
    "e2e4 c7c6 d2d4 d7d5 b1c3 d5e4",
    "e2e4 d7d6 d2d4 g8f6 b1c3 g7g6",
    "e2e4 g7g6 d2d4 f8g7 b1c3 d7d6",
    "d2d4 d7d5 c2c4 e7e6 b1c3 g8f6",
    "d2d4 d7d5 c2c4 c7c6 g1f3 g8f6",
    "d2d4 g8f6 c2c4 g7g6 b1c3 f8g7",
    "d2d4 g8f6 c2c4 e7e6 g1f3 d7d5",
    "d2d4 f7f5 g1f3 g8f6 g2g3 e7e6",
    "c2c4 e7e5 b1c3 g8f6 g1f3 b8c6",
    "c2c4 c7c5 b1c3 b8c6 g2g3 g7g6",
    "g1f3 d7d5 g2g3 g8f6 f1g2 e7e6",
    "e2e4 e7e5 f1c4 g8f6 d2d3 c7c6",
    "e2e4 d7d5 e4d5 d8d5 b1c3 d5a5",
    "d2d4 b8c6 e2e4 e7e5 d4d5 c6e7",
    "e2e4 c7c5 b1c3 b8c6 g2g3 g7g6",
]
MOVETIME = 200


class Engine:
    def __init__(self, path, options):
        self.p = subprocess.Popen([path], stdin=subprocess.PIPE,
                                  stdout=subprocess.PIPE, text=True, bufsize=1)
        self.send("uci")
        self.wait_for("uciok")
        for opt in options:
            self.send(opt)
        self.send("isready")
        self.wait_for("readyok")

    def send(self, s):
        self.p.stdin.write(s + "\n")
        self.p.stdin.flush()

    def wait_for(self, token):
        while True:
            line = self.p.stdout.readline()
            if not line:
                raise RuntimeError("moteur mort")
            if token in line:
                return line

    def bestmove(self, board, movetime):
        self.send("position fen " + board.fen())
        self.send(f"go movetime {movetime}")
        while True:
            line = self.p.stdout.readline()
            if not line:
                raise RuntimeError("moteur mort pendant go")
            if line.startswith("bestmove"):
                return line.split()[1]

    def close(self):
        try:
            self.send("quit")
            self.p.wait(timeout=5)
        except Exception:
            self.p.kill()


def play_game(idx, opening_idx, v3_white, snn):
    board = chess.Board()
    moves_uci = []
    for u in OPENINGS[opening_idx].split():
        board.push_uci(u)
        moves_uci.append(u)
    e_v3 = Engine(V3, ["setoption name OwnBook value false",
                       "setoption name LeelaBlend value 25",
                       "setoption name LeelaWeights value " + snn])
    e_v2 = Engine(V2, ["setoption name OwnBook value false"])
    engines = {True: e_v3 if v3_white else e_v2,
               False: e_v2 if v3_white else e_v3}
    try:
        plies = len(moves_uci)
        while not board.is_game_over(claim_draw=True) and plies < 400:
            mv_uci = engines[board.turn].bestmove(board, MOVETIME)
            mv = chess.Move.from_uci(mv_uci)
            if mv not in board.legal_moves:
                return {"game": idx, "opening": opening_idx, "v3_white": v3_white,
                        "result": "illegal", "plies": plies, "bad_move": mv_uci,
                        "fen": board.fen(), "moves": moves_uci}
            board.push(mv)
            moves_uci.append(mv_uci)
            plies += 1
        outcome = board.outcome(claim_draw=True)
        res = "1/2" if (outcome is None or outcome.winner is None) else \
            ("1" if (outcome.winner == chess.WHITE) == v3_white else "0")
        return {"game": idx, "opening": opening_idx, "v3_white": v3_white,
                "result": res, "plies": plies,
                "termination": str(outcome.termination) if outcome else "cap400",
                "moves": moves_uci}
    finally:
        e_v3.close()
        e_v2.close()


def main():
    snn, journal, pgn_out = sys.argv[1], sys.argv[2], sys.argv[3]
    done = {}
    if os.path.exists(journal):
        for line in open(journal):
            r = json.loads(line)
            done[r["game"]] = r
    pairs = [(oi, w) for oi in range(len(OPENINGS)) for w in (True, False)]
    for idx, (oi, v3_white) in enumerate(pairs):
        if idx in done:
            continue
        r = play_game(idx, oi, v3_white, snn)
        with open(journal, "a") as f:
            f.write(json.dumps(r) + "\n")
        done[idx] = r
        print(f"partie {idx} (ouv. {oi}, v3 {'B' if v3_white else 'N'}) -> "
              f"{r['result']} ({r['plies']} demi-coups)", flush=True)
    rs = [done[i] for i in sorted(done)]
    with open(pgn_out, "w", encoding="utf-8") as f:
        for r in rs:
            g = chess.pgn.Game()
            g.headers["Event"] = "Match SYBIL-Pomar v3 corrigee (blend 25) vs v2"
            g.headers["White"] = "SYBIL-Pomar v3" if r["v3_white"] else "SYBIL-Pomar v2"
            g.headers["Black"] = "SYBIL-Pomar v2" if r["v3_white"] else "SYBIL-Pomar v3"
            g.headers["Result"] = {"1": "1-0" if r["v3_white"] else "0-1",
                                   "0": "0-1" if r["v3_white"] else "1-0",
                                   "1/2": "1/2-1/2"}.get(r["result"], "*")
            node = g
            for u in r["moves"]:
                node = node.add_variation(chess.Move.from_uci(u))
            f.write(str(g) + "\n\n")
    pts = sum(1.0 if r["result"] == "1" else 0.5 if r["result"] == "1/2" else 0.0 for r in rs)
    n = len(rs)
    score = pts / n
    var = sum(((1.0 if r["result"] == "1" else 0.5 if r["result"] == "1/2" else 0.0) - score) ** 2 for r in rs) / max(n - 1, 1)
    se = math.sqrt(var / n)
    lo, hi = max(0.0, score - 1.96 * se), min(1.0, score + 1.96 * se)

    def elo(p):
        p = min(max(p, 1e-9), 1 - 1e-9)
        return -400 * math.log10(1 / p - 1)
    print(f"\nSCORE v3 : {pts}/{n} ({score * 100:.1f} %)")
    print(f"Elo estime : {elo(score):+.0f}  IC95 [{elo(lo):+.0f} ; {elo(hi):+.0f}] (approx. normale)")


if __name__ == "__main__":
    main()
