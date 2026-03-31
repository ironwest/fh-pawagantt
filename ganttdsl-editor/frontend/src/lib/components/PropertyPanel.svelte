<script lang="ts">
  import { ganttState, recordUndo } from '../stores/ganttEditor';
  import { selection, clearSelection } from '../stores/ui';
  import type { Bar, Lane } from '../types';

  $: state = $ganttState;
  $: sel   = $selection;

  $: selectedBar  = sel.type === 'bar'  ? (state.bars.find(b => b.id === sel.id) ?? null) : null;
  $: selectedLane = sel.type === 'lane' ? (state.lanes.find(l => l.id === sel.id) ?? null) : null;

  // 選択中バー/レーンIDのスナップショット（テンプレートで !. を使わないため）
  $: barId  = selectedBar?.id  ?? '';
  $: laneId = selectedLane?.id ?? '';

  function updateBar(id: string, patch: Partial<Bar>) {
    recordUndo();
    ganttState.update(s => ({ ...s, bars: s.bars.map(b => b.id === id ? { ...b, ...patch } : b) }));
  }

  function updateLane(id: string, patch: Partial<Lane>) {
    recordUndo();
    ganttState.update(s => ({
      ...s,
      lanes: s.lanes.map(l => l.id === id ? { ...l, ...patch } : l),
      bars:  patch.id ? s.bars.map(b => b.lane === id ? { ...b, lane: patch.id } : b) : s.bars,
    }));
  }

  function deleteSelectedBar() {
    if (!barId) return;
    recordUndo();
    ganttState.update(s => ({ ...s, bars: s.bars.filter(b => b.id !== barId) }));
    clearSelection();
  }

  function deleteSelectedLane() {
    if (!laneId) return;
    recordUndo();
    ganttState.update(s => ({
      ...s,
      lanes: s.lanes.filter(l => l.id !== laneId),
      bars:  s.bars.filter(b => b.lane !== laneId),
    }));
    clearSelection();
  }

  function addLane() {
    recordUndo();
    const id = `LANE_${Date.now()}`;
    ganttState.update(s => ({ ...s, lanes: [...s.lanes, { id, label: '新規レーン' }] }));
  }

  function moveLane(id: string, dir: -1 | 1) {
    recordUndo();
    ganttState.update(s => {
      const idx = s.lanes.findIndex(l => l.id === id);
      if (idx < 0) return s;
      const next = idx + dir;
      if (next < 0 || next >= s.lanes.length) return s;
      const lanes = [...s.lanes];
      [lanes[idx], lanes[next]] = [lanes[next], lanes[idx]];
      return { ...s, lanes };
    });
  }

  function updateTitle(e: Event) {
    ganttState.update(s => ({ ...s, title: (e.target as HTMLInputElement).value }));
  }
  function updateTimeline(key: string, e: Event) {
    const v = (e.target as HTMLInputElement | HTMLSelectElement).value;
    ganttState.update(s => ({ ...s, timeline: { ...s.timeline, [key]: v } }));
  }

  function strVal(e: Event) { return (e.target as HTMLInputElement).value; }
  function selVal(e: Event) { return (e.target as HTMLSelectElement).value; }

  function selectLaneById(id: string) {
    import('../stores/ui').then(m => m.selectLane(id));
  }
</script>

