# Gantt-DSL Phase 2: GUI エディタ実装指示書

## プロジェクト概要

Phase 1（GANTT-CLAUDE-CODE-PROMPT.md）で作成した Python pptx 生成エンジン（`ganttdsl.py`）を、Go+Wails v2 のデスクトップ GUI から操作するビジュアルエディタを構築する。

**将来的に GP-DSL エディタとタブで統合した単一アプリにすることを想定する。**
そのため、Go バックエンドの `App` 構造体・フロントエンドのプロジェクト構成は GP-DSL 版と共通化できる設計にすること。GP-DSL 版メソッドとの衝突を避けるため、Gantt 専用メソッドは `Gantt` プレフィックスを付ける。

---

## 技術スタック

| レイヤー | 技術 |
|----------|------|
| デスクトップフレームワーク | Wails v2 |
| バックエンド | Go |
| フロントエンド | Svelte + TypeScript |
| pptx 生成 | Python（`uv run ganttdsl.py` をサブプロセスで呼び出し） |
| データ形式 | 中間 JSON（Phase 1 と共通スキーマ） |

---

## プロジェクト構成

```
ganttdsl-editor/
├── main.go
├── app.go                        # Go バックエンド（Gantt + 将来の GP-DSL 共通）
├── wails.json
├── frontend/
│   ├── src/
│   │   ├── App.svelte            # メインレイアウト
│   │   ├── main.ts
│   │   ├── lib/
│   │   │   ├── stores/
│   │   │   │   ├── ganttEditor.ts  # Gantt エディタ状態管理
│   │   │   │   └── ui.ts           # UI 状態（選択中要素、ツールモード）
│   │   │   ├── components/
│   │   │   │   ├── GanttCanvas.svelte      # メインキャンバス（SVG ベース）
│   │   │   │   ├── TimelineHeader.svelte   # ヘッダー行（日付ラベル）
│   │   │   │   ├── LaneRow.svelte          # 1レーン行（バー群）
│   │   │   │   ├── BarElement.svelte       # バー要素（矩形 + ラベル）
│   │   │   │   ├── GridLines.svelte        # 縦グリッド線
│   │   │   │   ├── Toolbar.svelte          # ツールバー
│   │   │   │   └── PropertyPanel.svelte    # 右パネル（プロパティ編集）
│   │   │   ├── types.ts          # TypeScript 型定義（中間 JSON 準拠）
│   │   │   └── utils/
│   │   │       ├── dateUtils.ts  # 日付パース・目盛り生成・フォーマット
│   │   │       ├── layout.ts     # レイアウト計算（サブロー自動配置・テキストオーバーフロー）
│   │   │       └── export.ts     # JSON 組み立て・Go バインディング呼び出し
│   ├── index.html
│   ├── package.json
│   ├── svelte.config.js
│   ├── tsconfig.json
│   └── vite.config.ts
└── build/
```

---

## 画面レイアウト

```
┌──────────────────────────────────────────────────────────────────┐
│  Toolbar（ツールモード切替 / 保存 / 開く / エクスポート）          │
├──────────────────────────────────────────────────┬───────────────┤
│                                                  │ Property Panel│
│   GanttCanvas（SVG）                             │               │
│   ┌────────────┬──────────────────────────────┐  │ 選択中要素の  │
│   │            │26/04│07│10│27/01│04│07│10│...│  │ プロパティ   │
│   ├────────────┼──────────────────────────────┤  │ 編集         │
│   │人事側チーム│[HR1][HR2][HR3..............]  │  │              │
│   ├────────────┼──────────────────────────────┤  │              │
│   │保健師      │[N1][N2.......][           ]  │  │              │
│   │            │      [N3...................]  │  │              │
│   ├────────────┼──────────────────────────────┤  │              │
│   │...         │                              │  │              │
│   └────────────┴──────────────────────────────┘  │              │
│                                                  │              │
└──────────────────────────────────────────────────┴───────────────┘
```

- Canvas: 画面の約 75% 幅（縦スクロール対応）
- Property Panel: 右側 約 25% 幅（固定）
- Toolbar: 上部固定

---

## TypeScript 型定義（types.ts）

中間 JSON スキーマと完全に一致させる。

