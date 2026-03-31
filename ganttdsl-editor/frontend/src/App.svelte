<script lang="ts">
  import Toolbar from './lib/components/Toolbar.svelte';
  import GanttCanvas from './lib/components/GanttCanvas.svelte';
  import PropertyPanel from './lib/components/PropertyPanel.svelte';
  import { ganttState, recordUndo } from './lib/stores/ganttEditor';
  import { selection, clearSelection } from './lib/stores/ui';

  // Deleteキーでバーを削除
  function onKeyDown(e: KeyboardEvent) {
    if ((e.key === 'Delete' || e.key === 'Backspace') && $selection.type === 'bar' && $selection.id) {
      recordUndo();
      ganttState.update(s => ({ ...s, bars: s.bars.filter(b => b.id !== $selection.id) }));
      clearSelection();
    }
  }
</script>

<svelte:window on:keydown={onKeyDown} />

<div class="app">
  <Toolbar />
  <div class="main">
    <div class="canvas-area">
      <GanttCanvas />
    </div>
    <div class="property-panel">
      <PropertyPanel />
    </div>
  </div>
</div>

<style>
  :global(body) {
    margin: 0;
    font-family: 'Meiryo', 'Segoe UI', sans-serif;
    background: #fff;
  }
  .app {
    display: flex;
    flex-direction: column;
    height: 100vh;
    overflow: hidden;
  }
  .main {
    display: flex;
    flex: 1;
    overflow: hidden;
  }
  .canvas-area {
    flex: 1;
    overflow: auto;
    background: #f8f8f8;
    padding: 8px;
  }
  .property-panel {
    width: 260px;
    min-width: 220px;
    border-left: 1px solid #ccc;
    background: #fff;
    overflow: hidden;
  }
</style>
