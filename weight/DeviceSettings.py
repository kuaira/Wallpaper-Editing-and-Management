#设备设置布局页面
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QGroupBox, QGridLayout,
    QHBoxLayout, QPushButton, QTextEdit, QFileDialog, QSizePolicy
)
from PySide6.QtCore import Qt

from adb import restart_secondary_screen, list_device_files


class DeviceSetting(QWidget):
    def __init__(self):
        super().__init__()
        self._init_ui()

    def _init_ui(self):
        """设备设置页面布局"""
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(15, 15, 15, 15)
        main_layout.setSpacing(25)

        # ================= 存储操作组 =================
        storage_group = QGroupBox("存储管理")
        storage_group.setStyleSheet(self._get_groupbox_style())
        storage_layout = QVBoxLayout(storage_group)

        storage_buttons = [
            ("刷新存储信息", None),
            ("重启副屏", None),
            ("升级ROM", None),
            ("保存设置", None)
        ]

        grid_layout = QGridLayout()
        for idx, (text, _) in enumerate(storage_buttons):
            btn = self._create_control_button(text)
            if text == "重启副屏":
                # ✅ 正确绑定到类内部方法
                btn.clicked.connect(self._handle_restart_secondary)
            row = idx // 2
            col = idx % 2
            grid_layout.addWidget(btn, row, col, 1, 1)

        storage_layout.addLayout(grid_layout)
        main_layout.addWidget(storage_group)

        # ================= 文件操作组 =================
        file_group = QGroupBox("文件管理")
        file_group.setStyleSheet(self._get_groupbox_style())
        file_layout = QVBoxLayout(file_group)

        file_buttons = [
            ("刷新", self._handle_refresh_files),
            ("上传", self._handle_upload_file),
            ("删除", None),
            ("播放选中", None),
            ("停止", None)
        ]

        # 使用水平布局容器（与图片展示一致）
        button_container = QWidget()
        h_layout = QHBoxLayout(button_container)
        h_layout.setContentsMargins(10, 10, 10, 10)
        h_layout.setSpacing(15)  # 按钮间距与图片一致

        h_layout.addStretch()

        for text, handler in file_buttons:
            btn = self._create_control_button(text)

            # 设置与存储管理完全相同的尺寸
            btn.setFixedSize(120, 36)  # 根据图片按钮比例设置

            # 应用存储管理按钮样式
            btn.setStyleSheet("""
                QPushButton {
                    font: bold 13px '微软雅黑';
                    color: white;
                    background-color: #3D8FD4;
                    border: 2px solid #2C6DA5;
                    border-radius: 6px;
                    padding: 8px 12px;
                }
                QPushButton:hover {
                    background-color: #2C6DA5;
                    border-color: #1E4A7E;
                }
                QPushButton:pressed {
                    background-color: #1E4A7E;
                }
                QPushButton:disabled {
                    background-color: #A0C4E4;
                    color: #E0E0E0;
                }
            """)

            if handler:
                btn.clicked.connect(handler)
            h_layout.addWidget(btn)

        h_layout.addStretch()

        file_layout.addWidget(button_container)
        main_layout.addWidget(file_group)
        # ================= 信息显示区域 =================
        self.info_text = QTextEdit()
        self.info_text.setPlaceholderText("操作信息显示区域...")
        self.info_text.setStyleSheet("""
            QTextEdit {
                border: 2px solid #3498DB;
                border-radius: 8px;
                padding: 12px;
                font-size: 14px;
                min-height: 150px;
                background: #F9F9F9;
            }
        """)
        self.info_text.setReadOnly(True)  # 禁止编辑
        main_layout.addWidget(self.info_text)

    def _handle_upload_file(self):
        """处理文件上传操作"""
        # 弹出文件选择对话框
        file_dialog = QFileDialog(self)
        file_dialog.setWindowTitle("选择要上传的文件")
        file_dialog.setFileMode(QFileDialog.ExistingFile)

        if file_dialog.exec():
            selected_files = file_dialog.selectedFiles()
            if selected_files:
                local_path = selected_files[0]
                self._upload_file_to_device(local_path)
    def _get_groupbox_style(self):
        """分组框统一样式"""
        return """
            QGroupBox {
                font: bold 14px '微软雅黑';
                color: #2C3E50;
                border: 2px solid #3498DB;
                border-radius: 8px;
                margin-top: 10px;
                margin-bottom: 10px;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 10px;
                padding: 0 3px;
            }
        """

    def _create_control_button(self, text):
        """创建统一风格按钮"""
        btn = QPushButton(text)
        btn.setFixedSize(150, 45)
        btn.setStyleSheet("""
            QPushButton {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                    stop:0 #5DADE2, stop:1 #3498DB);
                color: white;
                border: 2px solid #2C3E50;
                border-radius: 6px;
                font-size: 14px;
                padding: 8px;
            }
            QPushButton:hover {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                    stop:0 #3498DB, stop:1 #2980B9);
            }
            QPushButton:pressed {
                background: #1B4F72;
            }
        """)
        return btn


    def _handle_restart_secondary(self):
        self.info_text.clear()  # 清空旧内容
        restart_secondary_screen(self.info_text.append)  # 执行操作

    def _handle_refresh_files(self):
        """处理文件刷新操作"""
        self.info_text.clear()
        device_path = "/root/"  # 设备存储路径（根据实际情况修改）

        # 执行ADB命令获取文件列表
        def list_files_callback(result):
            if isinstance(result, list):
                self.file_list_widget.addItems(result)  # 竖排添加列表项
                self.info_text.append(f"找到 {len(result)} 个文件")
            else:
                self.info_text.append(str(result))  # 显示错误信息

        list_device_files(device_path, list_files_callback)