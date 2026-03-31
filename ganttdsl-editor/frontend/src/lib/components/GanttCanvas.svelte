<script lang="ts">
  import { get } from 'svelte/store';
  import { ganttState, barsWithSubRows, recordUndo, nextBarId } from '../stores/ganttEditor';
  import { toolMode, selection, selectBar, clearSelection } from '../stores/ui';
  import { parseDate, generateTicks, formatTick } from '../utils/dateUtils';
  import {
    inchToPx, dateToX, snapToNearestTick, countSubRows,
    textOverflows, estimateTextWidthPx, SLIDE_W_INCH,
  } from '../utils/layout';
  import type { Bar } from '../types';
  import { BAR_DEFAULTS } from '../types';

  const MARGIN_IN = 0.1;

  $: state  = $ganttState;
  $: layout = state.layout;
  $: tl     = state.timeline;
  $: lanes  = state.lanes;
  $: barsWR = $barsWithSubRows;

  $: startDt = parseDate(tl.start);
  $: endDt   = parseDate(tl.end);
  $: ticks   = generateTicks(startDt, endDt, tl.unit);

  $: labelColW  = inchToPx(layout.label_width_pct * SLIDE_W_INCH);
  $: chartX     = inchToPx(MARGIN_IN) + labelColW;
  $: chartW     = 1000 - chartX - inchToPx(MARGIN_IN);
  $: titleH     = inchToPx(layout.title_height_in);
  $: headerY    = inchToPx(MARGIN_IN) + titleH;
  $: headerH    = inchToPx(layout.header_height_in);
  $: rowH       = inchToPx(layout.row_height_in);
  $: barPad     = inchToPx(layout.bar_padding_in);

  $: subRowCounts = countSubRows(state.bars, lanes);

  $: laneTopMap = (() => {
    const m: Record<string, number> = {};
    let y = headerY + headerH;
    for (const lane of lanes) {
      m[lane.id] = y;
      y += (subRowCounts[lane.id] ?? 1) * rowH;
    }
    return m;
  })();

  $: chartBottom = (() => {
    let y = headerY + headerH;
    for (const lane of lanes) y += (subRowCounts[lane.id] ?? 1) * rowH;
    return y;
  })();

  $: svgHeight = Math.max(400, chartBottom + inchToPx(MARGIN_IN));

  // プロパティ解決
  function resolveBarProps(bar: Bar) {
    const base = { ...BAR_DEFAULTS };
    const styleName = bar.style;
    if (styleName && state.styles[styleName]) {
      Object.assign(base, Object.fromEntries(
        Object.entries(state.styles[styleName]).filter(([, v]) => v != null)
      ));
    }
    for (const key of ['fill', 'stroke', 'text', 'font_size', 'stroke_width'] as const) {
      if (bar[key] != null) (base as Record<string, unknown>)[key] = bar[key];
    }
    return base;
  }

  // ---- ドラッグ状態 ----
  let dragging = false;
  let dragStartX = 0;
  let dragEndX   = 0;
  let dragLane   = '';

  // Select モード: バー移動
  let movingBarId: string | null = null;
  let moveOffsetX = 0;
  let moveStartDt: Date | null = null;
  let moveEndDt:   Date | null = null;

  // リサイズ
  let resizingBarId: string | null = null;
  let resizeEdge: 'left' | 'right' | null = null;

  function barX(bar: Bar)  { return dateToX(parseDate(bar.start), startDt, endDt, chartX, chartW); }
  function barXE(bar: Bar) { return dateToX(parseDate(bar.end),   startDt, endDt, chartX, chartW); }

  function onSvgMouseMove(e: MouseEvent) {
    const svg = (e.currentTarget as SVGElement).getBoundingClientRect();
    const mx = e.clientX - svg.left;

    if (dragging && $toolMode === 'bar') {
      dragEndX = mx;
    }
    if (movingBarId && $toolMode === 'select') {
      const newStart = snapToNearestTick(mx - moveOffsetX, ticks, chartX, chartW, startDt, endDt);
      const bar = state.bars.find(b => b.id === movingBarId);
      if (!bar) return;
      const dur = parseDate(bar.end).getTime() - parseDate(bar.start).getTime();
      moveStartDt = newStart;
      moveEndDt   = new Date(newStart.getTime() + dur);
    }
    if (resizingBarId && $toolMode === 'select') {
      const snapped = snapToNearestTick(mx, ticks, chartX, chartW, startDt, endDt);
      if (resizeEdge === 'left') moveStartDt = snapped;
      else moveEndDt = snapped;
    }
  }

  function onSvgMouseUp(e: MouseEvent) {
    const svg = (e.currentTarget as SVGElement).getBoundingClientRect();
    const mx = e.clientX - svg.left;

    if (dragging && $toolMode === 'bar' && dragLane) {
      const s = snapToNearestTick(Math.min(dragStartX, mx), ticks, chartX, chartW, startDt, endDt);
      const en = snapToNearestTick(Math.max(dragStartX, mx), ticks, chartX, chartW, startDt, endDt);
      if (s.getTime() < en.getTime()) {
        recordUndo();
        const fmt = (d: Date) => `${d.getFullYear()}/${String(d.getMonth()+1).padStart(2,'0')}`;
        const newBar: Bar = {
          id: nextBarId(), label: '新規バー', lane: dragLane,
          start: fmt(s), end: fmt(en),
          style: Object.keys(state.styles)[0] || undefined,
        };
        ganttState.update(st => ({ ...st, bars: [...st.bars, newBar] }));
      }
    }
    dragging = false;
    dragLane = '';

    if (movingBarId) {
      if (moveStartDt && moveEndDt && moveStartDt < moveEndDt) {
        recordUndo();
        const fmt = (d: Date) => `${d.getFullYear()}/${String(d.getMonth()+1).padStart(2,'0')}`;
        ganttState.update(st => ({
          ...st,
          bars: st.bars.map(b =>
            b.id === movingBarId
              ? { ...b, start: fmt(moveStartDt!), end: fmt(moveEndDt!) }
              : b
          ),
        }));
      }
      movingBarId = null; moveStartDt = null; moveEndDt = null;
    }

    if (resizingBarId) {
      if (moveStartDt || moveEndDt) {
        recordUndo();
        const fmt = (d: Date) => `${d.getFullYear()}/${String(d.getMonth()+1).padStart(2,'0')}`;
        ganttState.update(st => ({
          ...st,
          bars: st.bars.map(b => {
            if (b.id !== resizingBarId) return b;
            const ns = resizeEdge === 'left' && moveStartDt ? fmt(moveStartDt) : b.start;
            const ne = resizeEdge === 'right' && moveEndDt  ? fmt(moveEndDt)  : b.end;
            return parseDate(ns) < parseDate(ne) ? { ...b, start: ns, end: ne } : b;
          }),
        }));
      }
      resizingBarId = null; resizeEdge = null; moveStartDt = null; moveEndDt = null;
    }
  }

  function onLaneMouseDown(e: MouseEvent, laneId: string) {
    if ($toolMode !== 'bar') return;
    const svg = (e.currentTarget as Element).closest('svg')!.getBoundingClientRect();
    dragStartX = e.clientX - svg.left;
    dragEndX   = dragStartX;
    dragLane   = laneId;
    dragging   = true;
  }

  function onBarMouseDown(e: MouseEvent, bar: Bar) {
    if ($toolMode !== 'select') return;
    e.stopPropagation();
    selectBar(bar.id);
    const svg = (e.currentTarget as Element).closest('svg')!.getBoundingClientRect();
    const mx = e.clientX - svg.left;
    const bx = barX(bar);
    const bxe = barXE(bar);
    const bw = bxe - bx;

    if (mx - bx <= 8) {
      resizingBarId = bar.id; resizeEdge = 'left';
      moveStartDt = parseDate(bar.start); moveEndDt = null;
    } else if (bxe - mx <= 8) {
      resizingBarId = bar.id; resizeEdge = 'right';
      moveStartDt = null; moveEndDt = parseDate(bar.end);
    } else {
      movingBarId = bar.id;
      moveOffsetX = mx - bx;
      moveStartDt = parseDate(bar.start);
      moveEndDt   = parseDate(bar.end);
    }
  }

  $: ghostBar = (() => {
    if (dragging && dragLane && $toolMode === 'bar') {
      return { x: Math.min(dragStartX, dragEndX), w: Math.abs(dragEndX - dragStartX) };
    }
    return null;
  })();
