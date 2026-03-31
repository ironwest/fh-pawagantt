# Gantt-DSL: Python コア実装指示書

## プロジェクト概要

時間軸ベースの DSL / JSON から、PowerPoint ガントチャートを生成する Python スクリプトを作成してください。

GP-DSL（フロー図生成）と同じ技術基盤（`uv run` スクリプト）で動作し、将来的に同一 GUI アプリに統合される想定です。**DSL パーサーとpptx 生成エンジンは中間 JSON で明確に分離**してください。

---

## ファイル構成

```
ganttdsl/
├── ganttdsl.py       # CLI エントリポイント（DSL/JSON 両対応）
├── parser.py         # DSL テキスト → 中間 JSON 変換
├── generator.py      # 中間 JSON → pptx 生成（コア）
├── layout.py         # レイアウト計算（日付変換・サブロー自動配置・テキストオーバーフロー）
├── schema.py         # 中間 JSON のデフォルト値・バリデーション
└── test_input.gantt  # テスト用 DSL ファイル（仕様書の完全例に対応）
```

---

## 実行環境

- Python 3.10 以上
- `python-pptx` ライブラリ
- `python-dateutil` ライブラリ（日付パース・相対日付計算）
- **各 .py ファイルの冒頭に uv inline script metadata を含めること**（`# /// script` 形式）
- `uv run ganttdsl.py` で即座に実行可能にする

---

## CLI インターフェース（ganttdsl.py）

```bash
# DSL ファイルから生成
uv run ganttdsl.py input.gantt -o output.pptx

# JSON ファイルから生成
uv run ganttdsl.py input.json -o output.pptx

# stdin から JSON を受け取って生成（将来の GUI 連携用）
cat input.json | uv run ganttdsl.py --stdin -o output.pptx

# DSL をパースして中間 JSON を出力（デバッグ用）
uv run ganttdsl.py input.gantt --dump-json
```

- 入力ファイルの拡張子（`.gantt` / `.json`）で自動判別
- `-o` 省略時はデフォルト `output.pptx`
- `--dump-json` は pptx を生成せず中間 JSON を stdout に出力

---

## 中間 JSON スキーマ

DSL パーサーも GUI も、この JSON を生成して generator.py に渡す。

```json
{
  "title": "5-1. KPIと体制構築に向けたロードマップ",

  "timeline": {
    "start": "2026/04",
    "end": "2029/04",
    "unit": "3M",
    "date_display": "auto",
    "date_format": "YY/MM"
  },

  "layout": {
    "label_width_pct": 0.20,
    "row_height_in": 0.35,
    "header_height_in": 0.30,
    "title_height_in": 0.45,
    "bar_padding_in": 0.03,
    "font_size": 9,
    "lane_font_size": 10,
    "header_font_size": 8,
    "gridline_color": "#CCCCCC",
    "gridline_width": 0.5,
    "separator_color": "#999999",
    "separator_width": 0.5
  },

  "styles": {
    "blue": {
      "fill": "#BDD7EE",
      "stroke": "#9DC3E6",
      "text": "#000000",
      "font_size": 9,
      "stroke_width": 1
    }
  },

  "lanes": [
    { "id": "HR", "label": "人事側チーム" }
  ],

  "bars": [
    {
      "id": "HR1",
      "label": "Tm発足・現状把握",
      "lane": "HR",
      "start": "2026/04",
      "end": "2026/07",
      "style": "blue",
      "fill": null,
      "stroke": null,
      "text": null,
      "font_size": null,
      "stroke_width": null
    }
  ]
}
```

**プロパティ解決ルール**（generator.py 内で処理）:
1. バーのインライン値（`fill` 等）があればそれを使う
2. なければ `style` フィールドで参照したスタイル定義の値
3. なければグローバルデフォルト（fill: #BDD7EE, stroke: #9DC3E6, text: #000000, font_size: 9, stroke_width: 1）

---

## layout.py の実装要件

### 日付パース（parse_date）

```python
from datetime import datetime
from dateutil.relativedelta import relativedelta

def parse_date(s: str) -> datetime:
    """
    サポートする形式（優先順に試行）:
      "yyyy/mm/dd hh:mm:ss"
      "yyyy/mm/dd hh:mm"
      "yyyy/mm/dd"
      "yyyy/mm"  → その月の1日 00:00:00
      "yyyy"     → 1月1日 00:00:00
    パース失敗時は ValueError を行番号付きで raise
    """
```

