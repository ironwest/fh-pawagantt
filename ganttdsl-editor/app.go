package main

import (
	"context"
	"encoding/json"
	"fmt"
	"os"
	"os/exec"
	"path/filepath"

	"github.com/wailsapp/wails/v2/pkg/runtime"
)

// App struct
type App struct {
	ctx            context.Context
	ganttPythonDir string
}

// NewApp creates a new App application struct
func NewApp() *App {
	return &App{}
}

// startup is called when the app starts. The context is saved
// so we can call the runtime methods
func (a *App) startup(ctx context.Context) {
	a.ctx = ctx

	// ganttdsl.py のパス解決（優先順）
	// 1. 環境変数 GANTTDSL_PYTHON_DIR
	// 2. 実行ファイルと同階層の ganttdsl/ ディレクトリ
	// 3. ホームディレクトリ ~/.ganttdsl/
	if dir := os.Getenv("GANTTDSL_PYTHON_DIR"); dir != "" {
		a.ganttPythonDir = dir
		return
	}

	exe, err := os.Executable()
	if err == nil {
		candidate := filepath.Join(filepath.Dir(exe), "ganttdsl")
		if _, err := os.Stat(filepath.Join(candidate, "ganttdsl.py")); err == nil {
			a.ganttPythonDir = candidate
			return
		}
	}

	home, err := os.UserHomeDir()
	if err == nil {
		candidate := filepath.Join(home, ".ganttdsl")
		if _, err := os.Stat(filepath.Join(candidate, "ganttdsl.py")); err == nil {
			a.ganttPythonDir = candidate
			return
		}
	}

	// 開発時: リポジトリ内の ganttdsl/ を相対パスで解決
	cwd, _ := os.Getwd()
	a.ganttPythonDir = filepath.Join(cwd, "..", "ganttdsl")
}

// GanttExportPptx は中間 JSON を受け取り ganttdsl.py で pptx を生成する。
func (a *App) GanttExportPptx(jsonData string, outputPath string) (string, error) {
	if outputPath == "" {
		var err error
		outputPath, err = runtime.SaveFileDialog(a.ctx, runtime.SaveDialogOptions{
			Title:           "PowerPoint を保存",
			DefaultFilename: "output.pptx",
			Filters: []runtime.FileFilter{
				{DisplayName: "PowerPoint (*.pptx)", Pattern: "*.pptx"},
			},
		})
		if err != nil || outputPath == "" {
			return "", fmt.Errorf("保存先が選択されませんでした")
		}
	}

	// 一時 JSON ファイルへ書き込み
	tmpFile, err := os.CreateTemp("", "ganttdsl-*.json")
	if err != nil {
		return "", fmt.Errorf("一時ファイル作成エラー: %w", err)
	}
	defer os.Remove(tmpFile.Name())
	if _, err := tmpFile.WriteString(jsonData); err != nil {
		return "", fmt.Errorf("一時ファイル書き込みエラー: %w", err)
	}
	tmpFile.Close()

	cmd := exec.Command("uv", "run", "ganttdsl.py", tmpFile.Name(), "-o", outputPath)
	cmd.Dir = a.ganttPythonDir
	output, err := cmd.CombinedOutput()
	if err != nil {
		return "", fmt.Errorf("pptx 生成エラー: %s\n%s", err, string(output))
	}
	return outputPath, nil
}

// GanttSaveProject は中間 JSON を .gantt.json ファイルに保存する。
func (a *App) GanttSaveProject(jsonData string) (string, error) {
	path, err := runtime.SaveFileDialog(a.ctx, runtime.SaveDialogOptions{
		Title:           "プロジェクトを保存",
		DefaultFilename: "project.gantt.json",
		Filters: []runtime.FileFilter{
			{DisplayName: "Gantt Project (*.gantt.json)", Pattern: "*.gantt.json"},
			{DisplayName: "JSON (*.json)", Pattern: "*.json"},
		},
	})
	if err != nil || path == "" {
		return "", fmt.Errorf("保存先が選択されませんでした")
	}

	// _editor メタデータを追加
	var data map[string]interface{}
	if err := json.Unmarshal([]byte(jsonData), &data); err != nil {
		return "", fmt.Errorf("JSON パースエラー: %w", err)
	}
	data["_editor"] = map[string]string{"version": "1.0", "tool": "gantt"}

	out, err := json.MarshalIndent(data, "", "  ")
	if err != nil {
		return "", fmt.Errorf("JSON エンコードエラー: %w", err)
	}

	if err := os.WriteFile(path, out, 0644); err != nil {
		return "", fmt.Errorf("ファイル書き込みエラー: %w", err)
	}
	return path, nil
}

// GanttLoadProject は .gantt.json ファイルを読み込んで JSON 文字列を返す。
func (a *App) GanttLoadProject() (string, error) {
	path, err := runtime.OpenFileDialog(a.ctx, runtime.OpenDialogOptions{
		Title: "プロジェクトを開く",
		Filters: []runtime.FileFilter{
			{DisplayName: "Gantt Project (*.gantt.json, *.json)", Pattern: "*.gantt.json;*.json"},
		},
	})
	if err != nil || path == "" {
		return "", fmt.Errorf("ファイルが選択されませんでした")
	}

	data, err := os.ReadFile(path)
	if err != nil {
		return "", fmt.Errorf("ファイル読み込みエラー: %w", err)
	}
	return string(data), nil
}
