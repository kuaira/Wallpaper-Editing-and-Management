import datetime
import re

from PySide6.QtGui import QColor
from PySide6.QtCore import Qt, QTimer
from PySide6.QtWidgets import (QWidget, QVBoxLayout, QPushButton, QLabel,
                               QMessageBox, QProgressBar, QGridLayout, QHBoxLayout,
                               QGraphicsDropShadowEffect)

from gcc import format_data


class DeviceInfoPage(QWidget):
    def __init__(self):
        super().__init__()
        self._init_ui()
        self._init_data()
        self._data_pattern = re.compile(r"CPU:\((.*?)\);GPU:\((.*?)\);DATA:.*?;")

        self.timer = QTimer(self)
        self.timer.setInterval(2000)
        self.timer.timeout.connect(self._refresh_info)

    def showEvent(self, event):
        """当页面显示时启动定时器并立即刷新"""
        self.timer.start()
        self._refresh_info()  # 立即执行第一次刷新
        super().showEvent(event)

    def hideEvent(self, event):
        """当页面隐藏时停止定时器"""
        self.timer.stop()
        super().hideEvent(event)

    def _parse_hardware_data(self, data):
        """解析硬件数据（强化数据清洗）"""
        try:
            match = self._data_pattern.search(data)
            if not match:
                return {}, {}

            cpu_section = match.group(1)
            gpu_section = match.group(2)

            # 获取数据并统一转为小写键
            cpu_data = {k.lower(): v for k, v in re.findall(r'(\w+):"([^"]*)"', cpu_section)}
            gpu_data = {k.lower(): v for k, v in re.findall(r'(\w+):"([^"]*)"', gpu_section)}

            # 关键字段映射
            cpu_data['model'] = cpu_data.get('type', 'Unknown CPU')
            gpu_data['model'] = gpu_data.get('type', 'Unknown GPU')

            # 数据清洗：确保usage是有效数值
            def validate_usage(d):
                usage = d.get('usage', '0').strip()
                if not usage.replace('.', '', 1).isdigit():  # 允许小数
                    d['usage'] = '0'
                return d

            return validate_usage(cpu_data), validate_usage(gpu_data)
        except Exception as e:
            print(f"解析异常: {e}")
            return {}, {}

    def _init_ui(self):
        # 主布局
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(20, 20, 20, 20)
        main_layout.setSpacing(15)

        # 创建合并后的硬件信息卡片
        self.device_card = self._create_combined_card()
        main_layout.addWidget(self.device_card)

        # 状态栏
        status_bar = QHBoxLayout()
        self.status_label = QLabel("最后更新: --")
        self.status_label.setStyleSheet("color: #7f8c8d; font: 12px 'Segoe UI';")
        status_bar.addWidget(self.status_label)

        # 刷新按钮
        self.refresh_btn = QPushButton("⟳ 实时刷新")
        self.refresh_btn.setStyleSheet(self._refresh_button_style())
        self.refresh_btn.setCursor(Qt.PointingHandCursor)
        self.refresh_btn.clicked.connect(self._refresh_info)
        status_bar.addWidget(self.refresh_btn)

        main_layout.addLayout(status_bar)

        # 定时刷新
        self.timer = QTimer()
        self.timer.timeout.connect(self._refresh_info)
        self.timer.start(2000)

    def _create_combined_card(self):
        """创建合并后的硬件信息卡片"""
        card = QWidget()
        shadow = QGraphicsDropShadowEffect()
        shadow.setBlurRadius(20)
        shadow.setColor(QColor(0, 0, 0, 60))
        shadow.setOffset(5, 5)
        card.setGraphicsEffect(shadow)

        card.setStyleSheet("""
            background: qlineargradient(x1:0, y1:0, x1:1, y1:1,
                stop:0 #3498DB15, stop:1 #3498DB08);
            border-radius: 16px;
            padding: 20px;
        """)

        layout = QVBoxLayout(card)
        layout.setContentsMargins(15, 15, 15, 15)


        # 信息表格布局
        grid = QGridLayout()
        grid.setVerticalSpacing(15)
        grid.setHorizontalSpacing(30)

        # CPU信息行
        self._add_combined_row(grid, 0, "CPU 型号:", "cpu_model")
        self._add_combined_row(grid, 1, "CPU 温度:", "cpu_temp", "°C")
        self._add_combined_row(grid, 2, "CPU 频率:", "cpu_freq", "MHz")
        self._add_combined_progress(grid, 3, "CPU 使用率:", "cpu_usage")

        # GPU信息行
        self._add_combined_row(grid, 4, "GPU 型号:", "gpu_model")
        self._add_combined_row(grid, 5, "GPU 温度:", "gpu_temp", "°C")
        self._add_combined_row(grid, 6, "GPU 频率:", "gpu_freq", "MHz")
        self._add_combined_progress(grid, 7, "GPU 使用率:", "gpu_usage")

        layout.addLayout(grid)
        return card

    def _add_combined_row(self, grid, row, label, prop, unit=""):
        """添加普通信息行"""
        # 标签
        lbl = QLabel(label)
        lbl.setStyleSheet("color: #7f8c8d; font: 14px 'Segoe UI';")
        grid.addWidget(lbl, row, 0, Qt.AlignLeft)

        # 值显示
        value = QLabel("--")
        value.setStyleSheet("""
            QLabel {
                font: bold 16px 'Segoe UI';
                color: #2c3e50;
                min-width: 120px;
            }
        """)
        setattr(self, prop, value)
        grid.addWidget(value, row, 1, Qt.AlignLeft)

        # 单位
        if unit:
            unit_lbl = QLabel(unit)
            unit_lbl.setStyleSheet("color: #95a5a6; font: 12px 'Segoe UI';")
            grid.addWidget(unit_lbl, row, 2, Qt.AlignLeft)

    def _add_combined_progress(self, grid, row, label, prop):
        """添加进度条信息行"""
        lbl = QLabel(label)
        lbl.setStyleSheet("color: #7f8c8d; font: 14px 'Segoe UI';")
        grid.addWidget(lbl, row, 0, Qt.AlignLeft)

        progress = QProgressBar()
        progress.setRange(0, 100)
        progress.setTextVisible(True)
        progress.setStyleSheet(f"""
            QProgressBar {{
                background: #ecf0f1;
                height: 24px;
                border-radius: 8px;
                font: 12px 'Segoe UI';
                color: #2c3e50;
            }}
            QProgressBar::chunk {{
                background: qlineargradient(x1:0, y1:0, x1:1, y1:0,
                    stop:0 {self._get_progress_color(0)}, 
                    stop:1 {self._get_progress_color(100)});
                border-radius: 8px;
            }}
        """)
        setattr(self, f"{prop}_progress", progress)
        grid.addWidget(progress, row, 1, 1, 2)

    def _init_data(self):
        """初始化数据"""
        self.cpu_model.setText("Intel Core i7-12700K")
        self.cpu_temp.setText("--")
        self.cpu_freq.setText("--")
        self.cpu_usage_progress.setValue(0)

        self.gpu_model.setText("NVIDIA RTX 3080")
        self.gpu_temp.setText("--")
        self.gpu_freq.setText("--")
        self.gpu_usage_progress.setValue(0)

    def _refresh_info(self):
        """刷新硬件信息"""
        try:
            raw_data = format_data()
            cpu_data, gpu_data = self._parse_hardware_data(raw_data)

            # 更新CPU信息
            self._update_combined_data(cpu_data, "cpu")
            # 更新GPU信息
            self._update_combined_data(gpu_data, "gpu")

            self.status_label.setText(
                f"最后更新: {datetime.datetime.now().strftime('%H:%M:%S')}"
            )

        except Exception as e:
            QMessageBox.warning(self, "数据错误", f"硬件数据获取失败: {str(e)}")

    def _update_combined_data(self, data, prefix):
        """更新数据（静默处理无效值）"""
        if not data:
            return

        # 更新文本数据
        for field in ["model", "temp", "freq"]:
            widget = getattr(self, f"{prefix}_{field}", None)
            if widget and data.get(field):
                widget.setText(data[field])

        # 处理使用率（已通过数据清洗保证是数字字符串）
        try:
            progress = getattr(self, f"{prefix}_usage_progress")
            usage = float(data.get('usage', '0'))
        except Exception:  # 终极异常保护
            usage = 0

        progress.setValue(usage)

        # 更新进度条渐变色
        progress.setStyleSheet(f"""
              QProgressBar::chunk {{
                  background: qlineargradient(x1:0, y1:0, x1:1, y1:0,
                      stop:0 {self._get_progress_color(0)}, 
                      stop:1 {self._get_progress_color(usage)});
              }}
          """)

    # 以下方法保持不变
    def _refresh_button_style(self):
        return """
            QPushButton {
                background: qlineargradient(x1:0, y1:0, x1:1, y1:0,
                    stop:0 #3498DB, stop:1 #2980B9);
                color: white;
                border: none;
                border-radius: 6px;
                padding: 8px 20px;
                font: 14px '微软雅黑';
            }
            QPushButton:hover {
                background: qlineargradient(x1:0, y1:0, x1:1, y1:0,
                    stop:0 #2980B9, stop:1 #3498DB);
            }
            QPushButton:pressed {
                background: #1B4F72;
            }
        """

    def _get_progress_color(self, value):
        if value < 30:
            return "#2ecc71"
        elif value < 70:
            return "#f1c40f"
        else:
            return "#e74c3c"