### 目盛り生成（generate_ticks）

```python
def generate_ticks(start: datetime, end: datetime, unit: str) -> list[datetime]:
    """
    unit 書式: 数値 + 単位記号
      D → 日数（timedelta）
      M → 月数（relativedelta）
      Y → 年数（relativedelta）
      H → 時間（timedelta）
      m → 分（timedelta）
    例: "3M", "1Y", "7D", "1H", "30m"

    start から end まで unit ずつ進めたリストを返す。
    end 自体も含む（end を超えた最初の値は含まない）。
    """
```

### 日付ラベル生成（format_tick）

```python
def format_tick(dt: datetime, prev_dt: datetime | None,
                mode: str, fmt: str) -> str:
    """
    mode: "auto" | "full" | "short"
    fmt:  "YY/MM" などのトークン文字列

    書式トークン: YYYY→4桁年, YY→2桁年, MM→2桁月, M→月, DD→2桁日, D→日,
                  HH→時, mm→分, ss→秒 に置換

    auto モードのルール:
      - prev_dt が None（最初の目盛り）または prev_dt と年が異なる → fmt をそのまま適用
      - prev_dt と年が同じ → fmt から年トークン（YYYY または YY）と直後の区切り文字
        （/, -, ., スペース 等）を除去して適用
        例: "YY/MM" → "MM" → "07"
    """
```

### 日付→X座標変換（date_to_x）

```python
def date_to_x(dt: datetime, start: datetime, end: datetime,
              chart_width_in: float) -> float:
    """
    dt の start〜end 内の位置を chart_width_in に対するオフセット（インチ）で返す。
    線形補間: x_offset = chart_width_in × (dt - start).total_seconds()
                                          / (end - start).total_seconds()
    dt が範囲外の場合は 0 または chart_width_in にクランプ。
    """
```

### サブロー自動配置（assign_sub_rows）

```python
def assign_sub_rows(bars: list[dict], lanes: list[dict]) -> dict[str, int]:
    """
    各バーに sub_row（0始まりの整数）を追加し、
    レーンIDをキー、そのレーンのサブロー数を値とする辞書を返す。

    アルゴリズム（Greedy Interval Scheduling）:
      1. 各レーンのバーを start 日時順にソート
      2. バーごとに既存サブローを先頭から走査し、
         sub_row_end <= bar.start を満たす最初のサブローに配置
      3. 空きなければ新サブロー追加

    返り値例: {"HR": 1, "NURSE": 2, "DOC_CO": 3}
    """
```

### テキストオーバーフロー判定

```python
def estimate_text_width_in(label: str, font_size_pt: float) -> float:
    """
    ラベルの近似表示幅（インチ）を計算:
      ASCII・半角文字 (ord <= 0x7E): font_size_pt × 0.5 / 72
      全角・日本語文字 (ord > 0x7E):  font_size_pt × 1.0 / 72
    """

def text_overflows(label: str, font_size_pt: float,
                   bar_width_in: float, padding_in: float = 0.05) -> bool:
    return estimate_text_width_in(label, font_size_pt) > (bar_width_in - padding_in * 2)
```

---

## generator.py の実装要件

### スライドサイズ

- 16:9 固定: 幅 10.0 インチ × 高さ 5.625 インチ（EMU: 9144000 × 5143500）
- 余白（margin）: 上下左右 0.1 インチ

### レイアウト座標計算

```python
SLIDE_W = 10.0   # inches
SLIDE_H = 5.625  # inches
MARGIN  = 0.1    # inches

label_col_x = MARGIN
label_col_w = layout["label_width_pct"] * SLIDE_W
chart_x     = label_col_x + label_col_w
chart_w     = SLIDE_W - chart_x - MARGIN   # チャートエリア幅

title_y  = MARGIN
title_h  = layout["title_height_in"]
header_y = title_y + title_h
header_h = layout["header_height_in"]

# レーンY座標を上から積み上げ
lane_top = {}
current_y = header_y + header_h
for lane in lanes:
    lane_top[lane["id"]] = current_y
    num_rows = num_sub_rows[lane["id"]]  # assign_sub_rows の結果
    current_y += num_rows * layout["row_height_in"]

chart_bottom = current_y  # グリッド線・区切り線の下端
```

