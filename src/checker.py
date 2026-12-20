#!/usr/bin/env python3
"""Strict connection checker for the minimal Waltz figure data.

Each record is one figure or variation with a flat entry/exit state:
- entry: in_foot / in_pos / in_alignment
- exit: out_foot / out_pos / out_alignment

A figure can follow another when the previous exit matches the next entry.
When a record carries alignment_change, the checker also verifies that
(in_alignment + alignment_change) % 360 == out_alignment. Records without
alignment_change do not store the winding of the turn, so there is no
separate angle value to verify for them.
"""
import json
import sys
from pathlib import Path

DEG = {"LOD": 0, "DW": 45, "W": 90, "DW_AG": 135, "BLOD": 180,
       "DC_AG": 225, "C": 270, "DC": 315}
ENTRY_KEYS = ("in_foot", "in_pos", "in_alignment")
EXIT_KEYS = ("out_foot", "out_pos", "out_alignment")

_db = sys.argv[1] if len(sys.argv) > 1 else "../data/waltz/figures.json"
_db_path = Path(_db)
if not _db_path.exists():
    _db_path = Path(__file__).parent / _db
DATA = json.loads(_db_path.read_text(encoding="utf-8"))
FIG = {f["id"]: f for f in DATA["figures"]}


def angle_ok(f):
    """Verify the stored alignment change, when the record carries one."""
    if "alignment_change" not in f:
        return True
    return (DEG[f["in_alignment"]] + f["alignment_change"]) % 360 == DEG[f["out_alignment"]]


def connection_diffs(prev, nxt):
    return [(exit_key, entry_key)
            for exit_key, entry_key in zip(EXIT_KEYS, ENTRY_KEYS)
            if prev[exit_key] != nxt[entry_key]]


def check(seq):
    """seq: list of figure record ids. Returns (ok, messages)."""
    msgs, ok = [], True
    chosen = [FIG[fid] for fid in seq]
    for f in chosen:
        if not angle_ok(f):
            ok = False
            msgs.append(f"角度検算NG: {f['name']}")
    for prev, nxt in zip(chosen, chosen[1:]):
        diffs = connection_diffs(prev, nxt)
        if diffs:
            ok = False
            msgs.append(
                f"接続NG: {prev['name']} → {nxt['name']} : "
                + ", ".join(f"{exit_key} {prev[exit_key]} ≠ {entry_key} {nxt[entry_key]}"
                            for exit_key, entry_key in diffs)
            )
        else:
            msgs.append(f"接続OK: {prev['name']} → {nxt['name']}")
    return ok, msgs


def find_routines(start_id, length, limit=5):
    """DFS for sequences of `length` records where every connection matches."""
    results = []

    def dfs(seq):
        if len(results) >= limit:
            return
        if len(seq) == length:
            results.append(list(seq))
            return
        last = seq[-1] if seq else None
        for f in DATA["figures"]:
            # Records with a known issue are excluded from routine search.
            if "issue" in f:
                continue
            if not angle_ok(f):
                continue
            if last is not None and connection_diffs(last, f):
                continue
            seq.append(f)
            dfs(seq)
            seq.pop()
            if len(results) >= limit:
                return

    start = FIG[start_id]
    if angle_ok(start) and "issue" not in start:
        dfs([start])
    return results


if __name__ == "__main__":
    print(f"DB: {_db} / {len(DATA['figures'])} records")
    print("=== OK例: 王道ループ ===")
    loop = [
        "waltz_natural_turn_1_3",
        "waltz_natural_spin_turn_4_6__along_side_of_room",
        "waltz_reverse_turn_4_6__after_spin_turn",
        "waltz_whisk",
        "waltz_chasse_from_pp",
        "waltz_natural_turn_1_3",  # ループ確認用に先頭を再掲
    ]
    ok, msgs = check(loop)
    for m in msgs:
        print(" ", m)
    print("  判定:", "OK - ループ可能" if ok else "NG")

    print("\n=== NG例: 3パターン ===")
    for name, seq in [
        ("NG-1 ポジション違反", ["waltz_whisk", "waltz_natural_turn_1_3"]),
        ("NG-2 次足違反", ["waltz_natural_turn_1_3",
                            "waltz_reverse_turn_4_6__standard_from_blod"]),
        ("NG-3 向き違反", ["waltz_natural_turn_4_6", "waltz_natural_turn_1_3"]),
    ]:
        ok, msgs = check(seq)
        print(f"  {name}: 判定={'OK' if ok else 'NG'} / {msgs[-1] if msgs else ''}")

    print("\n=== 自動生成: ナチュラルターン1-3から始まる5フィガーのルーティン候補 ===")
    for i, r in enumerate(find_routines("waltz_natural_turn_1_3", 5), 1):
        print(f"  候補{i}: " + " → ".join(f["name"] for f in r))

    edges = sum(
        1
        for prev in DATA["figures"]
        for nxt in DATA["figures"]
        if not connection_diffs(prev, nxt)
    )
    print(f"\n=== グラフ統計 ===\n  接続可能な directed edge 数: {edges}")
    for i, r in enumerate(find_routines("waltz_reverse_turn_1_3", 6, limit=3), 1):
        print(f"  リバース側候補{i}: " + " → ".join(f["name"] for f in r))
