# /// script
# requires-python = ">=3.10"
# dependencies = []
# ///

import sys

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


def apply_defaults(data: dict) -> dict:
    """中間 JSON に不足しているキーをデフォルト値で補完する。"""
    if "timeline" not in data:
        data["timeline"] = {}
    for key, val in TIMELINE_DEFAULTS.items():
        data["timeline"].setdefault(key, val)

    if "layout" not in data:
        data["layout"] = {}
    for key, val in LAYOUT_DEFAULTS.items():
        data["layout"].setdefault(key, val)

    if "styles" not in data:
        data["styles"] = {}

    if "lanes" not in data:
        data["lanes"] = []

    if "bars" not in data:
        data["bars"] = []

    for bar in data["bars"]:
        for key in ["fill", "stroke", "text", "font_size", "stroke_width"]:
            if key not in bar:
                bar[key] = None

    return data


def validate(data: dict) -> bool:
    """バリデーション。エラー時は stderr に出力し False を返す。"""
    from layout import parse_date

    errors = []
    warnings = []

    lane_ids = {lane["id"] for lane in data.get("lanes", [])}
    style_names = set(data.get("styles", {}).keys())
    bar_ids: set[str] = set()

    tl = data.get("timeline", {})
    try:
        tl_start = parse_date(tl.get("start", "2000/01"))
        tl_end = parse_date(tl.get("end", "2099/12"))
    except ValueError:
        tl_start = None
        tl_end = None

    for bar in data.get("bars", []):
        bar_id = bar.get("id", "?")

        if bar_id in bar_ids:
            errors.append(f"バー ID '{bar_id}' が重複しています")
        bar_ids.add(bar_id)

        if bar.get("lane") not in lane_ids:
            errors.append(
                f"バー '{bar_id}' が存在しないレーン '{bar.get('lane')}' を参照しています"
            )

        style_ref = bar.get("style")
        if style_ref and style_ref not in style_names:
            errors.append(
                f"バー '{bar_id}' が未定義のスタイル '{style_ref}' を参照しています"
            )

        try:
            bar_start = parse_date(bar.get("start", ""))
            bar_end = parse_date(bar.get("end", ""))

            if bar_start >= bar_end:
                errors.append(
                    f"バー '{bar_id}': start >= end ({bar['start']} >= {bar['end']})"
                )
            elif tl_start and tl_end:
                if bar_end <= tl_start or bar_start >= tl_end:
                    warnings.append(f"バー '{bar_id}' がタイムライン範囲外です")
        except ValueError:
            pass

    for w in warnings:
        print(f"警告: {w}", file=sys.stderr)

    if errors:
        for e in errors:
            print(f"エラー: {e}", file=sys.stderr)
        return False

    return True
