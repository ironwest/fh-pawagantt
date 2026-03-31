/**
 * レイアウト計算（サブロー自動配置・テキストオーバーフロー）
 * Python layout.py と同等のロジックを TypeScript で実装
 */

import type { Bar, Lane } from '../types';
import { parseDate } from './dateUtils';

export const SLIDE_W_INCH = 10.0;
export const INCH_TO_PX = 1000 / SLIDE_W_INCH; // canvasWidth=1000px / 10.0inch

export function inchToPx(inch: number): number {
  return inch * INCH_TO_PX;
}

export function dateToX(
  dt: Date, start: Date, end: Date,
  chartX: number, chartW: number,
): number {
  const total = end.getTime() - start.getTime();
  if (total === 0) return chartX;
  const ratio = (dt.getTime() - start.getTime()) / total;
  return chartX + Math.max(0, Math.min(1, ratio)) * chartW;
}

export function pxToDate(
  px: number, chartX: number, chartW: number,
  start: Date, end: Date,
): Date {
  const ratio = (px - chartX) / chartW;
  const clamped = Math.max(0, Math.min(1, ratio));
  return new Date(start.getTime() + clamped * (end.getTime() - start.getTime()));
}

export function snapToNearestTick(
  px: number, ticks: Date[], chartX: number, chartW: number,
  start: Date, end: Date,
): Date {
  const dt = pxToDate(px, chartX, chartW, start, end);
  return ticks.reduce((nearest, tick) =>
    Math.abs(tick.getTime() - dt.getTime()) <
    Math.abs(nearest.getTime() - dt.getTime()) ? tick : nearest
  );
}

/**
 * バーにサブロー番号を割り当てて返す（元配列を変更しない）。
 * Greedy Interval Scheduling アルゴリズム。
 */
export function assignSubRows(bars: Bar[], lanes: Lane[]): Bar[] {
  const result = bars.map(b => ({ ...b }));
  const laneIds = lanes.map(l => l.id);

  for (const laneId of laneIds) {
    const lbars = result.filter(b => b.lane === laneId);
    if (!lbars.length) continue;

    lbars.sort((a, b) => parseDate(a.start).getTime() - parseDate(b.start).getTime());

    const subRowEnds: number[] = []; // timestamp

    for (const bar of lbars) {
      const barStart = parseDate(bar.start).getTime();
      const barEnd   = parseDate(bar.end).getTime();

      let placed = false;
      for (let i = 0; i < subRowEnds.length; i++) {
        if (subRowEnds[i] <= barStart) {
          bar.sub_row = i;
          subRowEnds[i] = barEnd;
          placed = true;
          break;
        }
      }
      if (!placed) {
        bar.sub_row = subRowEnds.length;
        subRowEnds.push(barEnd);
      }
    }
  }

  return result;
}

/** レーンごとのサブロー数を返す。 */
export function countSubRows(bars: Bar[], lanes: Lane[]): Record<string, number> {
  const withRows = assignSubRows(bars, lanes);
  const result: Record<string, number> = {};
  for (const lane of lanes) {
    const lb = withRows.filter(b => b.lane === lane.id);
    result[lane.id] = lb.length
      ? Math.max(...lb.map(b => (b.sub_row ?? 0) + 1))
      : 1;
  }
  return result;
}

export function estimateTextWidthPx(label: string, fontSizePt: number): number {
  let total = 0;
  for (const ch of label) {
    if (ch.charCodeAt(0) <= 0x7e) {
      total += fontSizePt * 0.5 / 72 * INCH_TO_PX;
    } else {
      total += fontSizePt * 1.0 / 72 * INCH_TO_PX;
    }
  }
  return total;
}

export function textOverflows(
  label: string, fontSizePt: number,
  barWidthPx: number, paddingPx = 4,
): boolean {
  return estimateTextWidthPx(label, fontSizePt) > (barWidthPx - paddingPx * 2);
}
