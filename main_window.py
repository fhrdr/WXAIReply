from PySide6.QtWidgets import (QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, 
                                 QLabel, QLineEdit, QPushButton, QCheckBox, 
                                 QTextEdit, QFrame, QMessageBox, QToolTip, QApplication, QScrollArea)
from PySide6.QtCore import Qt, QTimer, QThread, Signal, QSize
from PySide6.QtGui import QFont, QPainter, QBrush, QColor, QPen
import pyperclip
import win32con
import win32gui
import win32ui
import ctypes
import keyboard
import time
from PIL import Image
import io
import base64
from config_manager import ConfigManager
from doubao_api import DoubaoAPI
from settings_dialog import SettingsDialog


class ResponseCard(QFrame):
    clicked = Signal(str)

    def __init__(self, style_text, content, parent=None):
        super().__init__(parent)
        self.content = content
        self.style_text = style_text
        self.init_ui()

    def init_ui(self):
        self.setStyleSheet("""
            QFrame {
                background-color: white;
                border: 1px solid #e2e8f0;
                border-radius: 8px;
            }
            QFrame:hover {
                background-color: #eff6ff;
                border: 1px solid #bfdbfe;
            }
        """)
        self.setCursor(Qt.PointingHandCursor)
        
        layout = QVBoxLayout(self)
        layout.setContentsMargins(10, 6, 10, 10)
        layout.setSpacing(4)
        
        style_label = QLabel(f"【{self.style_text}】")
        style_label.setStyleSheet("""
            QLabel {
                color: #3b82f6;
                font-weight: bold;
                font-size: 11px;
                background-color: transparent;
                border: none;
            }
        """)
        layout.addWidget(style_label)
        
        content_label = QLabel(self.content)
        content_label.setWordWrap(True)
        content_label.setStyleSheet("""
            QLabel {
                color: #334155;
                font-size: 12px;
                background-color: transparent;
                border: none;
            }
        """)
        layout.addWidget(content_label)

    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            self.clicked.emit(self.content)
        super().mousePressEvent(event)


class GenerateResponseThread(QThread):
    finished = Signal(dict)
    error = Signal(str)

    def __init__(self, api, message, context=None):
        super().__init__()
        self.api = api
        self.message = message
        self.context = context

    def run(self):
        try:
            result = self.api.generate_response(self.message, self.context)
            self.finished.emit(result)
        except Exception as e:
            self.error.emit(str(e))