<div class="panel">
  {#if selectedBar && barId}
    <h3>バー: {barId}</h3>
    <label>ラベル
      <input type="text" value={selectedBar.label}
             on:change={e => updateBar(barId, { label: strVal(e) })} />
    </label>
    <label>レーン
      <select value={selectedBar.lane}
              on:change={e => updateBar(barId, { lane: selVal(e) })}>
        {#each state.lanes as lane}
          <option value={lane.id}>{lane.label}</option>
        {/each}
      </select>
    </label>
    <label>開始日
      <input type="text" value={selectedBar.start}
             on:change={e => updateBar(barId, { start: strVal(e) })} />
    </label>
    <label>終了日
      <input type="text" value={selectedBar.end}
             on:change={e => updateBar(barId, { end: strVal(e) })} />
    </label>
    <label>スタイル
      <select value={selectedBar.style ?? ''}
              on:change={e => updateBar(barId, { style: selVal(e) || undefined })}>
        <option value="">（カスタム）</option>
        {#each Object.keys(state.styles) as sname}
          <option value={sname}>{sname}</option>
        {/each}
      </select>
    </label>
    <label>塗り色
      <input type="color" value={selectedBar.fill ?? '#BDD7EE'}
             on:change={e => updateBar(barId, { fill: strVal(e) })} />
    </label>
    <label>枠線色
      <input type="color" value={selectedBar.stroke ?? '#9DC3E6'}
             on:change={e => updateBar(barId, { stroke: strVal(e) })} />
    </label>
    <label>文字色
      <input type="color" value={selectedBar.text ?? '#000000'}
             on:change={e => updateBar(barId, { text: strVal(e) })} />
    </label>
    <button class="danger" on:click={deleteSelectedBar}>バーを削除</button>

  {:else if selectedLane && laneId}
    <h3>レーン: {laneId}</h3>
    <label>ラベル
      <input type="text" value={selectedLane.label}
             on:change={e => updateLane(laneId, { label: strVal(e) })} />
    </label>
    <label>ID（英数字・_）
      <input type="text" value={selectedLane.id}
             on:change={e => updateLane(laneId, { id: strVal(e) })} />
    </label>
    <div class="row">
      <button on:click={() => moveLane(laneId, -1)}>↑</button>
      <button on:click={() => moveLane(laneId, 1)}>↓</button>
    </div>
    <button class="danger" on:click={deleteSelectedLane}>レーンを削除</button>

  {:else}
    <h3>プロジェクト設定</h3>
    <label>タイトル
      <input type="text" value={state.title ?? ''} on:input={updateTitle} />
    </label>

    <h4>タイムライン</h4>
    <label>開始 <input type="text" value={state.timeline.start}
      on:change={e => updateTimeline('start', e)} /></label>
    <label>終了 <input type="text" value={state.timeline.end}
      on:change={e => updateTimeline('end', e)} /></label>
    <label>単位 <input type="text" value={state.timeline.unit}
      on:change={e => updateTimeline('unit', e)} /></label>
    <label>表示モード
      <select value={state.timeline.date_display}
              on:change={e => updateTimeline('date_display', e)}>
        <option value="auto">auto</option>
        <option value="full">full</option>
        <option value="short">short</option>
      </select>
    </label>
    <label>日付書式 <input type="text" value={state.timeline.date_format}
      on:change={e => updateTimeline('date_format', e)} /></label>

    <h4>レーン管理</h4>
    {#each state.lanes as lane}
      <div class="lane-item">
        <span>{lane.label}</span>
        <button on:click={() => selectLaneById(lane.id)}>編集</button>
      </div>
    {/each}
    <button on:click={addLane}>+ レーンを追加</button>
  {/if}
</div>

<style>
  .panel {
    padding: 12px;
    font-size: 13px;
    overflow-y: auto;
    height: 100%;
    box-sizing: border-box;
  }
  h3 { margin: 0 0 8px; font-size: 14px; color: #333; }
  h4 { margin: 12px 0 4px; font-size: 13px; color: #555; }
  label {
    display: flex;
    flex-direction: column;
    margin-bottom: 8px;
    font-size: 12px;
    color: #555;
  }
  input, select {
    margin-top: 2px;
    padding: 4px 6px;
    border: 1px solid #ccc;
    border-radius: 3px;
    font-size: 12px;
  }
  input[type="color"] { height: 28px; padding: 2px; }
  button {
    padding: 4px 10px;
    border: 1px solid #bbb;
    border-radius: 3px;
    background: #f5f5f5;
    cursor: pointer;
    font-size: 12px;
    margin-top: 4px;
  }
  button:hover { background: #e8e8e8; }
  button.danger { background: #fdecea; border-color: #e74c3c; color: #c0392b; }
  button.danger:hover { background: #fadbd8; }
  .row { display: flex; gap: 4px; }
  .lane-item {
    display: flex;
    justify-content: space-between;
    align-items: center;
    padding: 3px 0;
    border-bottom: 1px solid #eee;
    font-size: 12px;
  }
</style>
