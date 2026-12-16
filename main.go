package main

import (
	"bufio"
	"bytes"
	"context"
	"embed"
	"encoding/json"
	"errors"
	"fmt"
	"io/fs"
	"os"
	"os/exec"
	"path/filepath"
	"strings"
	"sync/atomic"
	"syscall"

	"github.com/wailsapp/wails/v2"
	"github.com/wailsapp/wails/v2/pkg/options"
	"github.com/wailsapp/wails/v2/pkg/options/assetserver"
	"github.com/wailsapp/wails/v2/pkg/options/windows"
	wr "github.com/wailsapp/wails/v2/pkg/runtime"
	win "golang.org/x/sys/windows"
)

//go:embed all:ui/dist
var frontend embed.FS

//go:embed ui/package.json
var manifest []byte

var product struct {
	Name string `json:"productName"`
}

type App struct {
	ctx     context.Context
	running atomic.Int32
	edited  atomic.Bool
}

func (a *App) startup(ctx context.Context) { a.ctx = ctx }

func (a *App) Editing(changed bool) { a.edited.Store(changed) }

// Accept local files dropped on the .exe or provided by a Windows shortcut.
func (a *App) Inputs() []string {
	var inputs []string
	for _, name := range os.Args[1:] {
		if strings.HasPrefix(name, "-") {
			continue
		}
		if full, err := filepath.Abs(name); err == nil {
			inputs = append(inputs, full)
		}
	}
	return inputs
}

func (a *App) Pick(kind string, start string) ([]string, error) {
	if !filepath.IsAbs(start) || strings.HasPrefix(start, "\\\\") {
		start = ""
	} else if d, err := os.Stat(start); err != nil || !d.IsDir() {
		start = ""
	}
	if start == "" {
		start, _ = os.UserHomeDir()
	}
	patterns := map[string]string{
		"source": "*.md;*.markdown;*.html;*.htm;*.mobi;*.docx;*.png;*.jpeg;*.jpg;*.pdf",
		"image":  "*.png;*.jpeg;*.jpg", "md": "*.md;*.markdown", "docx": "*.docx", "html": "*.html;*.htm",
		"mobi": "*.mobi", "png": "*.png", "jpeg": "*.jpeg;*.jpg", "pdf": "*.pdf", "json": "*.json"}
	if kind == "folder" || kind == "project" {
		title := "选择输出目录"
		if kind == "project" {
			title = "打开 " + product.Name + " 工程目录（包含 document.json）"
		}
		dir, err := wr.OpenDirectoryDialog(a.ctx, wr.OpenDialogOptions{Title: title, DefaultDirectory: start, CanCreateDirectories: kind == "folder"})
		if dir == "" {
			return []string{}, err
		}
		return []string{dir}, err
	}
	pattern, ok := patterns[kind]
	if !ok {
		return nil, errors.New("无效的文件筛选条件")
	}
	opts := wr.OpenDialogOptions{Title: "选择文件", DefaultDirectory: start, Filters: []wr.FileFilter{{DisplayName: "支持的文件", Pattern: pattern}}}
	if kind == "pdf" || kind == "json" {
		file, err := wr.OpenFileDialog(a.ctx, opts)
		if file == "" {
			return []string{}, err
		}
		return []string{file}, err
	}
	return wr.OpenMultipleFilesDialog(a.ctx, opts)
}

func (a *App) Open(path string, folder bool) error {
	if !filepath.IsAbs(path) || strings.HasPrefix(path, "\\\\") {
		return errors.New("请选择本机文件")
	}
	if folder {
		path = filepath.Dir(path)
	}
	info, err := os.Stat(path)
	if err != nil {
		return errors.New("找不到文件，它可能已被移动")
	}
	if !info.IsDir() {
		switch strings.ToLower(filepath.Ext(path)) {
		case ".pdf", ".md", ".png", ".jpeg", ".jpg", ".html":
		default:
			return errors.New("不能打开此类文件")
		}
	}
	verb, _ := win.UTF16PtrFromString("open")
	name, err := win.UTF16PtrFromString(path)
	if err != nil {
		return err
	}
	return win.ShellExecute(0, verb, name, nil, nil, win.SW_SHOWNORMAL)
}

func (a *App) Copy(s string) error { return wr.ClipboardSetText(a.ctx, s) }

func (a *App) Files(paths []string) []map[string]any {
	result := make([]map[string]any, 0, len(paths))
	for _, p := range paths {
		if !filepath.IsAbs(p) || strings.HasPrefix(p, "\\\\") {
			continue
		}
		info, err := os.Stat(p)
		if err == nil {
			result = append(result, map[string]any{"path": p, "name": info.Name(), "size": info.Size(), "dir": info.IsDir()})
		}
	}
	return result
}

