# 🖥️ 翻译助手 (Translation Helper)

一款 macOS 桌面翻译工具，支持**文本翻译**和**截图翻译**，基于 PyQt6 构建。

## 功能特性

- 🔤 **英文→中文翻译** — 输入英文文本，一键翻译为中文
- 📷 **截图翻译** — 区域截图后自动 OCR 识别并翻译
- 🎯 **悬浮窗口** — 始终置顶，方便随时使用
- 📋 **复制结果** — 一键复制翻译结果
- 🚀 **快捷键** — `Ctrl+Return` 快速翻译
- 🗑️ **清空** — 一键清空输入和结果

## 效果预览

应用界面（暗色主题）：

![screenshot](screenshot.png)

1. 在输入框输入英文文本，点击"翻译"或按 `Ctrl+Return`
2. 点击"截图翻译"，框选屏幕区域，自动 OCR 识别后翻译
3. 点击"复制结果"将翻译内容复制到剪贴板

## 技术栈

| 组件 | 技术 |
|------|------|
| UI 框架 | PyQt6 |
| 翻译引擎 | deep-translator (MyMemoryTranslator) |
| 文字识别 | macOS Vision 框架 (via PyObjC) |
| 截图 | macOS 原生 `screencapture` 命令 |
| 打包 | PyInstaller |

## 快速开始

### 1. 安装依赖

```bash
pip3 install PyQt6 deep-translator
```

### 2. 运行

```bash
python3 translator.py
```

### 3. 打包为 .app（可选）

```bash
pip3 install pyinstaller
pyinstaller TranslatorApp.spec
```

## 使用说明

### 文本翻译

1. 在输入框中粘贴或输入英文文本
2. 点击 **🔄 翻译** 按钮，或按 `Ctrl+Return`
3. 翻译结果显示在下方区域

### 截图翻译

1. 点击 **🎯 截图翻译** 按钮
2. 窗口隐藏后，鼠标拖拽选择要翻译的区域
3. 松开鼠标后自动识别文字并翻译
4. 按 `ESC` 取消截图

### 其他操作

- **📋 复制结果** — 将翻译结果复制到系统剪贴板
- **🗑 清空** — 清空输入框和结果区域
- 关闭窗口会最小化到菜单栏，不会退出应用
- 右键点击菜单栏图标可退出应用

## 项目结构

```
Translator/
├── translator.py          # 主程序源码
├── requirements.txt       # Python 依赖
├── TranslatorApp.spec     # PyInstaller 打包配置
└── README.md              # 本文件
```

## 许可证

MIT License
