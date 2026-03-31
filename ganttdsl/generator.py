# /// script
# requires-python = ">=3.10"
# dependencies = [
#   "python-pptx",
#   "python-dateutil",
# ]
# ///

import sys
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.enum.shapes import MSO_CONNECTOR_TYPE

from layout import (
    parse_date, generate_ticks, format_tick, date_to_x,
    assign_sub_rows, text_overflows,
)
from schema import BAR_DEFAULTS

SLIDE_W = 10.0   # inches
SLIDE_H = 5.625  # inches
MARGIN  = 0.1    # inches


def _rgb(hex_color: str) -> RGBColor:
    h = hex_color.lstrip('#')
    return RGBColor.from_string(h)


def _resolve_bar_props(bar: dict, styles: dict) -> dict:
    """
    バーのプロパティをインライン > style参照 > グローバルデフォルトの優先順で解決する。
    """
    base = dict(BAR_DEFAULTS)

    style_name = bar.get('style')
    if style_name and style_name in styles:
        base.update({k: v for k, v in styles[style_name].items() if v is not None})

    for key in ('fill', 'stroke', 'text', 'font_size', 'stroke_width'):
        val = bar.get(key)
        if val is not None:
            base[key] = val

    return base


def generate(data: dict, output_path: str) -> None:
    layout = data['layout']
    tl     = data['timeline']
    lanes  = data['lanes']
    bars   = data['bars']
    styles = data.get('styles', {})

    # --- タイムライン ---
    start_dt = parse_date(tl['start'])
    end_dt   = parse_date(tl['end'])
    ticks    = generate_ticks(start_dt, end_dt, tl['unit'])
    date_display = tl.get('date_display', 'auto')
    date_fmt     = tl.get('date_format', 'YY/MM')

    # --- サブロー配置 ---
    num_sub_rows = assign_sub_rows(bars, lanes)

    # --- レイアウト座標 ---
    label_col_x = MARGIN
    label_col_w = layout['label_width_pct'] * SLIDE_W
    chart_x     = label_col_x + label_col_w
    chart_w     = SLIDE_W - chart_x - MARGIN

    title_y  = MARGIN
    title_h  = layout['title_height_in']
    header_y = title_y + title_h
    header_h = layout['header_height_in']

    lane_top: dict[str, float] = {}
    current_y = header_y + header_h
    for lane in lanes:
        lane_top[lane['id']] = current_y
        current_y += num_sub_rows[lane['id']] * layout['row_height_in']

    chart_bottom = current_y

    # --- スライド高さを内容に合わせて調整 ---
    computed_h = chart_bottom + MARGIN
    slide_h = max(SLIDE_H, computed_h)

    prs = Presentation()
    prs.slide_width  = Inches(SLIDE_W)
    prs.slide_height = Inches(slide_h)

    blank_layout = prs.slide_layouts[6]  # 空白レイアウト
    slide = prs.slides.add_slide(blank_layout)

    row_height = layout['row_height_in']
    bar_pad    = layout['bar_padding_in']

    # ==========================================================
    # 1. 縦グリッド線（目盛りごと）
    # ==========================================================
    gl_color = layout['gridline_color']
    gl_width = layout['gridline_width']
    for tick in ticks:
        x = chart_x + date_to_x(tick, start_dt, end_dt, chart_w)
        connector = slide.shapes.add_connector(
            MSO_CONNECTOR_TYPE.STRAIGHT,
            Inches(x), Inches(header_y),
            Inches(x), Inches(chart_bottom),
        )
        connector.line.color.rgb = _rgb(gl_color)
        connector.line.width = Pt(gl_width)

    # ==========================================================
    # 2. レーン区切り線（各レーン下端の水平線）
    # ==========================================================
    sep_color = layout['separator_color']
    sep_width = layout['separator_width']
    for lane in lanes:
        lane_bottom = lane_top[lane['id']] + num_sub_rows[lane['id']] * row_height
        connector = slide.shapes.add_connector(
            MSO_CONNECTOR_TYPE.STRAIGHT,
            Inches(label_col_x), Inches(lane_bottom),
            Inches(SLIDE_W - MARGIN), Inches(lane_bottom),
        )
        connector.line.color.rgb = _rgb(sep_color)
        connector.line.width = Pt(sep_width)

    # ==========================================================
    # 3. レーンラベル（テキストボックス、縦中央揃え）
    # ==========================================================
    lane_fs = layout['lane_font_size']
    for lane in lanes:
        lane_h = num_sub_rows[lane['id']] * row_height
        txbox = slide.shapes.add_textbox(
            Inches(label_col_x), Inches(lane_top[lane['id']]),
            Inches(label_col_w - 0.05), Inches(lane_h),
        )
        tf = txbox.text_frame
        tf.word_wrap = True
        tf.vertical_anchor = MSO_ANCHOR.MIDDLE
        p = tf.paragraphs[0]
        p.alignment = PP_ALIGN.LEFT
        run = p.add_run()
        run.text = lane['label']
        run.font.name = 'Meiryo'
        run.font.size = Pt(lane_fs)
        run.font.color.rgb = RGBColor(0x33, 0x33, 0x33)

    # ==========================================================
    # 4. バー矩形  +  5. バーラベル（バー外）
    # ==========================================================
    for bar in bars:
        if bar.get('sub_row') is None:
            continue

        try:
            bar_start_dt = parse_date(bar['start'])
            bar_end_dt   = parse_date(bar['end'])
        except ValueError as e:
            print(f"警告: バー '{bar['id']}' の日付エラー: {e}", file=sys.stderr)
            continue

        bar_x_off = date_to_x(bar_start_dt, start_dt, end_dt, chart_w)
        bar_w_off = date_to_x(bar_end_dt, start_dt, end_dt, chart_w) - bar_x_off

        if bar_w_off <= 0:
            print(f"警告: バー '{bar['id']}' の幅が 0 です。スキップします。", file=sys.stderr)
            continue

        bar_x = chart_x + bar_x_off
        bar_w = bar_w_off
        bar_y = lane_top[bar['lane']] + bar['sub_row'] * row_height + bar_pad
        bar_h = row_height - bar_pad * 2

        props = _resolve_bar_props(bar, styles)
        font_size = props['font_size']

        # 矩形を追加（autoshape type 1 = Rectangle）
        shape = slide.shapes.add_shape(
            1,  # MSO_AUTO_SHAPE_TYPE.RECTANGLE
            Inches(bar_x), Inches(bar_y), Inches(bar_w), Inches(bar_h),
        )
        shape.fill.solid()
        shape.fill.fore_color.rgb = _rgb(props['fill'])
        shape.line.color.rgb = _rgb(props['stroke'])
        shape.line.width = Pt(props['stroke_width'])

        label_text = bar['label']

        if text_overflows(label_text, font_size, bar_w):
            # バー内は空
            shape.text_frame.text = ''

            # バー右外側にテキストボックス配置
            text_margin = 0.02
            text_x = bar_x + bar_w + text_margin
            text_w = min(2.5, SLIDE_W - text_x - MARGIN)
            if text_w > 0:
                txbox = slide.shapes.add_textbox(
                    Inches(text_x), Inches(bar_y), Inches(text_w), Inches(bar_h),
                )
                tf = txbox.text_frame
                tf.word_wrap = False
                p = tf.paragraphs[0]
                p.alignment = PP_ALIGN.LEFT
                run = p.add_run()
                run.text = label_text
                run.font.name = 'Meiryo'
                run.font.size = Pt(font_size)
                run.font.color.rgb = RGBColor(0x33, 0x33, 0x33)
        else:
            # バー内にラベル（横・縦中央揃え）
            tf = shape.text_frame
            tf.word_wrap = False
            tf.vertical_anchor = MSO_ANCHOR.MIDDLE
            p = tf.paragraphs[0]
            p.alignment = PP_ALIGN.CENTER
            if p.runs:
                run = p.runs[0]
            else:
                run = p.add_run()
            run.text = label_text
            run.font.name = 'Meiryo'
            run.font.size = Pt(font_size)
            run.font.color.rgb = _rgb(props['text'])

    # ==========================================================
    # 6. ヘッダー日付ラベル（中央揃え）
    # ==========================================================
    hdr_fs = layout['header_font_size']
    for i, tick in enumerate(ticks):
        x = chart_x + date_to_x(tick, start_dt, end_dt, chart_w)
        if i < len(ticks) - 1:
            next_x = chart_x + date_to_x(ticks[i + 1], start_dt, end_dt, chart_w)
            cell_w = next_x - x
        else:
            cell_w = chart_x + chart_w - x

        prev_tick = ticks[i - 1] if i > 0 else None
        label = format_tick(tick, prev_tick, date_display, date_fmt)

        txbox = slide.shapes.add_textbox(
            Inches(x), Inches(header_y), Inches(cell_w), Inches(header_h),
        )
        tf = txbox.text_frame
        tf.word_wrap = False
        tf.vertical_anchor = MSO_ANCHOR.MIDDLE
        p = tf.paragraphs[0]
        p.alignment = PP_ALIGN.LEFT
        run = p.add_run()
        run.text = label
        run.font.name = 'Meiryo'
        run.font.size = Pt(hdr_fs)
        run.font.color.rgb = RGBColor(0x33, 0x33, 0x33)

    # ==========================================================
    # 7. タイトル（テキストボックス、左揃え・太字）
    # ==========================================================
    title_text = data.get('title') or ''
    if title_text:
        txbox = slide.shapes.add_textbox(
            Inches(MARGIN), Inches(title_y),
            Inches(SLIDE_W - 2 * MARGIN), Inches(title_h),
        )
        tf = txbox.text_frame
        tf.vertical_anchor = MSO_ANCHOR.MIDDLE
        p = tf.paragraphs[0]
        p.alignment = PP_ALIGN.LEFT
        run = p.add_run()
        run.text = title_text
        run.font.name = 'Meiryo'
        run.font.size = Pt(16)
        run.font.bold = True
        run.font.color.rgb = RGBColor(0x00, 0x00, 0x00)

    prs.save(output_path)
