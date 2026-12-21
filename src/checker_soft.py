#!/usr/bin/env python3
"""Soft connection checker for the minimal Waltz figure data.

Per-item constraints:
- foot (out_foot -> in_foot): HARD, exact match required
- position (out_pos -> in_pos): SOFT, cost matrix
  (0=same, 1=close, 2=bridge needed, 3=no connection)
- alignment (out_alignment -> in_alignment): SOFT, up to +/-45 deg allowed
  (cost 1 per 45 deg), beyond that NG
- zone: REFERENCE only, ignored for connection

Defaults are tentative proposal values, not yet finally decided:
- PP -> Closed cost 2
- alignment tolerance +/-45 deg
These are parameters at the top so they can be changed in one place.

Records with a known issue (`issue`) are excluded from routine search.
When a record carries alignment_change, the checker verifies that
(in_alignment + alignment_change) % 360 == out_alignment.
"""
import json
import sys
from collections import Counter
from pathlib import Path

DEG = {"LOD": 0, "DW": 45, "W": 90, "DW_AG": 135, "BLOD": 180,
       "DC_AG": 225, "C": 270, "DC": 315}
# OP is an alias for Outside Position
POS_ALIAS = {"OP": "Outside", "Outside": "Outside"}
POS_COST = {
    ("Closed", "Closed"): 0, ("Closed", "Outside"): 1, ("Closed", "PP"): 2, ("Closed", "Fallaway"): 2,
    ("Outside", "Closed"): 1, ("Outside", "Outside"): 0, ("Outside", "PP"): 2, ("Outside", "Fallaway"): 3,
    ("PP", "Closed"): 2, ("PP", "Outside"): 2, ("PP", "PP"): 0, ("PP", "Fallaway"): 1,
    ("Fallaway", "Closed"): 2, ("Fallaway", "Outside"): 3, ("Fallaway", "PP"): 1, ("Fallaway", "Fallaway"): 0,
}
ALIGNMENT_TOLERANCE_DEG = 45   # tentative, per proposal
ALIGNMENT_COST_PER_45 = 1

_db = sys.argv[1] if len(sys.argv) > 1 else "../data/waltz/figures.json"
_db_path = Path(_db)
if not _db_path.exists():
    _db_path = Path(__file__).parent / _db
DATA = json.loads(_db_path.read_text(encoding="utf-8"))
FIG = {f["id"]: f for f in DATA["figures"]}


def norm_pos(p):
    return POS_ALIAS.get(p, p)


def angle_ok(f):
    if "alignment_change" not in f:
        return True
    return (DEG[f["in_alignment"]] + f["alignment_change"]) % 360 == DEG[f["out_alignment"]]


def alignment_diff(a, b):
    d = abs(DEG[a] - DEG[b]) % 360
    return min(d, 360 - d)


