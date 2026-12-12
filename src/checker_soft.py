#!/usr/bin/env python3
"""Soft connection checker (trial v0.3) for Waltz figure DB v0.2.

Implements the per-item constraint design proposed 2026-12-03 (source:23):
- next_foot: HARD, exact match required
- position: SOFT, cost matrix (0=same, 1=close, 2=bridge needed, 3=no connection)
- facing_dir: SOFT, up to +/-45 deg allowed (cost 1 per 45 deg), beyond that NG
- floor_zone: REFERENCE only, ignored for connection

Defaults are the proposal values, NOT yet user-confirmed:
- PP -> Closed cost 2 (per proposal table)
- facing tolerance +/-45 deg
These are parameters at the top so the user can change them in one place.

Known-issue variant at_corner_underturned is still excluded from routine search,
as decided 2026-12-03 (data unchanged).
"""
import json, sys
from pathlib import Path

DEG = {"LOD": 0, "DW": 45, "W": 90, "DW_AG": 135, "BLOD": 180,
       "DC_AG": 225, "C": 270, "DC": 315}
# OP is the schema alias for Outside Position
POS_ALIAS = {"OP": "Outside", "Outside": "Outside"}
POS_COST = {
    ("Closed", "Closed"): 0, ("Closed", "Outside"): 1, ("Closed", "PP"): 2, ("Closed", "Fallaway"): 2,
    ("Outside", "Closed"): 1, ("Outside", "Outside"): 0, ("Outside", "PP"): 2, ("Outside", "Fallaway"): 3,
    ("PP", "Closed"): 2, ("PP", "Outside"): 2, ("PP", "PP"): 0, ("PP", "Fallaway"): 1,
    ("Fallaway", "Closed"): 2, ("Fallaway", "Outside"): 3, ("Fallaway", "PP"): 1, ("Fallaway", "Fallaway"): 0,
}
FACING_TOLERANCE_DEG = 45   # tentative, per proposal
FACING_COST_PER_45 = 1

_db = sys.argv[1] if len(sys.argv) > 1 else "../data/waltz/figures.json"
_db_path = Path(_db)
if not _db_path.exists():
    _db_path = Path(__file__).parent / _db
DATA = json.loads(_db_path.read_text(encoding="utf-8"))
FIG = {f["figure_id"]: f for f in DATA["figures"]}


def norm_pos(p):
    return POS_ALIAS.get(p, p)


def angle_ok(f, t):
    turn = t.get("turn_deg", f["turn_deg"])
    return (DEG[t["entry"]["facing_dir"]] + turn) % 360 == DEG[t["exit"]["facing_dir"]]


def facing_diff(a, b):
    d = abs(DEG[a] - DEG[b]) % 360
    return min(d, 360 - d)


