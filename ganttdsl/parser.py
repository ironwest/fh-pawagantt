# /// script
# requires-python = ">=3.10"
# dependencies = []
# ///

import re
import sys
from typing import Any


def _parse_layout_value(val: str) -> Any:
    """layout パラメータの値を適切な型に変換する。"""
    if val.endswith('%'):
        return float(val[:-1]) / 100.0
    elif val.endswith('in'):
        return float(val[:-2])
    elif val.startswith('#'):
        return val
    else:
        try:
            if '.' in val:
                return float(val)
            else:
                return int(val)
        except ValueError:
            return val


def parse(text: str) -> dict:
    """DSL テキストを解析して中間 JSON (Python dict) を返す。"""
    result: dict = {
        "title": None,
        "timeline": {},
        "layout": {},
        "styles": {},
        "lanes": [],
        "bars": [],
    }

    for lineno, raw_line in enumerate(text.splitlines(), 1):
        line = raw_line.strip()

        # 空行・コメントをスキップ
        if not line or re.match(r'^\s*#', line):
            continue

        # title
        m = re.match(r'^title\s+"((?:[^"\\]|\\.)*)"$', line)
        if m:
            result["title"] = m.group(1).replace('\\"', '"').replace('\\\\', '\\')
            continue

        # timeline
        m = re.match(r'^timeline\s+(.+)$', line)
        if m:
            for key, val in re.findall(r'(start|end|unit):([\S]+)', m.group(1)):
                result["timeline"][key] = val
            continue

        # date_display
        m = re.match(r'^date_display\s+(auto|full|short)$', line)
        if m:
            result["timeline"]["date_display"] = m.group(1)
            continue

        # date_format
        m = re.match(r'^date_format\s+"([^"]+)"$', line)
        if m:
            result["timeline"]["date_format"] = m.group(1)
            continue

        # layout
        m = re.match(r'^layout\s+(.+)$', line)
        if m:
            param_pattern = (
                r'(label_width|row_height|header_height|title_height|bar_padding|font_size|'
                r'lane_font_size|header_font_size|gridline_color|gridline_width|'
                r'separator_color|separator_width):([\S]+)'
            )
            key_map = {
                "label_width":    "label_width_pct",
                "row_height":     "row_height_in",
                "header_height":  "header_height_in",
                "title_height":   "title_height_in",
                "bar_padding":    "bar_padding_in",
                "font_size":      "font_size",
                "lane_font_size": "lane_font_size",
                "header_font_size": "header_font_size",
                "gridline_color": "gridline_color",
                "gridline_width": "gridline_width",
                "separator_color": "separator_color",
                "separator_width": "separator_width",
            }
            for key, val in re.findall(param_pattern, m.group(1)):
                result["layout"][key_map.get(key, key)] = _parse_layout_value(val)
            continue

        # style
        m = re.match(r'^style\s+(\w+)\s+(.+)$', line)
        if m:
            style_name = m.group(1)
            style: dict = {}
            for prop, val in re.findall(
                r'(fill|stroke|text|font_size|stroke_width):(#?[\w.]+)', m.group(2)
            ):
                if prop in ('font_size', 'stroke_width'):
                    try:
                        style[prop] = float(val) if '.' in val else int(val)
                    except ValueError:
                        style[prop] = val
                else:
                    style[prop] = val
            result["styles"][style_name] = style
            continue

        # lane
        m = re.match(r'^lane\s+(\w+)\s+"((?:[^"\\]|\\.)*)"$', line)
        if m:
            result["lanes"].append({
                "id": m.group(1),
                "label": m.group(2).replace('\\"', '"').replace('\\\\', '\\'),
            })
            continue

        # bar
        m = re.match(r'^bar\s+(\w+)\s+"((?:[^"\\]|\\.)*)"\s+(.+)$', line)
        if m:
            bar_id = m.group(1)
            bar_label = m.group(2).replace('\\"', '"').replace('\\\\', '\\')
            rest = m.group(3)
            bar: dict = {
                "id": bar_id,
                "label": bar_label,
                "lane": None,
                "start": None,
                "end": None,
                "style": None,
                "fill": None,
                "stroke": None,
                "text": None,
                "font_size": None,
                "stroke_width": None,
            }
            for key, val in re.findall(
                r'(lane|start|end|style|fill|stroke|text|font_size|stroke_width):([\S]+)', rest
            ):
                if key in ('font_size', 'stroke_width'):
                    try:
                        bar[key] = float(val) if '.' in val else int(val)
                    except ValueError:
                        bar[key] = val
                else:
                    bar[key] = val
            result["bars"].append(bar)
            continue

        print(f"警告: 行 {lineno}: 認識できない行をスキップ: {line!r}", file=sys.stderr)

    return result
