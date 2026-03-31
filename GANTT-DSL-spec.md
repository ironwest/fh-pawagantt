# Gantt-DSL 仕様書

## 概要

時間軸ベースのテキスト記法から、PowerPoint ガントチャートを生成するための DSL。
python-pptx で実装し、GP-DSL（フロー図生成ツール）と同じ CLI・GUI 基盤上で動作する。

---

## 1. コメント・空行

```
# これはコメント（行頭 # で始まる行は無視）
```

空行も無視される。

---

## 2. スライドタイトル

```
title "5-1. KPIと体制構築に向けたロードマップ"
```

省略可。スライド最上部に太字で配置。

---

## 3. タイムライン定義

```
timeline start:<日付> end:<日付> unit:<間隔>
```

**例：**
```
timeline start:2026/04 end:2029/04 unit:3M
timeline start:2026/04/01 end:2027/03/31 unit:1M
timeline start:2026/04/01 09:00 end:2026/04/01 18:00 unit:1H
```

### 日付形式（start / end に指定可能）

| 形式 | 例 | 備考 |
|------|----|------|
| `yyyy/mm/dd` | `2026/04/01` | 日付指定 |
| `yyyy/mm` | `2026/04` | その月の1日として扱う |
| `yyyy` | `2026` | 1月1日として扱う |
| `yyyy/mm/dd hh:mm` | `2026/04/01 09:00` | 日時 |
| `yyyy/mm/dd hh:mm:ss` | `2026/04/01 09:00:00` | 日時（秒まで） |

### unit（目盛り間隔）

| 指定 | 意味 |
|------|------|
| `1D` | 1日 |
| `7D` | 1週間 |
| `14D` | 2週間 |
| `1M` | 1ヶ月 |
| `3M` | 3ヶ月（四半期） |
| `6M` | 半年 |
| `1Y` | 1年 |
| `1H` | 1時間 |
| `30m` | 30分 |

---

## 4. 表示フォーマット設定

```
date_display <モード>
date_format "<書式文字列>"
```

### date_display モード

| モード | 動作 |
|--------|------|
| `auto`（デフォルト） | 年が変わる目盛り・最初の目盛りには年付き表示、それ以外は年を省略 |
| `full` | 常に `date_format` をそのまま適用 |
| `short` | 常に `date_format` から年トークン（YYYY/YY）と直後の区切り文字を除去して適用 |

### date_format 書式文字列

```
date_format "YY/MM"     # 例: auto → 26/04、07、10、27/01
date_format "MM/DD"     # 例: 04/01
date_format "MM月"      # 例: 4月
date_format "YYYY-MM-DD"
```

### 書式トークン一覧

| トークン | 意味 | 例 |
|----------|------|----|
| `YYYY` | 4桁年 | 2026 |
| `YY` | 2桁年 | 26 |
| `MM` | 2桁月（ゼロ埋め） | 04 |
| `M` | 月（ゼロ埋めなし） | 4 |
| `DD` | 2桁日（ゼロ埋め） | 01 |
| `D` | 日（ゼロ埋めなし） | 1 |
| `HH` | 2桁時（24時間） | 09 |
| `mm` | 2桁分 | 00 |
| `ss` | 2桁秒 | 00 |

### auto モードの年省略ルール

`date_display auto` のとき：
- 最初の目盛り → `date_format` をそのまま適用（例: `YY/MM` → `26/04`）
- 前の目盛りと年が異なる → `date_format` をそのまま適用（例: `27/01`）
- 前の目盛りと年が同じ → `date_format` から年トークン（`YYYY` または `YY`）と直後の区切り文字（`/`、`-`、`.` 等）を除去して適用（例: `YY/MM` → `07`、`10`）

---

## 5. レイアウト設定

```
layout <パラメータ>...
```

すべて省略可（デフォルト値あり）。複数パラメータをスペース区切りで同一行に記述。

```
layout label_width:20% row_height:0.35in header_height:0.3in
```