```typescript
export interface TimelineConfig {
  start: string;           // "2026/04"
  end: string;             // "2029/04"
  unit: string;            // "3M"
  date_display: "auto" | "full" | "short";
  date_format: string;     // "YY/MM"
}

export interface LayoutConfig {
  label_width_pct: number;
  row_height_in: number;
  header_height_in: number;
  title_height_in: number;
  bar_padding_in: number;
  font_size: number;
  lane_font_size: number;
  header_font_size: number;
  gridline_color: string;
  gridline_width: number;
  separator_color: string;
  separator_width: number;
}

export interface Style {
  fill?: string;
  stroke?: string;
  text?: string;
  font_size?: number;
  stroke_width?: number;
}

export interface Lane {
  id: string;
  label: string;
}

export interface Bar {
  id: string;
  label: string;
  lane: string;
  start: string;
  end: string;
  style?: string;
  fill?: string;
  stroke?: string;
  text?: string;
  font_size?: number;
  stroke_width?: number;
  // 計算済みフィールド（状態保存しない、表示用）
  sub_row?: number;
}

export interface GanttProjectData {
  _editor?: { version: string; tool: string };
  title?: string;
  timeline: TimelineConfig;
  layout: LayoutConfig;
  styles: Record<string, Style>;
  lanes: Lane[];
  bars: Bar[];
}
```

---

## 状態管理（ganttEditor.ts）

```typescript
import { writable, derived } from 'svelte/store';
import type { GanttProjectData, Bar } from '../types';
import { assignSubRows } from '../utils/layout';

const DEFAULT_STATE: GanttProjectData = {
  title: '',
  timeline: {
    start: '2026/04',
    end: '2029/04',
    unit: '3M',
    date_display: 'auto',
    date_format: 'YY/MM',
  },
  layout: {
    label_width_pct: 0.20,
    row_height_in: 0.35,
    header_height_in: 0.30,
    title_height_in: 0.45,
    bar_padding_in: 0.03,
    font_size: 9,
    lane_font_size: 10,
    header_font_size: 8,
    gridline_color: '#CCCCCC',
    gridline_width: 0.5,
    separator_color: '#999999',
    separator_width: 0.5,
  },
  styles: {},
  lanes: [],
  bars: [],
};

export const ganttState = writable<GanttProjectData>(DEFAULT_STATE);

// Undo / Redo 用の履歴スタック（最大 50 ステップ）
export const undoStack = writable<GanttProjectData[]>([]);
export const redoStack = writable<GanttProjectData[]>([]);

// バーにサブロー割当を加えた派生ストア（表示用）
export const barsWithSubRows = derived(ganttState, ($state) => {
  return assignSubRows($state.bars, $state.lanes);
});

// 中間 JSON エクスポート
export const exportJson = derived(ganttState, ($state) => {
  const { _editor, ...exportable } = $state as any;
  return JSON.stringify({
    _editor: { version: '1.0', tool: 'gantt' },
    ...exportable,
  }, null, 2);
});
```

---

## ツールモード

Toolbar でモード切替。

| モード | キー | キャンバス操作 |
|--------|------|----------------|
| Select | `V` / `Esc` | バーを選択・移動・リサイズ |
| Bar | `B` | レーン上でドラッグしてバーを作成 |
| Lane | `L` | レーン追加・並び替え |

キーボードショートカット:
- `V` / `Escape`: Select モード
- `B`: Bar モード
- `L`: Lane モード
- `Delete` / `Backspace`: 選択中のバーを削除
- `Ctrl+S`: プロジェクト保存
- `Ctrl+O`: プロジェクトを開く
- `Ctrl+E`: pptx エクスポート
- `Ctrl+Z`: Undo
- `Ctrl+Shift+Z`: Redo

---

## GanttCanvas の SVG 描画

### 座標系

```
SVG viewBox: "0 0 {canvasWidth} {canvasHeight}"

canvasWidth  = 固定 1000px（横スクロールなし）
canvasHeight = 動的（全レーンの合計高さに応じて変化）

// インチ → SVG ピクセル変換
const INCH_TO_PX = canvasWidth / SLIDE_W_INCH;  // SLIDE_W_INCH = 10.0
function inchToPx(inch: number): number { return inch * INCH_TO_PX; }

// 日付 → X座標（SVG ピクセル）
function dateToX(dt: Date, start: Date, end: Date, chartX: number, chartW: number): number {
  const ratio = (dt.getTime() - start.getTime()) / (end.getTime() - start.getTime());
  return chartX + Math.max(0, Math.min(1, ratio)) * chartW;
}
```

