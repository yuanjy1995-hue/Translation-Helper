#!/usr/bin/env python3
"""
Mac 悬浮翻译窗口 + 截图翻译
依赖: PyQt6, deep-translator
安装: pip3 install PyQt6 deep-translator
运行: python3 translator.py
"""

import sys
import subprocess
import os
import time as _time

from PyQt6.QtWidgets import (
    QApplication, QWidget, QVBoxLayout, QHBoxLayout,
    QTextEdit, QPushButton, QLabel
)
from PyQt6.QtCore import Qt, QTimer, QRect, QPoint, pyqtSignal
from PyQt6.QtGui import (
    QKeySequence, QPainter, QPixmap, QColor, QIcon,
    QPen, QClipboard, QShortcut
)


# ──────────────────────────────────────────
# 翻译引擎
# ──────────────────────────────────────────
def translate_text(text: str) -> str:
    if not text.strip():
        return ""
    try:
        from deep_translator import MyMemoryTranslator
        result = MyMemoryTranslator(source='en-US', target='zh-CN').translate(text.strip())
        return result if result else "翻译失败"
    except Exception as e:
        return f"翻译失败: {str(e)}"


# ──────────────────────────────────────────
# OCR（macOS Vision via PyObjC）
# ──────────────────────────────────────────
def ocr_image(image_path: str) -> str:
    if not os.path.exists(image_path) or os.path.getsize(image_path) == 0:
        return ""
    try:
        from AppKit import NSImage, NSURL, NSData
        import Vision
        url = NSURL.fileURLWithPath_(image_path)
        data = NSData.dataWithContentsOfURL_(url)
        if not data:
            return ""
        nsimage = NSImage.alloc().initWithData_(data)
        if not nsimage:
            return ""
        cgimage_result = nsimage.CGImageForProposedRect_context_hints_(None, None, None)
        if not cgimage_result:
            return ""
        cgimage = cgimage_result[0]  # returns (CGImage, rect) tuple
        if not cgimage:
            return ""
        request = Vision.VNRecognizeTextRequest.alloc().init()
        request.setRecognitionLevel_(1)
        request.setUsesLanguageCorrection_(True)
        handler = Vision.VNImageRequestHandler.alloc().initWithCGImage_options_(cgimage, None)
        handler.performRequests_error_([request], None)
        results = request.results()
        if not results:
            return ""
        texts = []
        for r in results:
            cand = r.topCandidates_(1)[0]
            if cand:
                texts.append(cand.string())
        return '\n'.join(texts)
    except Exception as e:
        return f"OCR error: {str(e)}"


# ──────────────────────────────────────────
# 截图（macOS 原生交互式）
# ──────────────────────────────────────────
def capture_interactive_region() -> str:
    """调用 macOS 原生截图（十字选区），返回截图路径"""
    path = "/tmp/translator_screenshot.png"
    if os.path.exists(path):
        os.remove(path)

    script = f'''
    do shell script "/usr/sbin/screencapture -i -s -x '{path}' 2>/dev/null"
    '''
    try:
        subprocess.run(["osascript", "-e", script], timeout=30)
    except Exception:
        return None

    if os.path.exists(path) and os.path.getsize(path) > 0:
        return path
    return None


# ──────────────────────────────────────────
# 全屏截图选择器
# ──────────────────────────────────────────
class ScreenSelector(QWidget):
    finished = pyqtSignal()

    def __init__(self, fullscreen_pixmap):
        super().__init__()
        self.fullscreen = fullscreen_pixmap
        self.start = QPoint()
        self.end = QPoint()
        self.path = "/tmp/translator_screenshot.png"
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint |
            Qt.WindowType.WindowStaysOnTopHint
        )
        self.set_fullscreen()

    def set_fullscreen(self):
        screen = QApplication.primaryScreen()
        if screen:
            self.setGeometry(screen.geometry())
        self.showFullScreen()
        self.raise_()

    def paintEvent(self, event):
        painter = QPainter(self)

        # 1. 画全屏截图背景
        if not self.fullscreen.isNull():
            painter.drawPixmap(self.rect(), self.fullscreen)
        else:
            painter.fillRect(self.rect(), QColor(30, 30, 30))

        # 2. 半透明暗色遮罩
        painter.fillRect(self.rect(), QColor(0, 0, 0, 100))

        # 3. 画选框
        if not self.start.isNull() and not self.end.isNull():
            r = self.selected_rect()
            # 清除选区遮罩，显示原始截图
            painter.setCompositionMode(QPainter.CompositionMode.CompositionMode_Clear)
            painter.fillRect(r, Qt.GlobalColor.transparent)
            painter.drawRect(r)

            # 青色选框
            painter.setCompositionMode(QPainter.CompositionMode.CompositionMode_SourceOver)
            painter.setPen(QPen(QColor(0, 210, 255), 2))
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.drawRect(r)

            # 尺寸
            painter.setPen(QPen(QColor(0, 210, 255), 1))
            painter.drawText(r.topLeft() + QPoint(6, 18), f"{r.width()} × {r.height()}")

        # 4. 中央提示文字
        if self.start.isNull():
            painter.setPen(QPen(Qt.GlobalColor.white, 2))
            painter.drawText(
                self.rect(),
                Qt.AlignmentFlag.AlignCenter,
                "拖动选择翻译区域，按 ESC 取消"
            )

    def selected_rect(self) -> QRect:
        return QRect(
            min(self.start.x(), self.end.x()),
            min(self.start.y(), self.end.y()),
            abs(self.end.x() - self.start.x()),
            abs(self.end.y() - self.start.y())
        )

    def mousePressEvent(self, event):
        self.start = event.position().toPoint()
        self.end = self.start
        self.update()

    def mouseMoveEvent(self, event):
        self.end = event.position().toPoint()
        self.update()

    def mouseReleaseEvent(self, event):
        self.end = event.position().toPoint()
        r = self.selected_rect()
        if r.width() > 5 and r.height() > 5 and not self.fullscreen.isNull():
            self.fullscreen.copy(r).save(self.path)
        self.close()
        self.finished.emit()

    def keyPressEvent(self, event):
        if event.key() == Qt.Key.Key_Escape:
            self.path = None
            self.close()
            self.finished.emit()
        super().keyPressEvent(event)