func engine() string {
	exe, _ := os.Executable()
	return filepath.Join(filepath.Dir(exe), "folio-cli.exe")
}

type response struct {
	Progress []int           `json:"progress"`
	Error    string          `json:"error"`
	Result   json.RawMessage `json:"result"`
}

// Use argument arrays and a JSON pipe. No user paths or paper content enter a shell command.
func (a *App) Run(request string) (string, error) {
	if !json.Valid([]byte(request)) {
		return "", errors.New("无效请求")
	}
	a.running.Add(1)
	defer a.running.Add(-1)
	cmd := exec.CommandContext(a.ctx, engine(), "rpc")
	cmd.SysProcAttr = &syscall.SysProcAttr{HideWindow: true, CreationFlags: win.CREATE_NO_WINDOW}
	cmd.Dir = filepath.Dir(engine())
	cmd.Stdin = strings.NewReader(request)
	pipe, err := cmd.StdoutPipe()
	if err != nil {
		return "", err
	}
	var stderr bytes.Buffer
	cmd.Stderr = &stderr
	if err = cmd.Start(); err != nil {
		return "", errors.New("无法启动 folio-cli.exe，请保留完整程序目录")
	}
	scan := bufio.NewScanner(pipe)
	scan.Buffer(make([]byte, 65536), 64<<20)
	var result string
	var failure string
	for scan.Scan() {
		var msg response
		if json.Unmarshal(scan.Bytes(), &msg) != nil {
			continue
		}
		if len(msg.Progress) == 2 {
			wr.EventsEmit(a.ctx, "progress", msg.Progress[0], msg.Progress[1])
		}
		if msg.Error != "" {
			failure = msg.Error
		}
		if msg.Result != nil {
			result = string(msg.Result)
		}
	}
	if err := scan.Err(); err != nil {
		cmd.Process.Kill()
		cmd.Wait()
		return "", errors.New("本页内容过大，无法在客户端预览")
	}
	err = cmd.Wait()
	if failure != "" {
		return "", errors.New(failure)
	}
	if err != nil || result == "" {
		return "", fmt.Errorf("引擎未返回结果。请在命令行运行 folio-cli.exe doctor 检查环境（%v）", err)
	}
	return result, nil
}

func (a *App) beforeClose(ctx context.Context) bool {
	if a.running.Load() == 0 {
		if a.edited.Load() {
			_, _ = wr.MessageDialog(ctx, wr.MessageDialogOptions{Type: wr.InfoDialog, Title: "译文尚未保存", Message: "请先回到论文翻译，保存本页修改或撤销修改，然后再关闭窗口。"})
			return true
		}
		return false
	}
	_, _ = wr.MessageDialog(ctx, wr.MessageDialogOptions{Type: wr.InfoDialog, Title: "任务正在执行", Message: "正在安全处理本地文件。请等待当前操作完成后关闭，连续翻译可先点击暂停。"})
	return true
}

// WebView2 normally keys the profile by executable name. Keep existing settings
// and recent projects when upgrading, without copying or moving user data.
func webviewProfile() string {
	root := os.Getenv("APPDATA")
	if root == "" {
		return ""
	}
	for _, exe := range []string{product.Name + ".exe", "Folio.exe"} {
		dir := filepath.Join(root, exe)
		if info, err := os.Stat(filepath.Join(dir, "EBWebView")); err == nil && info.IsDir() {
			return dir
		}
	}
	return ""
}

func main() {
	if err := json.Unmarshal(manifest, &product); err != nil || product.Name == "" {
		panic("missing productName in ui/package.json")
	}
	app := &App{}
	assets, err := fs.Sub(frontend, "ui/dist")
	if err != nil {
		panic(err)
	}
	err = wails.Run(&options.App{
		Title: product.Name + "  ·  文档转换与论文翻译", Width: 1150, Height: 790, MinWidth: 920, MinHeight: 655,
		BackgroundColour: options.NewRGB(248, 249, 252),
		AssetServer:      &assetserver.Options{Assets: assets}, OnStartup: app.startup, OnBeforeClose: app.beforeClose,
		DragAndDrop: &options.DragAndDrop{EnableFileDrop: true},
		Bind:        []interface{}{app},
		Windows:     &windows.Options{Theme: windows.Light, WebviewUserDataPath: webviewProfile()},
	})
	if err != nil {
		println(err.Error())
	}
}
