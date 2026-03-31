import { writable, derived, get } from 'svelte/store';
import type { GanttProjectData, Bar } from '../types';
import { assignSubRows } from '../utils/layout';

export const DEFAULT_STATE: GanttProjectData = {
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
  styles: {
    blue:   { fill: '#BDD7EE', stroke: '#9DC3E6', text: '#000000' },
    yellow: { fill: '#FFF2CC', stroke: '#FFD966', text: '#000000' },
  },
  lanes: [],
  bars: [],
};

export const ganttState = writable<GanttProjectData>(structuredClone(DEFAULT_STATE));

// Undo / Redo スタック（最大 50 ステップ）
export const undoStack = writable<GanttProjectData[]>([]);
export const redoStack = writable<GanttProjectData[]>([]);

function pushUndo(snapshot: GanttProjectData) {
  undoStack.update(s => {
    const next = [...s, structuredClone(snapshot)];
    return next.length > 50 ? next.slice(next.length - 50) : next;
  });
  redoStack.set([]);
}

export function recordUndo() {
  pushUndo(get(ganttState));
}

export function undo() {
  const stack = get(undoStack);
  if (!stack.length) return;
  const prev = stack[stack.length - 1];
  undoStack.update(s => s.slice(0, -1));
  redoStack.update(s => [structuredClone(get(ganttState)), ...s]);
  ganttState.set(structuredClone(prev));
}

export function redo() {
  const stack = get(redoStack);
  if (!stack.length) return;
  const next = stack[0];
  redoStack.update(s => s.slice(1));
  undoStack.update(s => [...s, structuredClone(get(ganttState))]);
  ganttState.set(structuredClone(next));
}

/** サブロー割当済みのバーを返す派生ストア（表示用） */
export const barsWithSubRows = derived(ganttState, ($s) =>
  assignSubRows($s.bars, $s.lanes),
);

/** 中間 JSON 文字列（エクスポート用） */
export const exportJson = derived(ganttState, ($s) => {
  const { _editor, ...exportable } = $s as Record<string, unknown>;
  return JSON.stringify(
    { _editor: { version: '1.0', tool: 'gantt' }, ...exportable },
    null, 2,
  );
});

// バー自動採番カウンタ
let barCounter = 1;
export function nextBarId(): string {
  return `BAR_${barCounter++}`;
}
