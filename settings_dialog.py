from PySide6.QtWidgets import (QDialog, QVBoxLayout, QHBoxLayout, QLabel, 
                                 QLineEdit, QPushButton, QCheckBox, QGroupBox,
                                 QRadioButton, QButtonGroup, QTextEdit,
                                 QScrollArea, QWidget, QApplication)
from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QFont
from config_manager import ConfigManager


class SettingsDialog(QDialog):
    settings_updated = Signal()

    def __init__(self, config_manager, parent=None):
        super().__init__(parent)
        self.config_manager = config_manager
        self.setWindowTitle("设置")
        self.setFixedSize(420, 600)
        self.setWindowFlags(Qt.Dialog | Qt.WindowCloseButtonHint)
        
        font = self.font()
        font.setFamily("Microsoft YaHei")
        self.setFont(font)
        
        self.center_window()
        self.init_ui()

    def center_window(self):
        if self.parent():
            parent_rect = self.parent().geometry()
            x = parent_rect.center().x() - self.width() // 2
            y = parent_rect.center().y() - self.height() // 2
            
            screen = self.parent().screen()
            if screen:
                screen_rect = screen.availableGeometry()
                x = max(screen_rect.left(), min(x, screen_rect.right() - self.width()))
                y = max(screen_rect.top(), min(y, screen_rect.bottom() - self.height()))
            
            self.move(x, y)

    def init_ui(self):
        layout = QVBoxLayout()
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(15)
        
        self.setStyleSheet("""
            QDialog {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                    stop:0 #f8fafc, stop:1 #e2e8f0);
            }
            QGroupBox {
                background-color: #ffffff;
                border: 2px solid #e2e8f0;
                border-radius: 10px;
                margin-top: 12px;
                padding: 16px;
                font-weight: bold;
                color: #1e293b;
                font-family: "Microsoft YaHei", "Segoe UI", Arial;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 12px;
                padding: 0 8px;
            }
            QLabel {
                color: #334155;
                font-family: "Microsoft YaHei", "Segoe UI", Arial;
                font-size: 14px;
            }
            QLineEdit {
                background-color: white;
                border: 2px solid #e2e8f0;
                border-radius: 8px;
                padding: 10px;
                font-family: "Microsoft YaHei", "Segoe UI", Arial;
                font-size: 14px;
                color: #334155;
            }
            QLineEdit:focus {
                border: 2px solid #3b82f6;
                background-color: #f8fafc;
            }
            QTextEdit {
                background-color: white;
                border: 2px solid #e2e8f0;
                border-radius: 8px;
                padding: 10px;
                font-family: "Microsoft YaHei", "Segoe UI", Arial;
                font-size: 13px;
                color: #334155;
            }
            QTextEdit:focus {
                border: 2px solid #3b82f6;
            }
            QPushButton {
                background-color: #ffffff;
                color: #3b82f6;
                border: 2px solid #e2e8f0;
                border-radius: 10px;
                padding: 10px 24px;
                font-family: "Microsoft YaHei", "Segoe UI", Arial;
                font-size: 14px;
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
            QRadioButton {
                color: #475569;
                font-family: "Microsoft YaHei", "Segoe UI", Arial;
                font-size: 14px;
                spacing: 10px;
            }
            QRadioButton::indicator {
                width: 20px;
                height: 20px;
                border-radius: 10px;
                border: 2px solid #cbd5e1;
                background-color: white;
            }
            QRadioButton::indicator:hover {
                border: 2px solid #3b82f6;
            }
            QRadioButton::indicator:checked {
                background-color: #3b82f6;
                border: 2px solid #2563eb;
            }
            QScrollArea {
                border: none;
                background: transparent;
            }
        """)

        main_layout = QVBoxLayout()
        main_layout.setContentsMargins(20, 20, 20, 20)
        main_layout.setSpacing(15)

        title_label = QLabel("⚙ 系统设置")
        title_label.setFont(QFont("Microsoft YaHei", 16, QFont.Bold))
        title_label.setStyleSheet("color: #1e293b; font-weight: bold;")
        main_layout.addWidget(title_label)

        scroll_area = QScrollArea()
        scroll_area.setWidgetResizable(True)
        scroll_area.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        scroll_area.setStyleSheet("""
            QScrollArea {
                border: none;
                background: transparent;
            }
            QScrollBar:vertical {
                border: none;
                background: #f1f5f9;
                width: 8px;
                margin: 0px;
                border-radius: 4px;
            }
            QScrollBar::handle:vertical {
                background: #cbd5e1;
                min-height: 30px;
                border-radius: 4px;
            }
            QScrollBar::handle:vertical:hover {
                background: #94a3b8;
            }
            QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {
                height: 0px;
            }
        """)

        scroll_content = QWidget()
        layout = QVBoxLayout(scroll_content)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(15)

        api_group = QGroupBox("🔑 API设置")
        api_layout = QVBoxLayout()
        api_layout.setSpacing(10)

        self.api_key_input = QLineEdit()
        self.api_key_input.setPlaceholderText("请输入豆包API Key")
        self.api_key_input.setText(self.config_manager.get("api_key", ""))
        self.api_key_input.setEchoMode(QLineEdit.Password)
        api_layout.addWidget(QLabel("API Key:"))
        api_layout.addWidget(self.api_key_input)

        self.base_url_input = QLineEdit()
        self.base_url_input.setPlaceholderText("请输入API Base URL")
        self.base_url_input.setText(self.config_manager.get("base_url", ""))
        api_layout.addWidget(QLabel("Base URL:"))
        api_layout.addWidget(self.base_url_input)

        self.model_input = QLineEdit()
        self.model_input.setPlaceholderText("请输入模型名称")
        self.model_input.setText(self.config_manager.get("model", ""))
        api_layout.addWidget(QLabel("模型:"))
        api_layout.addWidget(self.model_input)

        api_group.setLayout(api_layout)
        layout.addWidget(api_group)

        prompt_group = QGroupBox("📝 提示词设置")
        prompt_layout = QVBoxLayout()
        prompt_layout.setSpacing(10)

        default_prompt = """你是一个专业的客服助手，能够快速生成专业、礼貌、简洁的回复话术。
请根据用户的消息，生成5条不同的回复建议，每条回复都要：
1. 专业且礼貌
2. 简洁明了
3. 针对性强
4. 适合企业微信沟通场景

请以JSON格式返回，格式如下：
{
    "responses": [
        {"style": "正式", "content": "回复内容"},
        {"style": "亲切", "content": "回复内容"},
        {"style": "简洁", "content": "回复内容"}
    ]
}"""
        
        self.prompt_input = QTextEdit()
        self.prompt_input.setPlaceholderText("请输入AI生成回复的提示词...")
        self.prompt_input.setPlainText(self.config_manager.get("system_prompt", default_prompt))
        self.prompt_input.setMinimumHeight(150)
        prompt_layout.addWidget(QLabel("系统提示词:"))
        prompt_layout.addWidget(self.prompt_input)

        prompt_group.setLayout(prompt_layout)
        layout.addWidget(prompt_group)

        window_group = QGroupBox("🪟 窗口设置")
        window_layout = QVBoxLayout()
        window_layout.setSpacing(10)

        self.window_title_input = QLineEdit()
        self.window_title_input.setPlaceholderText("请输入企业微信窗口标题")
        self.window_title_input.setText(self.config_manager.get("window_title", "企业微信"))
        window_layout.addWidget(QLabel("窗口标题:"))
        window_layout.addWidget(self.window_title_input)

        dock_layout = QHBoxLayout()
        dock_layout.addWidget(QLabel("吸附位置:"))
        
        self.dock_left_radio = QRadioButton("左侧")
        self.dock_right_radio = QRadioButton("右侧")
        
        dock_position = self.config_manager.get("dock_position", "right")
        if dock_position == "left":
            self.dock_left_radio.setChecked(True)
        else:
            self.dock_right_radio.setChecked(True)
        
        dock_layout.addWidget(self.dock_left_radio)
        dock_layout.addWidget(self.dock_right_radio)
        dock_layout.addStretch()
        window_layout.addLayout(dock_layout)

        window_group.setLayout(window_layout)
        layout.addWidget(window_group)

        click_group = QGroupBox("🖱 点击回复动作")
        click_layout = QVBoxLayout()
        click_layout.setSpacing(10)
        
        self.click_action_group = QButtonGroup()
        
        self.copy_radio = QRadioButton("输入到输入框（需手动发送）")
        self.send_radio = QRadioButton("输入并发送（自动回车）")
        
        self.click_action_group.addButton(self.copy_radio, 0)
        self.click_action_group.addButton(self.send_radio, 1)
        
        click_action = self.config_manager.get("click_action", "copy")
        if click_action == "send":
            self.send_radio.setChecked(True)
        else:
            self.copy_radio.setChecked(True)
        
        click_layout.addWidget(self.copy_radio)
        click_layout.addWidget(self.send_radio)
        
        click_group.setLayout(click_layout)
        layout.addWidget(click_group)

        layout.addStretch()

        scroll_area.setWidget(scroll_content)
        main_layout.addWidget(scroll_area)

        button_layout = QHBoxLayout()
        button_layout.setSpacing(10)
        save_button = QPushButton("✓ 保存")
        save_button.setFixedHeight(44)
        save_button.clicked.connect(self.save_settings)
        cancel_button = QPushButton("✕ 取消")
        cancel_button.setFixedHeight(44)
        cancel_button.clicked.connect(self.close)
        button_layout.addWidget(save_button)
        button_layout.addWidget(cancel_button)
        main_layout.addLayout(button_layout)

        self.setLayout(main_layout)

    def save_settings(self):
        self.config_manager.set("api_key", self.api_key_input.text())
        self.config_manager.set("base_url", self.base_url_input.text())
        self.config_manager.set("model", self.model_input.text())
        self.config_manager.set("system_prompt", self.prompt_input.toPlainText())
        self.config_manager.set("window_title", self.window_title_input.text())
        
        if self.send_radio.isChecked():
            self.config_manager.set("click_action", "send")
        else:
            self.config_manager.set("click_action", "copy")
        
        if self.dock_left_radio.isChecked():
            self.config_manager.set("dock_position", "left")
        else:
            self.config_manager.set("dock_position", "right")
        
        self.settings_updated.emit()
        self.close()