スライド高さが計算値（`chart_bottom + MARGIN`）を超える場合は自動的にスライド高さを調整する。

### スライドレイアウト（概念図）

```
[0         label_col_w  chart_x              SLIDE_W]
 ←margin→ ←ラベル列→   ←──── チャートエリア ────→

[title_y ] タイトル
[header_y] │(ラベル列空白)│ 26/04 │ 07 │ 10 │ 27/01 │ ...
[lane_top] │ 人事側チーム  │[HR1][HR2][HR3...................] ← サブロー0
           ├──────────────┼──────────────────────────────────
           │ 保健師        │[N1][N2.....]                     ← サブロー0
           │              │      [N3.........................]  ← サブロー1
           ├──────────────┼──────────────────────────────────
           │ ...
```

### 生成するオブジェクトと順序（z-order 昇順）

1. **縦グリッド線**（目盛りごと、`add_connector` で STRAIGHT 線）
2. **レーン区切り線**（各レーン下端に水平線）
3. **レーンラベル**（テキストボックス、縦中央揃え）
4. **バー矩形**（`add_shape` で RECTANGLE）
5. **バーラベル（バー外）**（テキストオーバーフロー時のみテキストボックス）
6. **ヘッダー日付ラベル**（テキストボックス、中央揃え）
7. **タイトル**（テキストボックス、左揃え・太字）

### 縦グリッド線の実装

```python
from pptx.util import Inches, Pt
from pptx.enum.shapes import MSO_CONNECTOR_TYPE
from pptx.dml.color import RGBColor

for tick in ticks:
    x = chart_x + date_to_x(tick, start_dt, end_dt, chart_w)
    connector = slide.shapes.add_connector(
        MSO_CONNECTOR_TYPE.STRAIGHT,
        Inches(x), Inches(header_y),    # 始点（ヘッダー上端）
        Inches(x), Inches(chart_bottom) # 終点（最終レーン下端）
    )
    connector.line.color.rgb = RGBColor.from_string(
        layout["gridline_color"].lstrip("#")
    )
    connector.line.width = Pt(layout["gridline_width"])
```

### バーの実装

```python
from pptx.enum.text import PP_ALIGN
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor

row_height = layout["row_height_in"]
bar_pad    = layout["bar_padding_in"]

bar_x = chart_x + date_to_x(bar_start, start_dt, end_dt, chart_w)
bar_w = date_to_x(bar_end, start_dt, end_dt, chart_w) \
      - date_to_x(bar_start, start_dt, end_dt, chart_w)
bar_y = lane_top[bar["lane"]] + bar["sub_row"] * row_height + bar_pad
bar_h = row_height - bar_pad * 2

shape = slide.shapes.add_shape(
    MSO_SHAPE_TYPE.RECTANGLE,
    Inches(bar_x), Inches(bar_y), Inches(bar_w), Inches(bar_h)
)
# 塗りつぶし・枠線色の設定
shape.fill.solid()
shape.fill.fore_color.rgb = RGBColor.from_string(resolved_fill.lstrip("#"))
shape.line.color.rgb = RGBColor.from_string(resolved_stroke.lstrip("#"))
shape.line.width = Pt(resolved_stroke_width)
```

### バーラベルのオーバーフロー処理

```python
font_size = resolved_font_size  # プロパティ解決済み

if text_overflows(bar["label"], font_size, bar_w):
    # バー内は空白
    shape.text_frame.text = ""

    # バー右外側にテキストボックス配置
    text_margin = 0.02  # インチ
    text_x = bar_x + bar_w + text_margin
    text_w = min(2.5, SLIDE_W - text_x - MARGIN)  # スライド右端を超えないようクランプ
    txBox = slide.shapes.add_textbox(
        Inches(text_x), Inches(bar_y), Inches(text_w), Inches(bar_h)
    )
    tf = txBox.text_frame
    tf.text = bar["label"]
    tf.word_wrap = False
    p = tf.paragraphs[0]
    p.alignment = PP_ALIGN.LEFT
    run = p.runs[0]
    run.font.name = "Meiryo"
    run.font.size = Pt(font_size)
    run.font.color.rgb = RGBColor(0x33, 0x33, 0x33)
else:
    # バー内にテキスト（横中央・縦中央）
    tf = shape.text_frame
    tf.text = bar["label"]
    tf.word_wrap = False
    tf.auto_size = None
    p = tf.paragraphs[0]
    p.alignment = PP_ALIGN.CENTER
    run = p.runs[0]
    run.font.name = "Meiryo"
    run.font.size = Pt(font_size)
    run.font.color.rgb = RGBColor.from_string(resolved_text.lstrip("#"))
    # 縦中央揃え
    from pptx.enum.text import MSO_ANCHOR
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
```

