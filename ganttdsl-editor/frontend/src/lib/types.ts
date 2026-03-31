export interface TimelineConfig {
  start: string;
  end: string;
  unit: string;
  date_display: 'auto' | 'full' | 'short';
  date_format: string;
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
  // 表示用計算済みフィールド（保存しない）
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

export const BAR_DEFAULTS: Required<Omit<Style, never>> = {
  fill: '#BDD7EE',
  stroke: '#9DC3E6',
  text: '#000000',
  font_size: 9,
  stroke_width: 1,
};

export type ToolMode = 'select' | 'bar' | 'lane';
export type SelectionType = 'bar' | 'lane' | null;
export interface Selection {
  type: SelectionType;
  id: string | null;
}