### 描画要素（z-order 昇順）

1. `<line>` 縦グリッド線（各目盛り、`stroke="#CCCCCC"`）
2. `<line>` レーン区切り線（各レーン下端の横線）
3. `<text>` レーンラベル（左列、縦中央揃え）
4. `<rect>` バー本体（fill/stroke スタイル適用）
5. `<text>` バーラベル（バー内 or バー右外）
6. `<text>` ヘッダー日付ラベル（ヘッダー行、中央揃え）
7. `<text>` タイトル（最上部）
8. `<rect>` 選択中バーのハイライト枠（青い点線、選択中のみ表示）

---

## dateUtils.ts の実装要件

### 日付パース（parseDate）

```typescript
export function parseDate(s: string): Date {
  // サポート形式（順に試行）:
  //   "yyyy/mm/dd hh:mm:ss"
  //   "yyyy/mm/dd hh:mm"
  //   "yyyy/mm/dd"
  //   "yyyy/mm"  → その月の1日
  //   "yyyy"     → 1月1日
  // 失敗時は Error を throw
}
```

### 目盛り生成（generateTicks）

```typescript
export function generateTicks(start: Date, end: Date, unit: string): Date[] {
  // unit: "3M", "1Y", "7D", "1H", "30m" など
  // start から end まで unit ずつ進めたリストを返す（end 自体も含む）
  // 月・年単位は月数・年数で加算（timedelta 換算を避ける）
}
```

### 日付ラベル生成（formatTick）

```typescript
export function formatTick(
  dt: Date,
  prevDt: Date | null,
  mode: 'auto' | 'full' | 'short',
  fmt: string
): string {
  // mode="auto" のとき:
  //   - prevDt が null または prevDt.getFullYear() !== dt.getFullYear()
  //     → fmt をそのまま適用
  //   - 同じ年 → fmt から年トークン（YYYY|YY）と直後の区切り文字を除去して適用
  // トークン置換: YYYY, YY, MM, M, DD, D, HH, mm, ss
}
```

---

## layout.ts の実装要件

### サブロー自動配置（assignSubRows）

```typescript
export function assignSubRows(
  bars: Bar[],
  lanes: Lane[]
): Bar[] {
  // 各バーの sub_row を計算して返す（元の配列を変更しない）
  // Greedy Interval Scheduling:
  //   1. レーンごとに bars を start 順にソート
  //   2. sub_row_end_dates: number[] で各サブローの終端日時を管理
  //   3. 各バーを end <= bar.start を満たす最初のサブローに配置
  //   4. 空きなければ新サブロー追加
}
```

### テキストオーバーフロー判定（textOverflows）

```typescript
export function estimateTextWidthPx(label: string, fontSizePt: number): number {
  // ASCII: fontSizePt * 0.5 / 72 inch * INCH_TO_PX
  // 全角: fontSizePt * 1.0 / 72 inch * INCH_TO_PX
}

export function textOverflows(
  label: string,
  fontSizePt: number,
  barWidthPx: number,
  paddingPx: number = 4
): boolean {
  return estimateTextWidthPx(label, fontSizePt) > (barWidthPx - paddingPx * 2);
}
```

---

## Bar モード: ドラッグでバー作成

```
1. レーン行でマウスダウン
   → dragging = true, dragStartX = mouseX, dragLane = レーンID

2. マウス移動中
   → dragEndX = mouseX
   → 仮バー（半透明 rect）を描画
   → 開始日・終了日をリアルタイム計算（目盛りスナップ）

3. マウスアップ
   → 確定: start/end 日付でバーを ganttState.bars に追加
   → バー ID は自動採番（BAR_1, BAR_2, ...）
   → デフォルトスタイル: 最初に定義されたスタイル or デフォルト blue
   → dragging = false

目盛りスナップ:
  function snapToNearestTick(px: number, ticks: Date[], chartX: number, chartW: number, start: Date, end: Date): Date {
    const dt = pxToDate(px, chartX, chartW, start, end);
    return ticks.reduce((nearest, tick) =>
      Math.abs(tick.getTime() - dt.getTime()) <
      Math.abs(nearest.getTime() - dt.getTime()) ? tick : nearest
    );
  }
```

