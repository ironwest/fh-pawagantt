/**
 * 日付パース・目盛り生成・フォーマット ユーティリティ
 * Python layout.py と同等のロジックを TypeScript で実装
 */

export function parseDate(s: string): Date {
  const t = s.trim();

  // yyyy/mm/dd hh:mm:ss
  let m = t.match(/^(\d{4})\/(\d{1,2})\/(\d{1,2})\s+(\d{1,2}):(\d{2}):(\d{2})$/);
  if (m) return new Date(+m[1], +m[2]-1, +m[3], +m[4], +m[5], +m[6]);

  // yyyy/mm/dd hh:mm
  m = t.match(/^(\d{4})\/(\d{1,2})\/(\d{1,2})\s+(\d{1,2}):(\d{2})$/);
  if (m) return new Date(+m[1], +m[2]-1, +m[3], +m[4], +m[5]);

  // yyyy/mm/dd
  m = t.match(/^(\d{4})\/(\d{1,2})\/(\d{1,2})$/);
  if (m) return new Date(+m[1], +m[2]-1, +m[3]);

  // yyyy/mm
  m = t.match(/^(\d{4})\/(\d{1,2})$/);
  if (m) return new Date(+m[1], +m[2]-1, 1);

  // yyyy
  m = t.match(/^(\d{4})$/);
  if (m) return new Date(+m[1], 0, 1);

  throw new Error(`日付のパースに失敗しました: ${s}`);
}

function addUnit(d: Date, value: number, unitType: string): Date {
  const r = new Date(d);
  switch (unitType) {
    case 'D': r.setDate(r.getDate() + value); break;
    case 'M': r.setMonth(r.getMonth() + value); break;
    case 'Y': r.setFullYear(r.getFullYear() + value); break;
    case 'H': r.setHours(r.getHours() + value); break;
    case 'm': r.setMinutes(r.getMinutes() + value); break;
  }
  return r;
}

export function generateTicks(start: Date, end: Date, unit: string): Date[] {
  const m = unit.match(/^(\d+)([DYMHm])$/);
  if (!m) throw new Error(`無効なunit指定: ${unit}`);
  const value = parseInt(m[1]);
  const unitType = m[2];

  const ticks: Date[] = [];
  let current = new Date(start);
  while (current <= end) {
    ticks.push(new Date(current));
    current = addUnit(current, value, unitType);
  }
  return ticks;
}

function applyFormat(dt: Date, fmt: string): string {
  const yy   = String(dt.getFullYear() % 100).padStart(2, '0');
  const yyyy = String(dt.getFullYear()).padStart(4, '0');
  const MM   = String(dt.getMonth() + 1).padStart(2, '0');
  const M    = String(dt.getMonth() + 1);
  const DD   = String(dt.getDate()).padStart(2, '0');
  const D    = String(dt.getDate());
  const HH   = String(dt.getHours()).padStart(2, '0');
  const mm   = String(dt.getMinutes()).padStart(2, '0');
  const ss   = String(dt.getSeconds()).padStart(2, '0');

  let r = fmt;
  r = r.replace('YYYY', yyyy);
  r = r.replace('YY', yy);
  r = r.replace('MM', MM);
  r = r.replace('M', M);
  r = r.replace('DD', DD);
  r = r.replace('D', D);
  r = r.replace('HH', HH);
  r = r.replace('mm', mm);
  r = r.replace('ss', ss);
  return r;
}

function stripYearToken(fmt: string): string {
  const r1 = fmt.replace(/YYYY[/\-\. ]?/, '');
  if (r1 !== fmt) return r1;
  return fmt.replace(/YY[/\-\. ]?/, '');
}

export function formatTick(
  dt: Date,
  prevDt: Date | null,
  mode: 'auto' | 'full' | 'short',
  fmt: string,
): string {
  if (mode === 'full') return applyFormat(dt, fmt);
  if (mode === 'short') return applyFormat(dt, stripYearToken(fmt));
  // auto
  if (prevDt === null || prevDt.getFullYear() !== dt.getFullYear()) {
    return applyFormat(dt, fmt);
  }
  return applyFormat(dt, stripYearToken(fmt));
}
