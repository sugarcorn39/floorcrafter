# データ仕様書（ワルツ・フィガーDB）

元データ：`data/waltz/figures.json`（schema `0.2.0-draft`、ワルツ19種）。
試作 `~/workspace/dance_it_prototype/waltz_figures_v02.json` と `schema_table.md` をもとに整理したものです。

## 1. 全体の階層

| 階層 | キー | 型 | 中身・役割 |
|---|---|---|---|
| ルート | `schema_version` | 文字列 | データ形式の版（例: `0.2.0-draft`） |
| ルート | `dance` | 文字列 | 種目（例: `Waltz`） |
| ルート | `category` | 文字列 | `Standard` / `Latin` |
| ルート | `time_signature` | 文字列 | 拍子（例: `3/4`） |
| ルート | `figures[]` | 配列 | フィガーの一覧 |
| フィガー | `figure_id` | 文字列 | 一意のID（例: `waltz_natural_turn_1_3`） |
| フィガー | `name` / `name_en` | 文字列 | 日本語名 / 英語名 |
| フィガー | `timing` / `beats` | 文字列 / 数値 | タイミング（例: `1 2 3`） / 拍数 |
| フィガー | `turn_deg` | 数値 | 回転量の既定値（右回転が＋、左回転が−） |
| フィガー | `meta` | オブジェクト | 演出・AI生成用の属性（下表） |
| フィガー | `status` | 文字列 | v0.2追加分のみ: `draft_needs_verification`（要検証） |
| フィガー | `transitions[]` | 配列 | バリエーションごとの入口→出口の一覧 |
| バリエーション | `variant` | 文字列 | バリエーション名（例: `standard_wall`） |
| バリエーション | `turn_deg` | 数値（任意） | このバリエーションだけ回転量が違う場合に上書き |
| バリエーション | `entry` | オブジェクト | 入口の状態 |
| バリエーション | `exit` | オブジェクト | 出口の状態 |
| 状態（entry/exit共通） | `next_foot` | 文字列 | 次に踏み出す足: `LF` / `RF` |
| 状態 | `position` | 文字列 | ポジション: `Closed`, `PP`, `OP`, `Fallaway`, `Open` 等 |
| 状態 | `facing_dir` | 文字列 | 向いている方位（8方位コード、下表） |
| 状態 | `floor_zone` | 文字列 | フロア領域: `long_wall`, `corner`, `short_wall`, `any` |

## 2. meta の中身

| キー | 取りうる値 |
|---|---|
| `rotation_dir` | `R` / `L` / `none` |
| `character` | `swing`, `linear`, `pivot`, `picture`, `change`, `hesitation` 等 |
| `energy` | `low` / `medium` / `high` |
| `difficulty` | `bronze` / `silver` / `gold` / `open` |

## 3. facing_dir（方位コード）

| コード | 角度 | 意味 |
|---|---|---|
| `LOD` | 0° | 進行方向 |
| `DW` | 45° | 斜め壁 |
| `W` | 90° | 壁 |
| `DW_AG` | 135° | 逆LOD斜め壁（Backing DC） |
| `BLOD` | 180° | 逆LOD |
| `DC_AG` | 225° | 逆LOD斜め中央（Backing DW） |
| `C` | 270° | 中央 |
| `DC` | 315° | 斜め中央 |

角度検算式: `(entry の角度 + turn_deg) mod 360 == exit の角度`

## 4. 例

| figure_id | variant | entry (foot / pos / dir) | turn_deg | exit (foot / pos / dir) |
|---|---|---|---:|---|
| waltz_natural_turn_1_3 | standard_wall | RF / Closed / DW (45°) | +135 | LF / Closed / BLOD (180°) |
| waltz_reverse_turn_4_6 | after_spin_turn | RF / Closed / DW_AG (135°) | −90 | LF / Closed / DW (45°) |
| waltz_reverse_turn_4_6 | standard_from_blod | RF / Closed / BLOD (180°) | −135（上書き） | LF / Closed / DW (45°) |

接続判定: 前の行の exit と次の行の entry が `next_foot` / `position` / `facing_dir` すべて一致すれば接続可能。

## 5. 現状の内訳（v0.2）

- 19種のうち、検証済みの土台が6種、要検証ドラフト（`draft_needs_verification`）が13種。
- ドラフト分は、入口・出口と回転量は内部で整合し、グラフ検査も通っているが、教科書との照合は未了。
- 状態遷移が完全に重なるフィガーが5組ある。接続上は同じ扱いになるが、`timing` / `meta` では区別がつく。