---

## Select モード: バー移動・リサイズ

```
バー本体をドラッグ:
  → 開始日・終了日を同じ幅のまま移動（目盛りスナップ）
  → マウス移動中はゴースト（半透明）で表示

バー左端（幅 8px 以内）をドラッグ:
  → start 日付のみ変更（end は固定）
  → start > end にならないよう制約

バー右端をドラッグ:
  → end 日付のみ変更（start は固定）
  → end < start にならないよう制約

バー移動・リサイズ後:
  → assignSubRows を再計算して表示を更新
```

---

## Property Panel

### バー選択時

| フィールド | 入力タイプ | 説明 |
|-----------|-----------|------|
| ラベル | テキスト入力 | バーのラベル |
| レーン | セレクト | 所属レーン変更（変更時に sub_row 再計算） |
| 開始日 | テキスト入力 | start（yyyy/mm/dd 等、複数形式受付） |
| 終了日 | テキスト入力 | end |
| スタイル | セレクト | 定義済みスタイルから選択 or "カスタム" |
| 塗り色 | カラーピッカー | fill |
| 枠線色 | カラーピッカー | stroke |
| 文字色 | カラーピッカー | text |
| フォントサイズ | 数値入力 | pt |
| 枠線太さ | 数値入力 | pt |

### レーン選択時

| フィールド | 入力タイプ | 説明 |
|-----------|-----------|------|
| ラベル | テキスト入力 | レーン名 |
| ID | テキスト入力 | 英数字・アンダースコア（変更時は bars の lane 参照も更新） |

### 何も選択していない時

- スライドタイトル編集
- タイムライン設定（start / end / unit / date_display / date_format）
- レイアウト設定（各サイズ値）
- スタイル定義の追加・編集・削除

---

## Go バックエンド（app.go）

GP-DSL 版と共通の `App` 構造体に以下のメソッドを追加する。

```go
// ExportGanttPptx: 中間 JSON を受け取り、ganttdsl.py で pptx を生成
func (a *App) ExportGanttPptx(jsonData string, outputPath string) (string, error) {
    if outputPath == "" {
        var err error
        outputPath, err = runtime.SaveFileDialog(a.ctx, runtime.SaveDialogOptions{
            Title:           "PowerPoint を保存",
            DefaultFilename: "output.pptx",
            Filters: []runtime.FileFilter{
                {DisplayName: "PowerPoint", Pattern: "*.pptx"},
            },
        })
        if err != nil || outputPath == "" {
            return "", fmt.Errorf("保存先が選択されませんでした")
        }
    }

    tmpFile, _ := os.CreateTemp("", "ganttdsl-*.json")
    tmpFile.WriteString(jsonData)
    tmpFile.Close()
    defer os.Remove(tmpFile.Name())

    cmd := exec.Command("uv", "run", "ganttdsl.py", tmpFile.Name(), "-o", outputPath)
    cmd.Dir = a.ganttPythonDir  // 設定ファイル or 環境変数 GANTTDSL_PYTHON_DIR
    output, err := cmd.CombinedOutput()
    if err != nil {
        return "", fmt.Errorf("pptx 生成エラー: %s\n%s", err, string(output))
    }
    return outputPath, nil
}

// SaveGanttProject: .gantt.json ファイルに保存
func (a *App) SaveGanttProject(jsonData string) (string, error)

// LoadGanttProject: .gantt.json ファイルを読み込み
func (a *App) LoadGanttProject() (string, error)
```

### ganttdsl.py のパス解決

以下の優先順で `ganttdsl.py` の場所を探索:
1. 環境変数 `GANTTDSL_PYTHON_DIR`
2. 実行ファイルと同階層の `ganttdsl/` ディレクトリ
3. ホームディレクトリの `~/.ganttdsl/`

---

## ファイル保存形式

`.gantt.json` 拡張子で中間 JSON をそのまま保存する。

```json
{
  "_editor": { "version": "1.0", "tool": "gantt" },
  "title": "...",
  "timeline": { ... },
  "layout": { ... },
  "styles": { ... },
  "lanes": [ ... ],
  "bars": [ ... ]
}
```

---

## Undo / Redo

- 操作ごとに `ganttState` のスナップショットを `undoStack` に push
- Undo: undoStack から pop → ganttState に復元 → 元の状態を redoStack に push
- 履歴上限: 50 ステップ
- 対象操作: バー追加/削除/移動/リサイズ、プロパティ変更、レーン追加/削除/並び替え