class DetectMessageThread(QThread):
    finished = Signal(dict)
    error = Signal(str)

    def __init__(self, api, wechat_hwnd=None):
        super().__init__()
        self.api = api
        self.wechat_hwnd = wechat_hwnd

    def run(self):
        try:
            window_title = None
            if not self.wechat_hwnd:
                def callback(hwnd, result):
                    if win32gui.IsWindowVisible(hwnd):
                        title = win32gui.GetWindowText(hwnd)
                        class_name = win32gui.GetClassName(hwnd)
                        if "企业微信" in title or "WeWork" in class_name or "企业微信" in class_name:
                            result.append(hwnd)
                    return True
                
                windows = []
                win32gui.EnumWindows(callback, windows)
                if windows:
                    self.wechat_hwnd = windows[0]
            
            if not self.wechat_hwnd:
                self.error.emit("未找到企业微信窗口")
                return
            
            win32gui.ShowWindow(self.wechat_hwnd, win32con.SW_RESTORE)
            time.sleep(0.2)
            
            rect = win32gui.GetWindowRect(self.wechat_hwnd)
            left, top, right, bottom = rect
            width = right - left
            height = bottom - top
            
            hwndDC = win32gui.GetWindowDC(self.wechat_hwnd)
            mfcDC = win32ui.CreateDCFromHandle(hwndDC)
            saveDC = mfcDC.CreateCompatibleDC()
            
            saveBitMap = win32ui.CreateBitmap()
            saveBitMap.CreateCompatibleBitmap(mfcDC, width, height)
            saveDC.SelectObject(saveBitMap)
            
            ctypes.windll.user32.PrintWindow(self.wechat_hwnd, saveDC.GetSafeHdc(), 2)
            
            bmpinfo = saveBitMap.GetInfo()
            bmpstr = saveBitMap.GetBitmapBits(True)
            
            img = Image.frombuffer(
                'RGB',
                (bmpinfo['bmWidth'], bmpinfo['bmHeight']),
                bmpstr, 'raw', 'BGRX', 0, 1
            )
            
            win32gui.DeleteObject(saveBitMap.GetHandle())
            saveDC.DeleteDC()
            mfcDC.DeleteDC()
            win32gui.ReleaseDC(self.wechat_hwnd, hwndDC)
            
            buffer = io.BytesIO()
            img.save(buffer, format='PNG')
            img_base64 = base64.b64encode(buffer.getvalue()).decode('utf-8')
            
            result = self.api.analyze_image(img_base64)
            
            if "error" in result:
                self.error.emit(result["error"])
            else:
                self.finished.emit(result)
                
        except Exception as e:
            self.error.emit(str(e))


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.config_manager = ConfigManager()
        self.api = None
        self.wechat_hwnd = None
        self.detect_thread = None
        self.init_api()
        self.init_ui()
        self.setup_docking()

        self.drag_position = None
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setWindowRounding(16)

    def setWindowRounding(self, radius):
        pass

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        painter.setBrush(QBrush(QColor(248, 250, 252)))
        painter.setPen(QPen(QColor(226, 232, 240), 2))
        painter.drawRoundedRect(self.rect(), 16, 16)

    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            self.drag_position = event.globalPosition().toPoint() - self.frameGeometry().topLeft()
            event.accept()

    def mouseMoveEvent(self, event):
        if event.buttons() == Qt.LeftButton and self.drag_position:
            self.move(event.globalPosition().toPoint() - self.drag_position)
            event.accept()

    def mouseReleaseEvent(self, event):
        self.drag_position = None

    def closeEvent(self, event):
        if self.detect_thread and self.detect_thread.isRunning():
            self.detect_thread.quit()
            self.detect_thread.wait()
        QApplication.quit()
        event.accept()

    def init_api(self):
        config = self.config_manager.get_all()
        self.api = DoubaoAPI(
            api_key=config.get("api_key", ""),
            base_url=config.get("base_url", ""),
            model=config.get("model", ""),
            system_prompt=config.get("system_prompt", None)
        )

    def init_ui(self):
        self.setWindowTitle("企业微信智能助手")
        self.setWindowFlags(Qt.WindowStaysOnTopHint | Qt.FramelessWindowHint)
        self.setMinimumSize(400, 720)
        
        self.setStyleSheet("""
            QMainWindow {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                    stop:0 #f8fafc, stop:1 #e2e8f0);
            }
            QLabel {
                color: #334155;
                font-family: "Microsoft YaHei", "Segoe UI", Arial;
            }
            QPushButton {
                background-color: #ffffff;
                color: #3b82f6;
                border: 2px solid #e2e8f0;
                border-radius: 10px;
                padding: 6px 12px;
                font-family: "Microsoft YaHei", "Segoe UI", Arial;
                font-size: 13px;
                font-weight: 500;
            }
            QPushButton:hover {
                background-color: #eff6ff;
                border: 2px solid #bfdbfe;
                color: #2563eb;
            }
            QPushButton:pressed {
                background-color: #dbeafe;
                border: 2px solid #93c5fd;
                color: #1d4ed8;
            }
            QPushButton:disabled {
                background-color: #f1f5f9;
                color: #cbd5e1;
                border: 2px solid #e2e8f0;
            }
            QTextEdit {
                background-color: white;
                border: 2px solid #e2e8f0;
                border-radius: 10px;
                padding: 12px;
                font-family: "Microsoft YaHei", "Segoe UI", Arial;
                font-size: 14px;
                color: #334155;
            }
            QTextEdit:focus {
                border: 2px solid #3b82f6;
                background-color: #f8fafc;
            }
            QCheckBox {
                color: #475569;
                font-family: "Microsoft YaHei", "Segoe UI", Arial;
                font-size: 14px;
                spacing: 10px;
            }
            QCheckBox::indicator {
                width: 20px;
                height: 20px;
                border-radius: 5px;
                border: 2px solid #cbd5e1;
                background-color: white;
            }
            QCheckBox::indicator:hover {
                border: 2px solid #3b82f6;
            }
            QCheckBox::indicator:checked {
                background-color: #3b82f6;
                border: 2px solid #2563eb;
            }
        """)

        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        layout = QVBoxLayout(central_widget)
        layout.setContentsMargins(12, 12, 12, 12)
        layout.setSpacing(8)

        header_layout = QHBoxLayout()
        header_layout.setSpacing(8)
        
        title_label = QLabel("💬 微信智能助手")
        title_label.setFont(QFont("Microsoft YaHei", 13, QFont.Bold))
        title_label.setStyleSheet("color: #1e293b; font-weight: bold;")
        header_layout.addWidget(title_label)

        header_layout.addStretch()

        settings_button = QPushButton("⚙")
        settings_button.setFixedSize(40, 40)
        settings_button.setToolTip("打开设置")
        settings_button.setStyleSheet("""
            QPushButton {
                background-color: #ffffff;
                color: #3b82f6;
                border: 2px solid #e2e8f0;
                border-radius: 8px;
                font-size: 20px;
                font-weight: 500;
                padding: 0px;
                text-align: center;
            }
            QPushButton:hover {
                background-color: #eff6ff;
                border: 2px solid #bfdbfe;
                color: #2563eb;
            }
        """)
        settings_button.clicked.connect(self.open_settings)
        header_layout.addWidget(settings_button)

        close_button = QPushButton("✕")
        close_button.setFixedSize(40, 40)
        close_button.setToolTip("关闭程序")
        close_button.setStyleSheet("""
            QPushButton {
                background-color: #ffffff;
                color: #94a3b8;
                border: 2px solid #e2e8f0;
                border-radius: 8px;
                font-size: 20px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #fee2e2;
                border: 2px solid #fecaca;
                color: #dc2626;
            }
        """)
        close_button.clicked.connect(self.close)
        header_layout.addWidget(close_button)
        layout.addLayout(header_layout)

        separator = QFrame()
        separator.setFrameShape(QFrame.HLine)
        separator.setFixedHeight(1)
        separator.setStyleSheet("background-color: #e2e8f0;")
        layout.addWidget(separator)

        input_label = QLabel("📝 输入消息")
        input_label.setStyleSheet("color: #1e293b; font-weight: bold; font-size: 12px;")
        layout.addWidget(input_label)

        self.message_input = QTextEdit()
        self.message_input.setPlaceholderText("手动输入或点击识别按钮获取消息...")
        self.message_input.setFixedHeight(32)
        self.message_input.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.message_input.setStyleSheet("""
            QTextEdit {
                background-color: transparent;
                border: none;
                font-size: 12px;
                padding: 6px;
            }
        """)
        layout.addWidget(self.message_input)

        button_layout = QHBoxLayout()
        button_layout.setSpacing(8)

        self.detect_button = QPushButton("🔍 识别")
        self.detect_button.setFixedHeight(36)
        self.detect_button.setToolTip("识别微信聊天消息")
        self.detect_button.clicked.connect(self.detect_message)
        button_layout.addWidget(self.detect_button)

        self.paste_button = QPushButton("📄 粘贴")
        self.paste_button.setFixedHeight(36)
        self.paste_button.setToolTip("粘贴剪贴板内容")
        self.paste_button.clicked.connect(self.paste_message)
        button_layout.addWidget(self.paste_button)

        self.clear_button = QPushButton("🗑 清空")
        self.clear_button.setFixedHeight(36)
        self.clear_button.setToolTip("清空所有内容")
        self.clear_button.clicked.connect(self.clear_input)
        button_layout.addWidget(self.clear_button)

        layout.addLayout(button_layout)

        generate_button = QPushButton("✨ AI生成回复话术")
        generate_button.setFixedHeight(40)
        generate_button.clicked.connect(self.generate_response)
        layout.addWidget(generate_button)

        response_label = QLabel("💡 回复话术")
        response_label.setStyleSheet("color: #1e293b; font-weight: bold; font-size: 12px;")
        layout.addWidget(response_label)

        self.response_scroll = QScrollArea()
        self.response_scroll.setWidgetResizable(True)
        self.response_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.response_scroll.setStyleSheet("""
            QScrollArea {
                background-color: transparent;
                border: none;
            }
            QScrollBar:vertical {
                border: none;
                background: transparent;
                width: 6px;
                margin: 0px;
            }
            QScrollBar::handle:vertical {
                background: #cbd5e1;
                min-height: 30px;
                border-radius: 3px;
            }
            QScrollBar::handle:vertical:hover {
                background: #94a3b8;
            }
            QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {
                height: 0px;
            }
        """)
        
        self.response_container = QWidget()
        self.response_layout = QVBoxLayout(self.response_container)
        self.response_layout.setContentsMargins(4, 4, 4, 4)
        self.response_layout.setSpacing(10)
        self.response_layout.addStretch()
        
        self.response_scroll.setWidget(self.response_container)
        layout.addWidget(self.response_scroll, 1)

        self.status_label = QLabel("✓ 就绪")
        self.status_label.setStyleSheet("""
            QLabel {
                color: #64748b;
                font-size: 12px;
                padding: 8px 12px;
                background-color: #f1f5f9;
                border-radius: 8px;
                border: 1px solid #e2e8f0;
            }
        """)
        layout.addWidget(self.status_label)

        self.resize_handle = QPushButton(self)
        self.resize_handle.setFixedSize(24, 24)
        self.resize_handle.move(self.width() - 24, self.height() - 24)
        self.resize_handle.setStyleSheet("""
            QPushButton {
                background-color: transparent;
                border: none;
                border-radius: 12px;
            }
            QPushButton:hover {
                background-color: rgba(59, 130, 246, 0.2);
            }
        """)
        self.resize_handle.setCursor(Qt.SizeFDiagCursor)
        self.resize_handle.mousePressEvent = self.resize_handle_press
        self.resize_handle.mouseMoveEvent = self.resize_handle_move
        self.resize_handle.mouseReleaseEvent = self.resize_handle_release

    def resize_handle_press(self, event):
        self.resizing = True
        self.resize_start_pos = event.globalPosition().toPoint()
        self.resize_start_size = self.size()
        event.accept()

    def resize_handle_move(self, event):
        if hasattr(self, 'resizing') and self.resizing:
            delta = event.globalPosition().toPoint() - self.resize_start_pos
            new_width = max(350, self.resize_start_size.width() + delta.x())
            new_height = max(500, self.resize_start_size.height() + delta.y())
            self.resize(new_width, new_height)
        event.accept()

    def resize_handle_release(self, event):
        self.resizing = False
        event.accept()

    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            child = self.childAt(event.pos())
            if child is None or child == self or isinstance(child, QFrame) or isinstance(child, QLabel):
                self.drag_position = event.globalPosition().toPoint() - self.frameGeometry().topLeft()
                self.is_dragging = True
                event.accept()
            else:
                event.ignore()

    def mouseMoveEvent(self, event):
        if event.buttons() == Qt.LeftButton and hasattr(self, 'is_dragging') and self.is_dragging:
            self.move(event.globalPosition().toPoint() - self.drag_position)
            event.accept()
        else:
            event.ignore()

    def mouseReleaseEvent(self, event):
        if event.button() == Qt.LeftButton and hasattr(self, 'is_dragging'):
            self.is_dragging = False
            event.accept()
        else:
            event.ignore()

    def resizeEvent(self, event):
        super().resizeEvent(event)
        if hasattr(self, 'resize_handle'):
            self.resize_handle.move(self.width() - 24, self.height() - 24)

    def setup_docking(self):
        self.last_wechat_rect = None
        self.timer = QTimer()
        self.timer.timeout.connect(self.dock_to_wechat)
        self.timer.start(100)

    def is_window_hidden(self, hwnd):
        """检查窗口是否隐藏"""
        try:
            if not win32gui.IsWindowVisible(hwnd):
                return True
            
            if win32gui.IsIconic(hwnd):
                return True
            
            style = win32gui.GetWindowLong(hwnd, win32con.GWL_STYLE)
            if style & win32con.WS_VISIBLE == 0:
                return True
            
            rect = win32gui.GetWindowRect(hwnd)
            left, top, right, bottom = rect
            width = right - left
            height = bottom - top
            
            if width <= 0 or height <= 0:
                return True
            
            return False
        except Exception:
            return True

    def dock_to_wechat(self):
        try:
            if hasattr(self, 'is_dragging') and self.is_dragging:
                return
            
            if hasattr(self, 'resizing') and self.resizing:
                return
            
            window_title = self.config_manager.get("window_title", "企业微信")
            dock_position = self.config_manager.get("dock_position", "right")

            def callback(hwnd, result):
                if win32gui.IsWindowVisible(hwnd):
                    title = win32gui.GetWindowText(hwnd)
                    class_name = win32gui.GetClassName(hwnd)
                    
                    if window_title in title or "WeWork" in class_name or "企业微信" in class_name:
                        rect = win32gui.GetWindowRect(hwnd)
                        result.append({
                            'hwnd': hwnd,
                            'title': title,
                            'class_name': class_name,
                            'rect': rect
                        })
                return True

            windows = []
            win32gui.EnumWindows(callback, windows)

            if not windows:
                self.set_status("未找到企业微信窗口")
                self.resize(0, 0)
                return

            best_window = None
            best_score = 0
            
            for window_info in windows:
                rect = window_info['rect']
                if not rect or len(rect) != 4:
                    continue
                
                left, top, right, bottom = rect
                width = right - left
                height = bottom - top
                
                if width < 300 or height < 400:
                    continue
                
                score = width * height
                
                if window_info['class_name'] == 'WeWorkWindow':
                    score *= 3
                elif 'WeWork' in window_info['class_name']:
                    score *= 2
                
                if window_title == window_info['title']:
                    score *= 1.5
                
                if score > best_score:
                    best_score = score
                    best_window = window_info

            if not best_window:
                self.set_status("未找到有效的企业微信窗口")
                self.resize(0, 0)
                return

            wechat_hwnd = best_window['hwnd']
            wechat_rect = best_window['rect']
            
            if not wechat_rect or len(wechat_rect) != 4:
                self.set_status("企业微信窗口位置无效")
                self.resize(0, 0)
                return

            if self.is_window_hidden(wechat_hwnd):
                self.set_status("企业微信窗口已隐藏")
                self.resize(0, 0)
                return

            self.wechat_hwnd = wechat_hwnd

            wechat_left, wechat_top, wechat_right, wechat_bottom = wechat_rect
            wechat_width = wechat_right - wechat_left
            wechat_height = wechat_bottom - wechat_top

            dpi_scale = self.devicePixelRatio()
            
            wechat_left = int(wechat_left / dpi_scale)
            wechat_top = int(wechat_top / dpi_scale)
            wechat_right = int(wechat_right / dpi_scale)
            wechat_bottom = int(wechat_bottom / dpi_scale)
            wechat_width = int(wechat_width / dpi_scale)
            wechat_height = int(wechat_height / dpi_scale)

            target_width = 430
            target_height = wechat_height

            if dock_position == "right":
                target_x = wechat_right
                target_y = wechat_top
            else:
                target_x = wechat_left - target_width
                target_y = wechat_top

            current_pos = self.pos()
            current_x = current_pos.x()
            current_y = current_pos.y()

            if (self.last_wechat_rect != wechat_rect or
                abs(current_x - target_x) > 5 or 
                abs(current_y - target_y) > 5 or
                self.width() != target_width or
                self.height() != target_height):
                
                self.resize(target_width, target_height)
                self.move(target_x, target_y)
                self.last_wechat_rect = wechat_rect
                pos_text = "右侧" if dock_position == "right" else "左侧"
                self.set_status(f"已吸附{pos_text}: {best_window['title'][:15]}...")
                self.show()

        except Exception as e:
            self.set_status(f"吸附失败: {str(e)}")
            self.resize(0, 0)

    def detect_message(self):
        if self.detect_thread and self.detect_thread.isRunning():
            self.detect_thread.quit()
            self.detect_thread.wait()
            self.detect_thread.deleteLater()
        
        self.set_status("正在截图识别并生成回复...", True)
        self.detect_thread = DetectMessageThread(self.api, self.wechat_hwnd)
        self.detect_thread.finished.connect(self.on_detect_finished)
        self.detect_thread.error.connect(self.on_detect_error)
        self.detect_thread.start()

    def on_detect_finished(self, result):
        if "error" in result:
            self.set_status(f"识别失败: {result['error']}")
        else:
            message = result.get("message", "")
            responses = result.get("responses", [])
            
            if message:
                self.message_input.setPlainText(message)
            
            while self.response_layout.count() > 1:
                item = self.response_layout.takeAt(0)
                if item.widget():
                    item.widget().deleteLater()
            
            for i, response in enumerate(responses, 1):
                style = response.get("style", "默认")
                content = response.get("content", "")
                
                card = ResponseCard(style, content)
                card.clicked.connect(self.send_response)
                self.response_layout.insertWidget(i - 1, card)
            
            if responses:
                self.set_status(f"识别成功: {len(responses)} 条回复")
            else:
                self.set_status("识别成功，但未生成回复")
        
        self.detect_button.setEnabled(True)

    def on_detect_error(self, error):
        self.set_status(f"识别失败: {error}")
        self.detect_button.setEnabled(True)

    def paste_message(self):
        try:
            clipboard_text = pyperclip.paste()
            if clipboard_text:
                self.message_input.setPlainText(clipboard_text)
                self.set_status("已粘贴剪贴板内容")
            else:
                self.set_status("剪贴板为空")
        except Exception as e:
            self.set_status(f"粘贴失败: {str(e)}")

    def clear_input(self):
        self.message_input.clear()
        while self.response_layout.count() > 1:
            item = self.response_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
        self.set_status("已清空")

    def generate_response(self):
        message = self.message_input.toPlainText().strip()
        if not message:
            QMessageBox.warning(self, "提示", "请先输入或识别消息")
            return

        self.set_status("正在生成回复...", True)
        while self.response_layout.count() > 1:
            item = self.response_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

        self.generate_thread = GenerateResponseThread(self.api, message)
        self.generate_thread.finished.connect(self.on_generate_finished)
        self.generate_thread.error.connect(self.on_generate_error)
        self.generate_thread.start()

    def on_generate_finished(self, result):
        if "error" in result:
            self.set_status(f"生成失败: {result['error']}")
            QMessageBox.warning(self, "错误", result["error"])
        else:
            while self.response_layout.count() > 1:
                item = self.response_layout.takeAt(0)
                if item.widget():
                    item.widget().deleteLater()
            
            responses = result.get("responses", [])
            for i, response in enumerate(responses, 1):
                style = response.get("style", "默认")
                content = response.get("content", "")
                
                card = ResponseCard(style, content)
                card.clicked.connect(self.send_response)
                self.response_layout.insertWidget(i - 1, card)
            
            self.set_status(f"生成成功: {len(responses)} 条回复")
        self.detect_button.setEnabled(True)

    def on_generate_error(self, error):
        self.set_status(f"生成失败: {error}")
        QMessageBox.critical(self, "错误", error)
        self.detect_button.setEnabled(True)

    def send_response(self, content):
        if not content:
            return
        
        self.find_wechat_window()
        
        if not self.wechat_hwnd:
            self.set_status("未找到企业微信窗口")
            QMessageBox.warning(self, "提示", "未找到企业微信窗口，请确保企业微信正在运行")
            return
            
        try:
            click_action = self.config_manager.get("click_action", "send")
            
            if click_action == "send":
                self.send_to_wechat(content)
            else:
                self.input_to_wechat(content)
        except Exception as e:
            self.set_status(f"操作失败: {str(e)}")

    def find_wechat_window(self):
        try:
            window_title = self.config_manager.get("window_title", "企业微信")
            
            windows = []
            
            def callback(hwnd, result):
                if win32gui.IsWindowVisible(hwnd):
                    title = win32gui.GetWindowText(hwnd)
                    class_name = win32gui.GetClassName(hwnd)
                    
                    if window_title in title or "WeWork" in class_name or "企业微信" in class_name:
                        rect = win32gui.GetWindowRect(hwnd)
                        result.append({
                            'hwnd': hwnd,
                            'title': title,
                            'class_name': class_name,
                            'rect': rect
                        })
                return True
            
            win32gui.EnumWindows(callback, windows)
            
            if not windows:
                self.wechat_hwnd = None
                return False
            
            best_window = None
            best_score = 0
            
            for window_info in windows:
                rect = window_info['rect']
                if not rect or len(rect) != 4:
                    continue
                
                left, top, right, bottom = rect
                width = right - left
                height = bottom - top
                
                if width < 300 or height < 400:
                    continue
                
                score = width * height
                
                if window_info['class_name'] == 'WeWorkWindow':
                    score *= 3
                elif 'WeWork' in window_info['class_name']:
                    score *= 2
                
                if window_title == window_info['title']:
                    score *= 1.5
                
                if score > best_score:
                    best_score = score
                    best_window = window_info
            
            if best_window:
                self.wechat_hwnd = best_window['hwnd']
                self.wechat_rect = best_window['rect']
                return True
            
            self.wechat_hwnd = None
            return False
        except Exception as e:
            self.wechat_hwnd = None
            return False

    def input_to_wechat(self, message):
        try:
            if self.wechat_hwnd:
                user32 = ctypes.windll.user32
                
                win32gui.ShowWindow(self.wechat_hwnd, win32con.SW_RESTORE)
                time.sleep(0.1)
                
                thread_id = ctypes.windll.user32.GetWindowThreadProcessId(self.wechat_hwnd, None)
                current_thread_id = ctypes.windll.kernel32.GetCurrentThreadId()
                user32.AttachThreadInput(current_thread_id, thread_id, True)
                user32.SetForegroundWindow(self.wechat_hwnd)
                user32.AttachThreadInput(current_thread_id, thread_id, False)
                time.sleep(0.3)
                
                pyperclip.copy(message)
                time.sleep(0.1)
                
                keyboard.press_and_release('ctrl+v')
                
                self.set_status("已输入到微信输入框")
            else:
                self.set_status("未找到微信窗口")
        except Exception as e:
            self.set_status(f"输入失败: {str(e)}")

    def send_to_wechat(self, message):
        try:
            if self.wechat_hwnd:
                user32 = ctypes.windll.user32
                
                win32gui.ShowWindow(self.wechat_hwnd, win32con.SW_RESTORE)
                time.sleep(0.1)
                
                thread_id = ctypes.windll.user32.GetWindowThreadProcessId(self.wechat_hwnd, None)
                current_thread_id = ctypes.windll.kernel32.GetCurrentThreadId()
                user32.AttachThreadInput(current_thread_id, thread_id, True)
                user32.SetForegroundWindow(self.wechat_hwnd)
                user32.AttachThreadInput(current_thread_id, thread_id, False)
                time.sleep(0.3)
                
                pyperclip.copy(message)
                time.sleep(0.1)
                
                keyboard.press_and_release('ctrl+v')
                time.sleep(0.2)
                keyboard.press_and_release('enter')
                
                self.set_status("已发送到微信")
            else:
                self.set_status("未找到微信窗口")
        except Exception as e:
            self.set_status(f"发送失败: {str(e)}")

    def open_settings(self):
        dialog = SettingsDialog(self.config_manager, self)
        dialog.settings_updated.connect(self.on_settings_updated)
        dialog.setWindowModality(Qt.WindowModal)
        dialog.show()

    def on_settings_updated(self):
        self.init_api()
        self.set_status("设置已更新")

    def set_status(self, message, loading=False):
        icon = "⏳" if loading else "✓"
        if "失败" in message or "错误" in message:
            icon = "✗"
        elif "成功" in message:
            icon = "✓"
        elif "识别" in message and not loading:
            icon = "🔍"
        elif "生成" in message and not loading:
            icon = "✨"
        
        self.status_label.setText(f"{icon} {message}")
        if loading:
            self.status_label.setStyleSheet("""
                QLabel {
                    color: #3b82f6;
                    font-size: 12px;
                    padding: 8px 12px;
                    background-color: #dbeafe;
                    border-radius: 8px;
                    border: 1px solid #93c5fd;
                }
            """)
        elif "失败" in message or "错误" in message:
            self.status_label.setStyleSheet("""
                QLabel {
                    color: #dc2626;
                    font-size: 12px;
                    padding: 8px 12px;
                    background-color: #fee2e2;
                    border-radius: 8px;
                    border: 1px solid #fca5a5;
                }
            """)
        elif "成功" in message:
            self.status_label.setStyleSheet("""
                QLabel {
                    color: #059669;
                    font-size: 12px;
                    padding: 8px 12px;
                    background-color: #d1fae5;
                    border-radius: 8px;
                    border: 1px solid #6ee7b7;
                }
            """)
        else:
            self.status_label.setStyleSheet("""
                QLabel {
                    color: #64748b;
                    font-size: 12px;
                    padding: 8px 12px;
                    background-color: #f1f5f9;
                    border-radius: 8px;
                    border: 1px solid #e2e8f0;
                }
            """)
        if loading:
            self.detect_button.setEnabled(False)
        else:
            self.detect_button.setEnabled(True)