| パラメータ | デフォルト | 説明 |
|------------|-----------|------|
| `label_width` | `20%` | レーンラベル列の幅（スライド幅に対する%、またはインチ指定 `1.8in`） |
| `row_height` | `0.35in` | バー1サブロー分の高さ |
| `header_height` | `0.30in` | ヘッダー行（日付ラベル行）の高さ |
| `title_height` | `0.45in` | タイトル行の高さ |
| `bar_padding` | `0.03in` | バーの上下パディング（バー高さ = row_height - bar_padding × 2） |
| `font_size` | `9` | バーラベルのデフォルトフォントサイズ（pt） |
| `lane_font_size` | `10` | レーンラベルのフォントサイズ（pt） |
| `header_font_size` | `8` | ヘッダー日付のフォントサイズ（pt） |
| `gridline_color` | `#CCCCCC` | 縦グリッド線の色 |
| `gridline_width` | `0.5` | 縦グリッド線の太さ（pt） |
| `separator_color` | `#999999` | レーン区切り線（横線）の色 |
| `separator_width` | `0.5` | レーン区切り線の太さ（pt） |

---

## 6. スタイル定義

```
style <名前> <プロパティ>...
```

**例：**
```
style blue   fill:#BDD7EE stroke:#9DC3E6 text:#000000
style yellow fill:#FFF2CC stroke:#FFD966 text:#000000
style green  fill:#E2F0D9 stroke:#A9D18E text:#000000
```

**プロパティ一覧：**

| プロパティ | 説明 | デフォルト |
|------------|------|------------|
| `fill:#hex` | 背景色 | `#BDD7EE` |
| `stroke:#hex` | 枠線色 | `#9DC3E6` |
| `text:#hex` | 文字色 | `#000000` |
| `font_size:N` | フォントサイズ（pt） | `9` |
| `stroke_width:N` | 枠線の太さ（pt） | `1` |

---

## 7. レーン（行）定義

```
lane <ID> "<ラベル>"
```

**例：**
```
lane HR      "人事側チーム"
lane NURSE   "保健師"
lane ADMIN   "事務スタッフ"
```

- ID: 英数字＋アンダースコア
- レーンは DSL に記述した順で上から配置される
- レーン内のサブロー数はバーの重複状況により自動決定

---

## 8. バー定義

```
bar <ID> "<ラベル>" lane:<レーンID> start:<日付> end:<日付> [style:<スタイル名>] [インラインプロパティ...]
```

**例：**
```
bar HR1  "Tm発足・現状把握"              lane:HR    start:2026/04 end:2026/07 style:blue
bar HR3  "産業保健体制 本格スタート"      lane:HR    start:2026/10 end:2029/04 style:blue fill:#4472C4
bar N1   "選定（派遣）"                  lane:NURSE start:2026/04 end:2026/07 style:yellow
```

- `start` / `end` はタイムライン定義と同じ日付形式で指定
- `style:スタイル名` で定義済みスタイルを参照（任意）
- インラインプロパティはスタイルを上書きする
- **優先順位**: インラインプロパティ > style 参照 > グローバルデフォルト

---

## 9. 自動レイアウトルール

### サブロー配置（重複回避）

同一レーン内でバーが重なる場合、自動的に別サブローに配置する。

**アルゴリズム（Greedy Interval Scheduling）：**
1. レーン内のバーを開始日順にソート
2. 各バーを「既存サブローで `sub_row_end <= bar.start` を満たす最初のサブロー」に配置
3. 空きがなければ新しいサブローを追加

**例（NURSE レーン）：**
```
入力:
  N1: 2026/04 〜 2026/07  style:yellow
  N2: 2026/07 〜 2027/04  style:yellow
  N3: 2026/10 〜 2029/04  style:blue   ← N2 と重複

配置結果:
  サブロー0: [N1][N2..............]
  サブロー1:        [N3..............................................]
```

### テキストオーバーフロー処理

- バー幅（インチ）とラベル文字幅（インチ）を比較
- 文字幅の近似計算:
  - ASCII・半角文字: `font_size_pt × 0.5 / 72` インチ
  - 全角・日本語文字: `font_size_pt × 1.0 / 72` インチ
- **バー幅 < テキスト幅** の場合: ラベルをバー内ではなくバーの**右端外側**（+2pt マージン）にテキストボックスとして配置
- バー内にラベルが収まる場合: バー内に横・縦中央揃えで配置

---

## 10. 縦グリッド線

- タイムラインの目盛りごとに自動生成
- PowerPoint の `Line` オブジェクトとして出力（独立オブジェクト、グループ化なし）
- 縦範囲: ヘッダー行上端から最終レーン下端まで
- 色・太さ: `gridline_color` / `gridline_width` 設定値に従う

