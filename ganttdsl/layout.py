# /// script
# requires-python = ">=3.10"
# dependencies = [
#   "python-dateutil",
# ]
# ///

import re
from datetime import datetime, timedelta
from dateutil.relativedelta import relativedelta


def parse_date(s: str) -> datetime:
    """
    サポートする形式（優先順に試行）:
      "yyyy/mm/dd hh:mm:ss"
      "yyyy/mm/dd hh:mm"
      "yyyy/mm/dd"
      "yyyy/mm"  → その月の1日 00:00:00
      "yyyy"     → 1月1日 00:00:00
    パース失敗時は ValueError を raise
    """
    s = s.strip()

    m = re.match(r'^(\d{4})/(\d{1,2})/(\d{1,2})\s+(\d{1,2}):(\d{2}):(\d{2})$', s)
    if m:
        return datetime(int(m.group(1)), int(m.group(2)), int(m.group(3)),
                        int(m.group(4)), int(m.group(5)), int(m.group(6)))

    m = re.match(r'^(\d{4})/(\d{1,2})/(\d{1,2})\s+(\d{1,2}):(\d{2})$', s)
    if m:
        return datetime(int(m.group(1)), int(m.group(2)), int(m.group(3)),
                        int(m.group(4)), int(m.group(5)))

    m = re.match(r'^(\d{4})/(\d{1,2})/(\d{1,2})$', s)
    if m:
        return datetime(int(m.group(1)), int(m.group(2)), int(m.group(3)))

    m = re.match(r'^(\d{4})/(\d{1,2})$', s)
    if m:
        return datetime(int(m.group(1)), int(m.group(2)), 1)

    m = re.match(r'^(\d{4})$', s)
    if m:
        return datetime(int(m.group(1)), 1, 1)

    raise ValueError(f"日付のパースに失敗しました: {s!r}")


def generate_ticks(start: datetime, end: datetime, unit: str) -> list[datetime]:
    """
    start から end まで unit ずつ進めたリストを返す。
    end 自体も含む（end を超えた最初の値は含まない）。
    unit 書式: 数値 + 単位記号 (D/M/Y/H/m)
    """
    m = re.match(r'^(\d+)([DYMHm])$', unit)
    if not m:
        raise ValueError(f"無効なunit指定: {unit!r}")

    value = int(m.group(1))
    unit_type = m.group(2)

    ticks = []
    current = start
    while current <= end:
        ticks.append(current)
        if unit_type == 'D':
            current = current + timedelta(days=value)
        elif unit_type == 'M':
            current = current + relativedelta(months=value)
        elif unit_type == 'Y':
            current = current + relativedelta(years=value)
        elif unit_type == 'H':
            current = current + timedelta(hours=value)
        elif unit_type == 'm':
            current = current + timedelta(minutes=value)

    return ticks


def _apply_format(dt: datetime, fmt: str) -> str:
    """書式トークンを datetime の値に置換する。"""
    result = fmt
    result = result.replace('YYYY', f'{dt.year:04d}')
    result = result.replace('YY', f'{dt.year % 100:02d}')
    result = result.replace('MM', f'{dt.month:02d}')
    result = result.replace('M', str(dt.month))
    result = result.replace('DD', f'{dt.day:02d}')
    result = result.replace('D', str(dt.day))
    result = result.replace('HH', f'{dt.hour:02d}')
    result = result.replace('mm', f'{dt.minute:02d}')
    result = result.replace('ss', f'{dt.second:02d}')
    return result


def _strip_year_token(fmt: str) -> str:
    """fmt から年トークン (YYYY または YY) と直後の区切り文字を除去する。"""
    result = re.sub(r'YYYY[/\-\. ]?', '', fmt)
    if result != fmt:
        return result
    return re.sub(r'YY[/\-\. ]?', '', fmt)


def format_tick(dt: datetime, prev_dt: datetime | None,
                mode: str, fmt: str) -> str:
    """
    mode: "auto" | "full" | "short"
    auto モード:
      - prev_dt が None または年が異なる → fmt をそのまま適用
      - 年が同じ → 年トークンと区切り文字を除去して適用
    """
    if mode == 'full':
        return _apply_format(dt, fmt)
    elif mode == 'short':
        return _apply_format(dt, _strip_year_token(fmt))
    else:  # auto
        if prev_dt is None or prev_dt.year != dt.year:
            return _apply_format(dt, fmt)
        else:
            return _apply_format(dt, _strip_year_token(fmt))


def date_to_x(dt: datetime, start: datetime, end: datetime,
               chart_width_in: float) -> float:
    """
    dt の start〜end 内の位置をチャート幅に対するオフセット（インチ）で返す。
    線形補間。dt が範囲外の場合は 0 または chart_width_in にクランプ。
    """
    total = (end - start).total_seconds()
    if total == 0:
        return 0.0
    elapsed = (dt - start).total_seconds()
    ratio = elapsed / total
    ratio = max(0.0, min(1.0, ratio))
    return chart_width_in * ratio


def assign_sub_rows(bars: list[dict], lanes: list[dict]) -> dict[str, int]:
    """
    各バーに sub_row（0始まり整数）を追加し、
    レーンIDをキー、そのレーンのサブロー数を値とする辞書を返す。
    Greedy Interval Scheduling アルゴリズムを使用。
    """
    lane_ids = [lane['id'] for lane in lanes]
    lane_bars: dict[str, list] = {lid: [] for lid in lane_ids}

    for bar in bars:
        lane_id = bar.get('lane')
        if lane_id in lane_bars:
            lane_bars[lane_id].append(bar)

    num_sub_rows: dict[str, int] = {}

    for lane_id in lane_ids:
        lbars = lane_bars[lane_id]
        if not lbars:
            num_sub_rows[lane_id] = 1
            continue

        # start 日時順にソート
        sorted_bars = sorted(lbars, key=lambda b: parse_date(b['start']))

        sub_row_ends: list[datetime] = []

        for bar in sorted_bars:
            bar_start = parse_date(bar['start'])
            bar_end = parse_date(bar['end'])

            placed = False
            for i, sub_end in enumerate(sub_row_ends):
                if sub_end <= bar_start:
                    bar['sub_row'] = i
                    sub_row_ends[i] = bar_end
                    placed = True
                    break

            if not placed:
                bar['sub_row'] = len(sub_row_ends)
                sub_row_ends.append(bar_end)

        num_sub_rows[lane_id] = len(sub_row_ends) if sub_row_ends else 1

    return num_sub_rows


def estimate_text_width_in(label: str, font_size_pt: float) -> float:
    """ラベルの近似表示幅（インチ）を計算。"""
    total = 0.0
    for ch in label:
        if ord(ch) <= 0x7E:
            total += font_size_pt * 0.5 / 72
        else:
            total += font_size_pt * 1.0 / 72
    return total


def text_overflows(label: str, font_size_pt: float,
                   bar_width_in: float, padding_in: float = 0.05) -> bool:
    return estimate_text_width_in(label, font_size_pt) > (bar_width_in - padding_in * 2)