</script>

<!-- svelte-ignore a11y-no-static-element-interactions -->
<svg
  width="1000"
  height={svgHeight}
  style="display:block; background:#fff; user-select:none"
  on:mousemove={onSvgMouseMove}
  on:mouseup={onSvgMouseUp}
  on:mouseleave={onSvgMouseUp}
  role="img"
  aria-label="Gantt chart canvas"
>
  <!-- 1. 縦グリッド線 -->
  {#each ticks as tick}
    {@const tx = dateToX(tick, startDt, endDt, chartX, chartW)}
    <line x1={tx} y1={headerY} x2={tx} y2={chartBottom}
          stroke={layout.gridline_color} stroke-width={layout.gridline_width} />
  {/each}

  <!-- 2. レーン区切り線 -->
  {#each lanes as lane}
    {@const lb = laneTopMap[lane.id] + (subRowCounts[lane.id] ?? 1) * rowH}
    <line x1={inchToPx(MARGIN_IN)} y1={lb} x2={1000 - inchToPx(MARGIN_IN)} y2={lb}
          stroke={layout.separator_color} stroke-width={layout.separator_width} />
  {/each}

  <!-- 3. レーンラベル -->
  {#each lanes as lane}
    {@const lh = (subRowCounts[lane.id] ?? 1) * rowH}
    {@const ly = laneTopMap[lane.id] + lh / 2}
    <!-- svelte-ignore a11y-no-static-element-interactions -->
    <rect
      x={inchToPx(MARGIN_IN)} y={laneTopMap[lane.id]}
      width={labelColW - 2} height={lh}
      fill="transparent" cursor="pointer"
      on:mousedown={() => { if ($toolMode === 'bar') return; }}
      on:mousedown|stopPropagation={() => {
        import('../stores/ui').then(m => m.selectLane(lane.id));
      }}
      role="button"
      tabindex={-1}
    />
    <text x={inchToPx(MARGIN_IN) + 4} y={ly}
          dominant-baseline="middle" font-family="Meiryo, sans-serif"
          font-size={layout.lane_font_size} fill="#333333"
          pointer-events="none">
      {lane.label}
    </text>

    <!-- Bar モード用透明ヒット領域 -->
    {#if $toolMode === 'bar'}
      <!-- svelte-ignore a11y-no-static-element-interactions -->
      <rect
        x={chartX} y={laneTopMap[lane.id]}
        width={chartW} height={lh}
        fill="transparent" cursor="crosshair"
        on:mousedown={(e) => onLaneMouseDown(e, lane.id)}
        role="button" tabindex={-1}
      />
    {/if}
  {/each}

  <!-- 4. バー矩形 + 5. バーラベル -->
  {#each barsWR as bar}
    {#if bar.sub_row != null && bar.lane in laneTopMap}
      {@const bx  = barX(bar)}
      {@const bxe = barXE(bar)}
      {@const bw  = bxe - bx}
      {@const by  = laneTopMap[bar.lane] + bar.sub_row * rowH + barPad}
      {@const bh  = rowH - barPad * 2}
      {@const props = resolveBarProps(bar)}
      {@const isSelected = $selection.type === 'bar' && $selection.id === bar.id}
      {@const overflow = textOverflows(bar.label, props.font_size, bw)}

      {#if bw > 0}
        <!-- svelte-ignore a11y-no-static-element-interactions -->
        <rect
          x={bx} y={by} width={bw} height={bh}
          fill={props.fill} stroke={props.stroke}
          stroke-width={props.stroke_width}
          rx="2" cursor={$toolMode === 'select' ? 'pointer' : 'default'}
          on:mousedown={(e) => onBarMouseDown(e, bar)}
          role="button" tabindex={-1}
        />
        <!-- 選択ハイライト -->
        {#if isSelected}
          <rect x={bx-1} y={by-1} width={bw+2} height={bh+2}
                fill="none" stroke="#0066FF" stroke-width="2"
                stroke-dasharray="4,2" rx="3" pointer-events="none" />
        {/if}

        {#if overflow}
          <!-- バー外ラベル -->
          <text x={bxe + 4} y={by + bh/2}
                dominant-baseline="middle"
                font-family="Meiryo, sans-serif" font-size={props.font_size}
                fill="#333333" pointer-events="none" clip-path="none">
            {bar.label}
          </text>
        {:else}
          <!-- バー内ラベル -->
          <text x={bx + bw/2} y={by + bh/2}
                text-anchor="middle" dominant-baseline="middle"
                font-family="Meiryo, sans-serif" font-size={props.font_size}
                fill={props.text} pointer-events="none"
                clip-path="url(#clip-{bar.id})">
            {bar.label}
          </text>
          <clipPath id="clip-{bar.id}">
            <rect x={bx} y={by} width={bw} height={bh} />
          </clipPath>
        {/if}
      {/if}
    {/if}
  {/each}

  <!-- 移動中ゴースト -->
  {#if movingBarId && moveStartDt && moveEndDt}
    {@const gx = dateToX(moveStartDt, startDt, endDt, chartX, chartW)}
    {@const gxe = dateToX(moveEndDt, startDt, endDt, chartX, chartW)}
    {@const bar = state.bars.find(b => b.id === movingBarId)}
    {#if bar}
      {@const by = laneTopMap[bar.lane] + (bar.sub_row ?? 0) * rowH + barPad}
      {@const bh = rowH - barPad * 2}
      <rect x={gx} y={by} width={gxe-gx} height={bh}
            fill="#4472C4" opacity="0.4" rx="2" pointer-events="none" />
    {/if}
  {/if}

  <!-- Bar モード: ドラッグ中仮バー -->
  {#if ghostBar}
    <rect x={ghostBar.x} y={0} width={ghostBar.w} height={svgHeight}
          fill="#4472C4" opacity="0.15" pointer-events="none" />
  {/if}

  <!-- 6. ヘッダー日付ラベル -->
  {#each ticks as tick, i}
    {@const tx = dateToX(tick, startDt, endDt, chartX, chartW)}
    {@const nextTx = i < ticks.length - 1
        ? dateToX(ticks[i+1], startDt, endDt, chartX, chartW)
        : chartX + chartW}
    {@const label = formatTick(tick, i > 0 ? ticks[i-1] : null, tl.date_display, tl.date_format)}
    <text x={tx + 2} y={headerY + headerH/2}
          dominant-baseline="middle"
          font-family="Meiryo, sans-serif" font-size={layout.header_font_size}
          fill="#333333" pointer-events="none">
      {label}
    </text>
    <line x1={tx} y1={headerY} x2={tx} y2={headerY + headerH}
          stroke={layout.gridline_color} stroke-width={layout.gridline_width} />
  {/each}

  <!-- 7. タイトル -->
  {#if state.title}
    <text x={inchToPx(MARGIN_IN)} y={inchToPx(MARGIN_IN) + titleH / 2}
          dominant-baseline="middle"
          font-family="Meiryo, sans-serif" font-size="16"
          font-weight="bold" fill="#000000">
      {state.title}
    </text>
  {/if}
</svg>