---

## 実装の優先順位

### Step 1: 骨格
- Wails v2 プロジェクト初期化（Svelte テンプレート）
- `App.go` のバインディング骨格（`ExportGanttPptx`, `SaveGanttProject`, `LoadGanttProject`）
- 画面レイアウト（Toolbar / Canvas / Property Panel の枠組みのみ）

### Step 2: タイムライン・グリッド表示
- `generateTicks` の TypeScript 実装
- `formatTick` の TypeScript 実装（auto モード含む）
- ヘッダー行の日付ラベル SVG 描画
- 縦グリッド線の SVG 描画

### Step 3: レーンとバーの表示
- ganttState にサンプルデータを入れてバー表示を確認
- `assignSubRows` の TypeScript 実装
- バー矩形 + ラベル（textOverflows 含む）の SVG 描画
- レーンラベル・区切り線の SVG 描画

### Step 4: バー操作インタラクション
- Bar モード: ドラッグでバー作成（目盛りスナップ）
- Select モード: バーの選択・移動・リサイズ
- Property Panel でバープロパティ編集 → リアルタイム反映

### Step 5: レーン操作
- Lane モード: レーン追加・削除
- レーン並び替え（ドラッグ or ↑↓ ボタン）

### Step 6: エクスポート連携
- `exportJson` 派生ストアの実装
- エクスポートボタン → `ExportGanttPptx` 呼び出し → 結果通知

### Step 7: ファイル保存・読み込み
- `SaveGanttProject` / `LoadGanttProject` の Go 側実装
- Ctrl+S / Ctrl+O ショートカット

### Step 8: Undo / Redo

### Step 9: 仕上げ
- バー ID 自動採番（BAR_1, BAR_2, ...）
- タイムライン設定・レイアウト設定の UI 編集
- スタイル管理 UI
- Delete キーでバー削除
- エラー状態の表示

---

## 実装の注意点

1. **サブロー計算はリアルタイム**: バー追加・移動・リサイズのたびに `assignSubRows` を再計算し、Canvas を再描画する。

2. **TypeScript と Python のロジック一致**: `dateUtils.ts` の日付計算（目盛り生成・スナップ）と `layout.py` の同等処理は結果が一致するよう実装すること。GUI 上の見た目と pptx 出力の座標が一致しないと混乱の原因になる。

3. **SVG でのテキスト折り返し**: SVG の `<text>` は自動折り返しをしない。バーラベルに `\n` が含まれる場合は `<tspan>` で行を分割する。

4. **日付入力の柔軟性**: Property Panel の日付テキスト入力は `parseDate` を呼び出し、複数形式（`yyyy/mm/dd`, `yyyy/mm`, `yyyy`）を受け入れる。パース失敗時はフィールドを赤くエラー表示。

5. **GP-DSL との統合を意識した命名**: `App` 構造体のメソッド名に `Gantt` プレフィックスを付けることで、GP-DSL のメソッドと共存できる。将来のタブ統合時は `App.svelte` でタブを切り替えるだけでよい構造にすること。

6. **パフォーマンス**: バーは最大 100 本程度を想定。仮想化・最適化は不要。

---

## 完了条件

- [ ] Wails v2 プロジェクトがビルド・起動できる
- [ ] タイムライン目盛りとヘッダー日付ラベルが SVG で正しく表示される（`auto` モードで年変わりを判定）
- [ ] 縦グリッド線が各目盛り位置に表示される
- [ ] レーンとバーが正しい位置・幅で表示される
- [ ] 同一レーン内のバー重複時にサブローが自動更新される
- [ ] バーラベルのオーバーフロー時に右外側ラベルが表示される
- [ ] Bar モードでドラッグしてバーを作成できる（目盛りスナップ）
- [ ] Select モードでバーを移動・リサイズできる（目盛りスナップ）
- [ ] Property Panel でバーのラベル・日付・色を変更すると Canvas にリアルタイム反映される
- [ ] 「エクスポート」ボタンで `ganttdsl.py` が呼び出され pptx が生成される
- [ ] `.gantt.json` への保存・読み込みができる
- [ ] Undo / Redo が動作する
- [ ] Delete キーでバーを削除できる