def connection(prev, nxt):
    """Return (ok, cost, notes list) for prev's exit -> nxt's entry."""
    notes = []
    if prev["out_foot"] != nxt["in_foot"]:
        return False, None, [f"ハード違反: 次足 {prev['out_foot']} != {nxt['in_foot']}"]
    pc = POS_COST.get((norm_pos(prev["out_pos"]), norm_pos(nxt["in_pos"])))
    if pc is None:
        return False, None, [f"未知のポジション組: {prev['out_pos']} -> {nxt['in_pos']}"]
    if pc >= 3:
        return False, None, [f"ポジション cost {pc}: 繋がらない ({prev['out_pos']} -> {nxt['in_pos']})"]
    if pc:
        notes.append(f"ポジション調整 cost {pc} ({prev['out_pos']} -> {nxt['in_pos']})")
    fd = alignment_diff(prev["out_alignment"], nxt["in_alignment"])
    if fd > ALIGNMENT_TOLERANCE_DEG:
        return False, None, [
            f"アライメント {fd}deg ズレ: 許容 +/-{ALIGNMENT_TOLERANCE_DEG}deg を超過 "
            f"({prev['out_alignment']} -> {nxt['in_alignment']})"
        ]
    fc = (fd // 45) * ALIGNMENT_COST_PER_45
    if fc:
        notes.append(f"アライメント調整 cost {fc} ({fd}deg: {prev['out_alignment']} -> {nxt['in_alignment']})")
    # zone is reference only
    return True, pc + fc, notes


def check(seq):
    """seq: list of figure record ids. Returns (ok, total_cost, messages)."""
    msgs, total, ok = [], 0, True
    chosen = [FIG[fid] for fid in seq]
    for f in chosen:
        if not angle_ok(f):
            ok = False
            msgs.append(f"角度検算NG: {f['name']}")
    for prev, nxt in zip(chosen, chosen[1:]):
        c_ok, cost, notes = connection(prev, nxt)
        if not c_ok:
            ok = False
            msgs.append(f"接続NG: {prev['name']} -> {nxt['name']} : " + "; ".join(notes))
        else:
            total += cost
            tag = "接続OK" if cost == 0 else f"接続OK(要調整 cost {cost})"
            msgs.append(f"{tag}: {prev['name']} -> {nxt['name']}"
                        + (f" [{'; '.join(notes)}]" if notes else ""))
    return ok, total, msgs


def all_edges():
    """All directed record-to-record edges under soft rules, with costs."""
    edges = []
    for prev in DATA["figures"]:
        if not angle_ok(prev):
            continue
        for nxt in DATA["figures"]:
            ok, cost, _ = connection(prev, nxt)
            if ok:
                edges.append((cost, prev["name"], nxt["name"]))
    return edges


def find_routines_soft(start_id, length, limit=5):
    """DFS, lowest total cost first (greedy by sorting successors by cost)."""
    results = []

    def successors(last):
        cands = []
        for f in DATA["figures"]:
            if "issue" in f:
                continue
            if not angle_ok(f):
                continue
            if last is not None:
                ok, cost, _ = connection(last, f)
                if not ok:
                    continue
            else:
                cost = 0
            cands.append((cost, f))
        return sorted(cands, key=lambda x: x[0])

    def dfs(seq, total):
        if len(results) >= limit:
            return
        if len(seq) == length:
            results.append((total, list(seq)))
            return
        last = seq[-1] if seq else None
        for cost, f in successors(last):
            seq.append(f)
            dfs(seq, total + cost)
            seq.pop()
            if len(results) >= limit:
                return

    start = FIG[start_id]
    if angle_ok(start) and "issue" not in start:
        dfs([start], 0)
    return sorted(results, key=lambda x: x[0])


if __name__ == "__main__":
    print(f"DB: {_db} / {len(DATA['figures'])} records")
    print("=== NG例3つの再判定 (ソフト版) ===")
    for name, seq in [
        ("NG-1 ポジション違反だった例", ["waltz_whisk", "waltz_natural_turn_1_3"]),
        ("NG-2 次足違反", ["waltz_natural_turn_1_3",
                            "waltz_reverse_turn_4_6__standard_from_blod"]),
        ("NG-3 向き違反だった例", ["waltz_natural_turn_4_6", "waltz_natural_turn_1_3"]),
    ]:
        ok, total, msgs = check(seq)
        print(f"  {name}: {'OK' if ok else 'NG'} total_cost={total} / {msgs[-1] if msgs else ''}")

    print("\n=== 王道ループ ===")
    loop = [
        "waltz_natural_turn_1_3",
        "waltz_natural_spin_turn_4_6__along_side_of_room",
        "waltz_reverse_turn_4_6__after_spin_turn",
        "waltz_whisk",
        "waltz_chasse_from_pp",
        "waltz_natural_turn_1_3",
    ]
    ok, total, msgs = check(loop)
    for m in msgs:
        print(" ", m)
    print(f"  判定: {'OK' if ok else 'NG'} total_cost={total}")

    print("\n=== グラフ統計 (ソフト版 vs 厳密版44) ===")
    edges = all_edges()
    print(f"  ソフト接続 edge 数: {len(edges)} (厳密版: 44)")
    print(f"  コスト別内訳: {dict(sorted(Counter(c for c, *_ in edges).items()))}")
    new = [e for e in edges if e[0] > 0]
    print(f"  うち要調整 (cost>0): {len(new)} 件")
    for cost, n1, n2 in sorted(new):
        print(f"    cost {cost}: {n1} -> {n2}")

    print("\n=== 自動生成: ナチュラルターン1-3から始まる5フィガーの低コスト候補 ===")
    for total, r in find_routines_soft("waltz_natural_turn_1_3", 5):
        print(f"  total_cost {total}: " + " -> ".join(f["name"] for f in r))