---

## parser.py の実装要件

正規表現で1行ずつ解析。各行を種別判定し、パース結果を中間 JSON（Python dict）として返す。パースエラー時は行番号付きのエラーメッセージを出力。

### 行種別と正規表現ヒント

```python
# title 行
r'^title\s+"((?:[^"\\]|\\.)*)"$'

# timeline 行
r'^timeline\s+(.+)$'
# timeline 内のキー:値 抽出
r'(start|end|unit):([\S]+)'

# date_display 行
r'^date_display\s+(auto|full|short)$'

# date_format 行
r'^date_format\s+"([^"]+)"$'

# layout 行
r'^layout\s+(.+)$'
# layout 内のキー:値 抽出
r'(label_width|row_height|header_height|title_height|bar_padding|font_size|'
r'lane_font_size|header_font_size|gridline_color|gridline_width|'
r'separator_color|separator_width):([\S]+)'

# style 行
r'^style\s+(\w+)\s+(.+)$'
# style プロパティ抽出（共通）
r'(fill|stroke|text|font_size|stroke_width):(#?[\w.]+)'

# lane 行
r'^lane\s+(\w+)\s+"((?:[^"\\]|\\.)*)"$'

# bar 行
# bar HR1 "Tm発足・現状把握" lane:HR start:2026/04 end:2026/07 style:blue fill:#4472C4
r'^bar\s+(\w+)\s+"((?:[^"\\]|\\.)*)"\s+(.+)$'
# bar の残部からキー:値 抽出（style も含む）
r'(lane|start|end|style|fill|stroke|text|font_size|stroke_width):([\S]+)'

# コメント
r'^\s*#'
```

### `layout` パラメータの型変換

- `%` で終わる値 → float（例: `"20%"` → `0.20`）
- `in` で終わる値 → float（例: `"0.35in"` → `0.35`）
- `#` で始まる値 → str（色コード）
- それ以外の数値 → int または float

---

## schema.py の実装要件

`apply_defaults(data: dict) -> dict` 関数を実装し、中間 JSON に不足しているキーをデフォルト値で補完する。

デフォルト値：

```python
LAYOUT_DEFAULTS = {
    "label_width_pct": 0.20,
    "row_height_in": 0.35,
    "header_height_in": 0.30,
    "title_height_in": 0.45,
    "bar_padding_in": 0.03,
    "font_size": 9,
    "lane_font_size": 10,
    "header_font_size": 8,
    "gridline_color": "#CCCCCC",
    "gridline_width": 0.5,
    "separator_color": "#999999",
    "separator_width": 0.5,
}

TIMELINE_DEFAULTS = {
    "date_display": "auto",
    "date_format": "YY/MM",
}

BAR_DEFAULTS = {
    "fill": "#BDD7EE",
    "stroke": "#9DC3E6",
    "text": "#000000",
    "font_size": 9,
    "stroke_width": 1,
}
```

バリデーション（エラー時は明確なメッセージを出力）：
- 存在しない `lane` ID を参照するバー
- 重複する `bar` ID
- 未定義スタイル参照
- `start` >= `end` のバー
- タイムライン範囲外のバー（警告のみ）

---

## test_input.gantt（テスト用 DSL ファイル）

仕様書の「完全な記述例」と同一内容で作成する（画像「5-1. KPIと体制構築に向けたロードマップ」に対応）。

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

bar HR1  "Tm発足・現状把握"                                lane:HR    start:2026/04 end:2026/07 style:blue
bar HR2  "KPI・オペレーション設計"                         lane:HR    start:2026/07 end:2026/10 style:blue
bar HR3  "産業保健体制 本格スタート・関係部署と連携して対応"  lane:HR    start:2026/10 end:2029/04 style:blue

bar N1   "選定（派遣）"                  lane:NURSE  start:2026/04 end:2026/07 style:yellow
bar N2   "派遣での稼働開始"              lane:NURSE  start:2026/07 end:2027/04 style:yellow
bar N3   "本社配属（適任者がいた場合）"   lane:NURSE  start:2026/10 end:2029/04 style:blue