---

## 11. グローバルデフォルト

| 対象 | フォント | サイズ | 塗り | 枠線 | 文字色 |
|------|----------|--------|------|------|--------|
| バーラベル（バー内） | メイリオ | 9pt | #BDD7EE | #9DC3E6 1pt | #000000 |
| バーラベル（バー外） | メイリオ | 9pt | なし | なし | #333333 |
| レーンラベル | メイリオ | 10pt | なし | なし | #333333 |
| ヘッダー日付 | メイリオ | 8pt | なし | なし | #333333 |
| タイトル | メイリオ・太字 | 16pt | なし | なし | #000000 |
| 縦グリッド線 | — | — | — | #CCCCCC 0.5pt | — |
| レーン区切り線 | — | — | — | #999999 0.5pt | — |

---

## 12. 完全な記述例（画像「5-1. KPIと体制構築に向けたロードマップ」に対応）

```
title "5-1. KPIと体制構築に向けたロードマップ"

timeline start:2026/04 end:2029/04 unit:3M
date_display auto
date_format "YY/MM"

style blue   fill:#BDD7EE stroke:#9DC3E6 text:#000000
style yellow fill:#FFF2CC stroke:#FFD966 text:#000000

lane HR      "人事側チーム"
lane NURSE   "保健師"
lane ADMIN   "事務スタッフ"
lane DOC_KP  "専属産業医(健保)"
lane DOC_CO  "専属産業医(会社)"
lane KNURSE  "健保看護師"
lane KPI     "KPI測定"

# 人事側チーム
bar HR1  "Tm発足・現状把握"                                lane:HR    start:2026/04 end:2026/07 style:blue
bar HR2  "KPI・オペレーション設計"                         lane:HR    start:2026/07 end:2026/10 style:blue
bar HR3  "産業保健体制 本格スタート・関係部署と連携して対応"  lane:HR    start:2026/10 end:2029/04 style:blue

# 保健師
bar N1   "選定（派遣）"                  lane:NURSE  start:2026/04 end:2026/07 style:yellow
bar N2   "派遣での稼働開始"              lane:NURSE  start:2026/07 end:2027/04 style:yellow
bar N3   "本社配属（適任者がいた場合）"   lane:NURSE  start:2026/10 end:2029/04 style:blue

# 事務スタッフ
bar A1   "選定（派遣）"                  lane:ADMIN  start:2026/04 end:2026/07 style:yellow
bar A2   "派遣での稼働開始"              lane:ADMIN  start:2026/07 end:2027/01 style:blue
bar A3   "本社配属（適任者がいた場合）"   lane:ADMIN  start:2026/10 end:2029/04 style:blue

# 専属産業医(健保)
bar DK1  "健保所属のまま対応"            lane:DOC_KP start:2026/04 end:2027/10 style:yellow
bar DK2  "引き継ぎ"                      lane:DOC_KP start:2027/07 end:2027/10 style:yellow

# 専属産業医(会社)（DC1とDC2はそれぞれ別採用枠、重複によりサブロー自動分割）
bar DC1  "採用活動"                      lane:DOC_CO start:2026/07 end:2027/07 style:blue
bar DC2  "採用活動"                      lane:DOC_CO start:2026/07 end:2027/10 style:blue
bar DC3  "会社所属として稼働"            lane:DOC_CO start:2027/07 end:2029/04 style:blue
bar DC4  "会社所属として稼働"            lane:DOC_CO start:2027/10 end:2029/04 style:blue

# 健保看護師
bar KN1  "診療・健診（現状維持）"        lane:KNURSE start:2026/04 end:2027/04 style:yellow
bar KN2  "連携体制への移行"              lane:KNURSE start:2027/04 end:2029/04 style:blue

# KPI測定
bar KP1  "KPI測定の準備"                 lane:KPI    start:2026/04 end:2026/07 style:blue
bar KP2  "健診・SCデータ集計・WBG報告定例化"  lane:KPI start:2026/07 end:2026/10 style:blue
bar KP3  "パルスサーベイ実施"            lane:KPI    start:2026/10 end:2029/04 style:blue
bar KP4  "SC短縮版(23問)へ移行"          lane:KPI    start:2027/04 end:2027/10 style:blue
bar KP5  "KPI全項目ダッシュボード化"     lane:KPI    start:2027/07 end:2029/04 style:blue
```