def connection(exit_state, entry_state):
    """Return (ok, cost, notes list)."""
    notes = []
    if exit_state["next_foot"] != entry_state["next_foot"]:
        return False, None, [f"ハード違反: 次足 {exit_state['next_foot']} != {entry_state['next_foot']}"]
    pc = POS_COST.get((norm_pos(exit_state["position"]), norm_pos(entry_state["position"])))
    if pc is None:
        return False, None, [f"未知のポジション組: {exit_state['position']} -> {entry_state['position']}"]
    if pc >= 3:
        return False, None, [f"ポジション cost {pc}: 繋がらない ({exit_state['position']} -> {entry_state['position']})"]
    if pc:
        notes.append(f"ポジション調整 cost {pc} ({exit_state['position']} -> {entry_state['position']})")
    fd = facing_diff(exit_state["facing_dir"], entry_state["facing_dir"])
    if fd > FACING_TOLERANCE_DEG:
        return False, None, [f"方位 {fd}deg ズレ: 許容 +/-{FACING_TOLERANCE_DEG}deg を超過 ({exit_state['facing_dir']} -> {entry_state['facing_dir']})"]
    fc = (fd // 45) * FACING_COST_PER_45
    if fc:
        notes.append(f"方位調整 cost {fc} ({fd}deg: {exit_state['facing_dir']} -> {entry_state['facing_dir']})")
    # floor_zone is reference only
    return True, pc + fc, notes


def fmt(f, t):
    return f"{f['name']}（{t['variant']}）"


def check(seq):
    msgs, total, ok = [], 0, True
    chosen = []
    for fid, var in seq:
        f = FIG[fid]
        t = next((x for x in f["transitions"] if x["variant"] == var), f["transitions"][0]) if var else f["transitions"][0]
        chosen.append((f, t))
        if not angle_ok(f, t):
            ok = False; msgs.append(f"角度検算NG: {f['name']} ({t['variant']})")
    for (f1, t1), (f2, t2) in zip(chosen, chosen[1:]):
        c_ok, cost, notes = connection(t1["exit"], t2["entry"])
        if not c_ok:
            ok = False; msgs.append(f"接続NG: {fmt(f1, t1)} -> {fmt(f2, t2)} : " + "; ".join(notes))
        else:
            total += cost
            tag = "接続OK" if cost == 0 else f"接続OK(要調整 cost {cost})"
            msgs.append(f"{tag}: {fmt(f1, t1)} -> {fmt(f2, t2)}" + (f" [{'; '.join(notes)}]" if notes else ""))
    return ok, total, msgs


def all_edges():
    """All directed variant-to-variant edges under soft rules, with costs."""
    edges = []
    for f1 in DATA["figures"]:
        for t1 in f1["transitions"]:
            if not angle_ok(f1, t1):
                continue
            for f2 in DATA["figures"]:
                for t2 in f2["transitions"]:
                    ok, cost, _ = connection(t1["exit"], t2["entry"])
                    if ok:
                        edges.append((cost, f1["name"], t1["variant"], f2["name"], t2["variant"]))
    return edges


def find_routines_soft(start_id, length, limit=5):
    """DFS, lowest total cost first (greedy by sorting successors by cost)."""
    results = []

    def successors(last_exit):
        cands = []
        for f in DATA["figures"]:
            for t in f["transitions"]:
                if t["variant"] == "at_corner_underturned":
                    continue
                if not angle_ok(f, t):
                    continue
                if last_exit is not None:
                    ok, cost, _ = connection(last_exit, t["entry"])
                    if not ok:
                        continue
                else:
                    cost = 0
                cands.append((cost, f, t))
        return sorted(cands, key=lambda x: x[0])

    def dfs(seq, total):
        if len(results) >= limit:
            return
        if len(seq) == length:
            results.append((total, list(seq))); return
        last_exit = seq[-1][1]["exit"] if seq else None
        for cost, f, t in successors(last_exit):
            seq.append((f, t)); dfs(seq, total + cost); seq.pop()
            if len(results) >= limit:
                return

    f0 = FIG[start_id]
    for t in f0["transitions"]:
        if angle_ok(f0, t):
            dfs([(f0, t)], 0)
    return sorted(results, key=lambda x: x[0])


if __name__ == "__main__":
    print(f"DB: {_db} / {len(DATA['figures'])} figures")
    print("=== NG例3つの再判定 (ソフト版) ===")
    for name, seq in [
        ("NG-1 ポジション違反だった例", [("waltz_whisk", None), ("waltz_natural_turn_1_3", None)]),
        ("NG-2 次足違反", [("waltz_natural_turn_1_3", None), ("waltz_reverse_turn_4_6", "standard_from_blod")]),
        ("NG-3 向き違反だった例", [("waltz_natural_turn_4_6", None), ("waltz_natural_turn_1_3", None)]),
    ]:
        ok, total, msgs = check(seq)
        print(f"  {name}: {'OK' if ok else 'NG'} total_cost={total} / {msgs[-1] if msgs else ''}")
    print("\n=== 王道ループ ===")
    loop = [("waltz_natural_turn_1_3", "standard_wall"),
            ("waltz_natural_spin_turn_4_6", "along_side_of_room"),
            ("waltz_reverse_turn_4_6", "after_spin_turn"),
            ("waltz_whisk", "standard_dw"),
            ("waltz_chasse_from_pp", "standard_dw"),
            ("waltz_natural_turn_1_3", "standard_wall")]
    ok, total, msgs = check(loop)
    for m in msgs:
        print(" ", m)
    print(f"  判定: {'OK' if ok else 'NG'} total_cost={total}")

    print("\n=== グラフ統計 (ソフト版 vs 厳密版44) ===")
    edges = all_edges()
    from collections import Counter
    print(f"  ソフト接続 edge 数: {len(edges)} (厳密版: 44)")
    print(f"  コスト別内訳: {dict(sorted(Counter(c for c, *_ in edges).items()))}")
    new = [e for e in edges if e[0] > 0]
    print(f"  うち要調整 (cost>0): {len(new)} 件")
    for cost, n1, v1, n2, v2 in sorted(new):
        print(f"    cost {cost}: {n1}（{v1}） -> {n2}（{v2}）")

    print("\n=== 自動生成: ナチュラルターン1-3から始まる5フィガーの低コスト候補 ===")
    for total, r in find_routines_soft("waltz_natural_turn_1_3", 5):
        print(f"  total_cost {total}: " + " -> ".join(f"{f['name']}（{t['variant']}）" for f, t in r))