# ──────────────────────────────────────────
# 主窗口
# ──────────────────────────────────────────
class TranslatorWindow(QWidget):
    def __init__(self):
        super().__init__()
        self.selector = None
        self.fullscreen = None
        self.init_ui()

    def init_ui(self):
        self.setWindowTitle("翻译助手")
        self.setFixedSize(440, 560)
        self.setWindowFlags(
            Qt.WindowType.Window |
            Qt.WindowType.WindowStaysOnTopHint |
            Qt.WindowType.WindowCloseButtonHint |
            Qt.WindowType.WindowMinimizeButtonHint
        )
        self.setStyleSheet("""
            * {
                background-color: #1e1e1e;
                color: #e0e0e0;
                font-family: Helvetica Neue, Helvetica, Arial, sans-serif;
                font-size: 14px;
            }
            QTextEdit {
                background-color: #2d2d2d;
                border: 1px solid #444;
                border-radius: 10px;
                padding: 10px;
            }
            QPushButton {
                color: white;
                border: none;
                border-radius: 8px;
                font-weight: bold;
                padding: 8px;
            }
            QPushButton:hover { opacity: 0.85; }
            QLabel { color: #aaa; }
        """)

        layout = QVBoxLayout()
        layout.setSpacing(10)
        layout.setContentsMargins(16, 16, 16, 16)

        layout.addWidget(QLabel("🔄 翻译助手"))

        self.input_area = QTextEdit()
        self.input_area.setPlaceholderText("输入英文文本...")
        self.input_area.setFixedHeight(150)
        layout.addWidget(self.input_area)

        btn_row = QHBoxLayout()
        btn_row.setSpacing(8)

        for label, color, slot in [
            ("🔄 翻译", "#0078d4", self.do_translate),
            ("🎯 截图翻译", "#107c41", self.do_screenshot),
            ("🗑 清空", "#3d3d3d", self.clear_all),
        ]:
            btn = QPushButton(label)
            btn.setFixedHeight(40)
            btn.setStyleSheet(f"background-color: {color};")
            btn.clicked.connect(slot)
            btn_row.addWidget(btn)
        layout.addLayout(btn_row)

        layout.addWidget(QLabel("翻译结果："))

        self.output_area = QTextEdit()
        self.output_area.setReadOnly(True)
        self.output_area.setFixedHeight(200)
        layout.addWidget(self.output_area)

        copy_btn = QPushButton("📋 复制结果")
        copy_btn.setFixedHeight(36)
        copy_btn.setStyleSheet("""
            background-color: #2d2d2d;
            border: 1px solid #555;
            color: #e0e0e0;
            font-weight: bold;
        """)
        copy_btn.clicked.connect(self.copy_result)
        layout.addWidget(copy_btn)

        hint = QLabel("💡 Ctrl+Return 翻译 | 关闭窗口最小化到菜单栏")
        hint.setStyleSheet("color: #666; font-size: 11px;")
        layout.addWidget(hint)

        self.setLayout(layout)
        QShortcut(QKeySequence("Ctrl+Return"), self).activated.connect(self.do_translate)

    def show_window(self):
        self.show()
        self.raise_()
        self.activateWindow()
        # 确保窗口在屏幕中央
        screen = QApplication.primaryScreen()
        if screen:
            r = screen.availableGeometry()
            self.move((r.width() - self.width()) // 2 + r.left(), (r.height() - self.height()) // 2 + r.top())

    def do_translate(self):
        text = self.input_area.toPlainText().strip()
        if not text:
            self.output_area.setPlainText("请输入要翻译的文本")
            return
        self.output_area.setPlainText("翻译中...")
        QApplication.processEvents()
        self.output_area.setPlainText(translate_text(text))

    def do_screenshot(self):
        self.hide()
        # 等待窗口隐藏动画完成
        QTimer.singleShot(800, self._do_screenshot)

    def _do_screenshot(self):
        # 用 macOS 原生 screencapture -i 做十字选区截图
        path = capture_interactive_region()
        self.show_window()
        if path:
            ocr_text = ocr_image(path)
            if ocr_text:
                self.input_area.setPlainText(ocr_text)
                self.do_translate()
            else:
                self.output_area.setPlainText("未识别到文字，请重试")
        else:
            pass  # 用户按取消，不提示

    def clear_all(self):
        self.input_area.clear()
        self.output_area.clear()

    def copy_result(self):
        text = self.output_area.toPlainText()
        if text:
            QApplication.clipboard().setText(text)

    def closeEvent(self, event):
        event.ignore()
        self.hide()


if __name__ == "__main__":
    app = QApplication(sys.argv)
    app.setQuitOnLastWindowClosed(False)
    w = TranslatorWindow()
    screen = QApplication.primaryScreen()
    if screen:
        r = screen.availableGeometry()
        w.move((r.width() - w.width()) // 2 + r.left(), (r.height() - w.height()) // 2 + r.top())
    w.show()
    sys.exit(app.exec())
