#!/usr/bin/env python3
"""Waltz figure connection checker & routine finder (Phase 2 prototype).
Implements the concept in notes/dance_it_concept.md:
- state = next_foot / position / facing_dir
- a figure can follow another when prev.exit matches next.entry
- angle check: (entry_deg + turn_deg) % 360 == exit_deg
"""
import json, sys
from pathlib import Path

DEG = {"LOD":0,"DW":45,"W":90,"DW_AG":135,"BLOD":180,"DC_AG":225,"C":270,"DC":315}
_db = sys.argv[1] if len(sys.argv) > 1 else "../data/waltz/figures.json"
_db_path = Path(_db)
if not _db_path.exists():
    _db_path = Path(__file__).parent / _db
DATA = json.loads(_db_path.read_text(encoding="utf-8"))
print(f"DB: {_db} / schema {DATA.get('schema_version')} / {len(DATA['figures'])} figures")
FIG = {f["figure_id"]: f for f in DATA["figures"]}

def angle_ok(f, t):
    # A transition may carry its own turn_deg (e.g. underturned corner variants,
    # or Reverse Turn 4-6 which turns -135 from BLOD but -90 after a spin turn).
    turn = t.get("turn_deg", f["turn_deg"])
    return (DEG[t["entry"]["facing_dir"]] + turn) % 360 == DEG[t["exit"]["facing_dir"]]

def fmt(f, t):
    return f"{f['name']}（{t['variant']}）"


def check(seq):
    """seq: list of (figure_id, variant_or_None). Returns (ok, messages)."""
    msgs, ok = [], True
    chosen = []
    for fid, var in seq:
        f = FIG[fid]
        t = next((x for x in f["transitions"] if x["variant"]==var), f["transitions"][0]) if var else f["transitions"][0]
        chosen.append((f,t))
        if not angle_ok(f,t):
            ok=False; msgs.append(f"角度検算NG: {f['name']} ({t['variant']})")
    for (f1,t1),(f2,t2) in zip(chosen, chosen[1:]):
        diffs = [k for k in ("next_foot","position","facing_dir") if t1["exit"][k]!=t2["entry"][k]]
        if diffs:
            ok=False
            msgs.append(f"接続NG: {fmt(f1, t1)} → {fmt(f2, t2)} : " + ", ".join(f"{k} {t1['exit'][k]} ≠ {t2['entry'][k]}" for k in diffs))
        else:
            msgs.append(f"接続OK: {fmt(f1, t1)} → {fmt(f2, t2)}")
    return ok, msgs

def find_routines(start_id, length, limit=5):
    """DFS for sequences of `length` figures where every connection matches."""
    results=[]
    def dfs(seq):
        if len(results)>=limit: return
        if len(seq)==length:
            results.append(list(seq)); return
        last_exit = None
        if seq:
            f,t = seq[-1]; last_exit=t["exit"]
        for f in DATA["figures"]:
            for t in f["transitions"]:
                if last_exit and any(last_exit[k]!=t["entry"][k] for k in ("next_foot","position","facing_dir")): continue
                if not angle_ok(f,t): continue
                # spin turn in the doc's angle table uses 315 deg for the long-wall variant;
                # its corner variant is an underturned exception, skip it in search for now
                if t["variant"]=="at_corner_underturned": continue
                seq.append((f,t)); dfs(seq); seq.pop()
                if len(results)>=limit: return
    f0 = FIG[start_id]
    for t in f0["transitions"]:
        if angle_ok(f0,t): dfs([(f0,t)])
    return results

if __name__ == "__main__":
    print("=== OK例: 王道ループ (ドキュメント 4-2) ===")
    loop = [("waltz_natural_turn_1_3","standard_wall"),
            ("waltz_natural_spin_turn_4_6","along_side_of_room"),
            ("waltz_reverse_turn_4_6","after_spin_turn"),
            ("waltz_whisk","standard_dw"),
            ("waltz_chasse_from_pp","standard_dw"),
            ("waltz_natural_turn_1_3","standard_wall")]  # ループ確認用に先頭を再掲
    ok, msgs = check(loop)
    for m in msgs: print(" ", m)
    print("  判定:", "OK - ループ可能" if ok else "NG")

    print("\n=== NG例: ドキュメントの3パターン ===")
    for name, seq in [
        ("NG-1 ポジション違反", [("waltz_whisk",None),("waltz_natural_turn_1_3",None)]),
        ("NG-2 次足違反", [("waltz_natural_turn_1_3",None),("waltz_reverse_turn_4_6","standard_from_blod")]),
        ("NG-3 向き違反", [("waltz_natural_turn_4_6",None),("waltz_natural_turn_1_3",None)]),
    ]:
        ok, msgs = check(seq)
        print(f"  {name}: 判定={'OK' if ok else 'NG'} / {msgs[-1] if msgs else ''}")

    print("\n=== 自動生成: ナチュラルターン1-3から始まる5フィガーのルーティン候補 ===")
    for i, r in enumerate(find_routines("waltz_natural_turn_1_3", 5), 1):
        print(f"  候補{i}: " + " → ".join(f"{f['name']}（{t['variant']}）" for f, t in r))

    # Graph stats: how many directed connections exist between all figure variants
    edges = 0
    for f1 in DATA["figures"]:
        for t1 in f1["transitions"]:
            for f2 in DATA["figures"]:
                for t2 in f2["transitions"]:
                    if all(t1["exit"][k] == t2["entry"][k] for k in ("next_foot", "position", "facing_dir")):
                        edges += 1
    print(f"\n=== グラフ統計 ===\n  接続可能な directed edge 数: {edges}")
    for i, r in enumerate(find_routines("waltz_reverse_turn_1_3", 6, limit=3), 1):
        print(f"  リバース側候補{i}: " + " → ".join(f"{f['name']}（{t['variant']}）" for f, t in r))
