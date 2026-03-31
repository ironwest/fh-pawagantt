import type { GanttProjectData } from '../types';
import { GanttExportPptx, GanttSaveProject, GanttLoadProject } from '../../../wailsjs/go/main/App';

export function buildExportJson(state: GanttProjectData): string {
  const { _editor, ...exportable } = state as Record<string, unknown>;
  return JSON.stringify(
    { _editor: { version: '1.0', tool: 'gantt' }, ...exportable },
    null, 2,
  );
}

export async function exportPptx(state: GanttProjectData): Promise<string> {
  const json = buildExportJson(state);
  return GanttExportPptx(json, '');
}

export async function saveProject(state: GanttProjectData): Promise<string> {
  const json = buildExportJson(state);
  return GanttSaveProject(json);
}

export async function loadProject(): Promise<GanttProjectData> {
  const raw = await GanttLoadProject();
  return JSON.parse(raw) as GanttProjectData;
}