bar A1   "選定（派遣）"                  lane:ADMIN  start:2026/04 end:2026/07 style:yellow
bar A2   "派遣での稼働開始"              lane:ADMIN  start:2026/07 end:2027/01 style:blue
bar A3   "本社配属（適任者がいた場合）"   lane:ADMIN  start:2026/10 end:2029/04 style:blue

bar DK1  "健保所属のまま対応"            lane:DOC_KP start:2026/04 end:2027/10 style:yellow
bar DK2  "引き継ぎ"                      lane:DOC_KP start:2027/07 end:2027/10 style:yellow

bar DC1  "採用活動"                      lane:DOC_CO start:2026/07 end:2027/07 style:blue
bar DC2  "採用活動"                      lane:DOC_CO start:2026/07 end:2027/10 style:blue
bar DC3  "会社所属として稼働"            lane:DOC_CO start:2027/07 end:2029/04 style:blue
bar DC4  "会社所属として稼働"            lane:DOC_CO start:2027/10 end:2029/04 style:blue

bar KN1  "診療・健診（現状維持）"        lane:KNURSE start:2026/04 end:2027/04 style:yellow
bar KN2  "連携体制への移行"              lane:KNURSE start:2027/04 end:2029/04 style:blue

bar KP1  "KPI測定の準備"                 lane:KPI    start:2026/04 end:2026/07 style:blue
bar KP2  "健診・SCデータ集計・WBG報告定例化"  lane:KPI start:2026/07 end:2026/10 style:blue
bar KP3  "パルスサーベイ実施"            lane:KPI    start:2026/10 end:2029/04 style:blue
bar KP4  "SC短縮版(23問)へ移行"          lane:KPI    start:2027/04 end:2027/10 style:blue
bar KP5  "KPI全項目ダッシュボード化"     lane:KPI    start:2027/07 end:2029/04 style:blue
```

---

## 実装の注意点

1. **日付パース**: `python-dateutil` の `parser.parse` は日本語書式に弱いため、手動正規表現で書式を判定してから `datetime()` で構築すること。

2. **relativedelta vs timedelta**: 月・年単位の加算には `relativedelta` を使うこと。1M を timedelta(days=30) で代用すると累積誤差が発生する。

3. **グリッド線の `add_connector`**: python-pptx の `add_connector` は4点（x1, y1, x2, y2）を指定する。始点・終点の順序に注意。

4. **スライド高さの調整**: python-pptx デフォルトは 5.625 インチ固定。レーン数が多く高さが超過する場合は `prs.slide_height = Inches(computed_height)` で調整する。`slide_width` も同様に設定すること（16:9 の比率が変わらないよう注意）。

5. **日本語フォント**: メイリオ（Meiryo）を指定。pptx ファイルは Windows で開く前提であればメイリオ固定で問題なし。

6. **\n の処理**: DSL の `\n` はリテラルな2文字。バーラベルに `\n` を含む場合は `add_paragraph()` で改行を再現すること。

7. **バーが0幅になるケース**: `start == end` または同じ日付のバーは幅0になるためスキップし警告を表示する。

---

## 完了条件

- [ ] `uv run ganttdsl.py test_input.gantt -o output.pptx` で pptx が生成される
- [ ] `uv run ganttdsl.py test_input.gantt --dump-json` で中間 JSON が出力される
- [ ] ヘッダー行にタイムライン目盛りが正しい位置に表示される
- [ ] `date_display auto` + `date_format "YY/MM"` により `26/04, 07, 10, 27/01, ...` の形式で表示される
- [ ] 縦グリッド線が各目盛り位置に PowerPoint オブジェクトとして出力される
- [ ] バーが start/end 日付に対応した幅・位置で描画される
- [ ] 同一レーン内のバー重複が自動サブロー分割で解消される（NURSE・ADMIN・DOC_CO レーンで検証）
- [ ] バーラベルが収まる場合はバー内に、収まらない場合は右外側に配置される
- [ ] レーンラベルが左列に縦中央揃えで表示される
- [ ] レーン間に区切り線（横線）が表示される
- [ ] JSON ファイルからの直接生成も動作する
- [ ] stdin からの JSON 入力も動作する
- [ ] 不正な DSL（存在しない lane 参照など）でわかりやすいエラーが表示される
