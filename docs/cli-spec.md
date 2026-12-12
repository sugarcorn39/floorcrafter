# コマンド仕様書（接続チェッカー）

## 現状のチェッカー（試作）

現状のチェッカーは、引数で任意のフィガーの並びを指定する CLI ではなく、実行すると決まった検証セットを表示する試作です。

```bash
python3 src/checker.py data/waltz/figures.json
python3 src/checker_soft.py data/waltz/figures.json
```

- 第1引数は任意。省略時は同じフォルダの `waltz_figures_v02.json` を読みます（公開リポジトリでは `data/waltz/figures.json` を既定にそろえること）。
- Python 3 のみで動き、外部ライブラリは不要です。

### 厳密版（`checker.py`）の出力

1. OK例：王道ループ（ナチュラルターン1〜3 → ナチュラル・スピンターン4〜6 → リバースターン4〜6 → ウィスク → シャッセ・フロム・PP → 先頭に戻る）
2. NG例：ドキュメントの3パターン（NG-1 ポジション違反、NG-2 次足違反、NG-3 向き違反）
3. 自動生成：ナチュラルターン1〜3から始まる5フィガーのルーティン候補（最大5件）
4. グラフ統計：接続可能な directed edge 数（厳密版は44）

### ソフト制約版（`checker_soft.py`）の出力

厳密版と同じ検証セットを、コスト付きで判定します。

- NG-1（ウィスク → ナチュラルターン）は接続OK（要調整コスト2、PP→Closed）に変わります。
- NG-2（次足違反）はハードNGのままです。
- NG-3（方位90°ズレ）は NG のままです（許容±45°を超えるため）。
- 王道ループは合計コスト0で引き続き OK です。
- グラフ統計：ソフト版は69通り（コスト0が42、コスト1が14、コスト2が13）。

終了コードは現状未定義です（ロードマップ参照）。

## 接続ルール（概要）

詳しくは `docs/connection-rules.md` を参照してください。

| 項目 | 厳密版 | ソフト制約版 |
|---|---|---|
| `next_foot`（出す足） | 完全一致が必須 | 完全一致が必須（ハードNG） |
| `position` | 完全一致が必須 | コスト付きで許容（PP→Closed は暫定コスト2） |
| `facing_dir` | 完全一致が必須 | ±45°まで許容（45°ごとにコスト1） |
| `floor_zone` | 判定に使わない | 参考のみ、判定に使わない |
| 角度検算 | `(entry + turn_deg) mod 360 == exit` | 同左 |

## 計画中の CLI（ロードマップ）

```bash
# 並びの接続を判定する（案）
python3 src/checker.py check waltz_natural_turn_1_3 waltz_natural_spin_turn_4_6 ...

# ルーティン候補を探す（案）
python3 src/checker.py routines --start waltz_natural_turn_1_3 --length 5
```

- 終了コード：接続OKなら0、NGなら1（案）。
- 出力は人間向けのテキストを基本とし、JSON 出力は後で検討します。
