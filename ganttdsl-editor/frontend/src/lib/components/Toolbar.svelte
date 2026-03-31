<script lang="ts">
  import { toolMode, clearSelection } from '../stores/ui';
  import { ganttState, undo, redo, recordUndo } from '../stores/ganttEditor';
  import { exportPptx, saveProject, loadProject } from '../utils/export';

  let statusMsg = '';
  let statusError = false;

  function setStatus(msg: string, err = false) {
    statusMsg = msg;
    statusError = err;
    setTimeout(() => { statusMsg = ''; }, 3000);
  }

  async function handleExport() {
    try {
      const path = await exportPptx($ganttState);
      setStatus(`✓ ${path} を生成しました`);
    } catch (e) {
      setStatus(`エラー: ${e}`, true);
    }
  }

  async function handleSave() {
    try {
      const path = await saveProject($ganttState);
      setStatus(`✓ 保存しました: ${path}`);
    } catch (e) {
      setStatus(`エラー: ${e}`, true);
    }
  }

  async function handleLoad() {
    try {
      recordUndo();
      const data = await loadProject();
      ganttState.set(data);
      clearSelection();
      setStatus('✓ プロジェクトを読み込みました');
    } catch (e) {
      setStatus(`エラー: ${e}`, true);
    }
  }
</script>

<svelte:window
  on:keydown={(e) => {
    if (e.key === 'v' || e.key === 'V' || e.key === 'Escape') toolMode.set('select');
    if (e.key === 'b' || e.key === 'B') toolMode.set('bar');
    if (e.key === 'l' || e.key === 'L') toolMode.set('lane');
    if ((e.key === 'z' || e.key === 'Z') && (e.ctrlKey || e.metaKey) && e.shiftKey) redo();
    else if ((e.key === 'z' || e.key === 'Z') && (e.ctrlKey || e.metaKey)) undo();
    if ((e.key === 's' || e.key === 'S') && (e.ctrlKey || e.metaKey)) { e.preventDefault(); handleSave(); }
    if ((e.key === 'o' || e.key === 'O') && (e.ctrlKey || e.metaKey)) { e.preventDefault(); handleLoad(); }
    if ((e.key === 'e' || e.key === 'E') && (e.ctrlKey || e.metaKey)) { e.preventDefault(); handleExport(); }
  }}
/>

<div class="toolbar">
  <div class="tool-group">
    <button class:active={$toolMode === 'select'} on:click={() => toolMode.set('select')} title="Select (V)">
      ▶ Select
    </button>
    <button class:active={$toolMode === 'bar'} on:click={() => toolMode.set('bar')} title="Add Bar (B)">
      ▬ Bar
    </button>
    <button class:active={$toolMode === 'lane'} on:click={() => toolMode.set('lane')} title="Add Lane (L)">
      ≡ Lane
    </button>
  </div>
  <div class="tool-group">
    <button on:click={undo} title="Undo (Ctrl+Z)">↩ Undo</button>
    <button on:click={redo} title="Redo (Ctrl+Shift+Z)">↪ Redo</button>
  </div>
  <div class="tool-group">
    <button on:click={handleSave} title="Save (Ctrl+S)">💾 保存</button>
    <button on:click={handleLoad} title="Open (Ctrl+O)">📂 開く</button>
    <button class="export-btn" on:click={handleExport} title="Export pptx (Ctrl+E)">⬇ pptx 出力</button>
  </div>
  {#if statusMsg}
    <span class="status" class:error={statusError}>{statusMsg}</span>
  {/if}
</div>

<style>
  .toolbar {
    display: flex;
    align-items: center;
    gap: 8px;
    padding: 6px 12px;
    background: #f0f0f0;
    border-bottom: 1px solid #ccc;
    flex-wrap: wrap;
  }
  .tool-group {
    display: flex;
    gap: 4px;
  }
  button {
    padding: 4px 10px;
    border: 1px solid #bbb;
    border-radius: 4px;
    background: #fff;
    cursor: pointer;
    font-size: 12px;
  }
  button:hover { background: #e8e8e8; }
  button.active { background: #4472C4; color: #fff; border-color: #2f5496; }
  .export-btn { background: #4472C4; color: #fff; border-color: #2f5496; }
  .export-btn:hover { background: #2f5496; }
  .status {
    font-size: 12px;
    color: #2a7a2a;
    padding: 2px 8px;
  }
  .status.error { color: #c0392b; }
</style>
