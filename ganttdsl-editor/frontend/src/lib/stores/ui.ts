import { writable } from 'svelte/store';
import type { ToolMode, Selection } from '../types';

export const toolMode = writable<ToolMode>('select');
export const selection = writable<Selection>({ type: null, id: null });

export function clearSelection() {
  selection.set({ type: null, id: null });
}

export function selectBar(id: string) {
  selection.set({ type: 'bar', id });
}

export function selectLane(id: string) {
  selection.set({ type: 'lane', id });
}
