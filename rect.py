from PySide6.QtGui import QIcon,  QPixmap, QPalette
from PySide6.QtWidgets import QApplication, QSystemTrayIcon, QMenu, QFrame
from PySide6.QtCore import  Qt
from PySide6.QtWidgets import ( QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
                               QLabel, QPushButton, QComboBox, QMessageBox, QSizePolicy,
                               QStackedWidget,  )
from adb import execute_adb_command, file_log1, adb_command,  adb_push
from button import ButtonController
from equipment.linetxt import DeviceInfoPage
from userui.giflaby import GifLabel
from weight.DeviceSettings import DeviceSetting
from weight.grandframe import GradientFrame
from weight.themlist import CustomComboBoxDelegate
from weight.title import CustomTitleBar

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowFlags(Qt.FramelessWindowHint)
        self.title_bar = CustomTitleBar(self)
        self.setMenuWidget(self.title_bar)
        screen = QApplication.primaryScreen().availableGeometry()
        margin = 60  # 四周保留边距

        # 计算初始窗口尺寸（不超过1200x800）
        window_width = min(screen.width() - margin, 1200)
        window_height = min(screen.height() - margin, 800)

        # 设置尺寸约束（可缩放到屏幕的50%-95%）
        self.setMinimumSize(int(screen.width() * 0.5), int(screen.height() * 0.5))
        self.setMaximumSize(int(screen.width() * 0.95), int(screen.height() * 0.95))

        # 初始位置居中
        self.resize(window_width, window_height)
        self.move(
            (screen.width() - self.width()) // 2,
            (screen.height() - self.height()) // 2
        )
        self.tray_icon = QSystemTrayIcon(self)
        self.tray_icon.setIcon(QIcon(r"image\ui.jpg"))  # 请准备一个图标文件
        tray_menu = QMenu()
        exit_action = tray_menu.addAction("退出")
        exit_action.triggered.connect(self.quit_app)

        self.tray_icon.setContextMenu(tray_menu)
        self.tray_icon.activated.connect(self.on_tray_activated)
        # Initialize theme configuration
        self.themes = {
            "44. 高达主题": {
                "image_path": r"image\1.gif",
                "image_demo": r"image\demo_2",
                "image_name": "[EXECUTE:demo_2]",
                "image_chmod": r"demo\demo_2",
                "text_positions": [
                    {"text": " ", "x": 30, "y": 50},
                    {"text": "", "x": 60, "y": 100},
                    {"text": "", "x": 90, "y": 150},
                    {"text": "", "x": 120, "y": 200}
                ]
            },
            "45. 机甲主题": {
                "image_path": r"image\2.gif",
                "image_demo": r"demo\demo_3",
                "image_name": "[EXECUTE:demo_3]",
                "image_chmod": r"/root/lib/demo_3",
                "text_positions": [
                     {"text": "", "x": 450, "y": 100},
                    {"text": "", "x": 60, "y": 100},
                    {"text": "", "x": 90, "y": 150},
                    {"text": "", "x": 120, "y": 200}
                ]
            }
        }

        # Main window layout
        self.central_widget = QWidget()
        self.setCentralWidget(self.central_widget)
        self.main_layout = QHBoxLayout(self.central_widget)

        # Initialize sidebar
        self._init_sidebar()

        # Initialize content stacked layout
        self._init_content_stacked()

        # Initialize theme control
        self.current_gif_label = None
        self.theme_names = list(self.themes.keys())
        self.current_theme_index = 0
        self.update_theme(self.theme_names[0])



    def _init_sidebar(self):
        """Sidebar initialization"""
        self.sidebar = GradientFrame()
        self.sidebar.setFixedWidth(200)
        sidebar_layout = QVBoxLayout(self.sidebar)

        buttons = [
            ("主页", self.show_theme_page),
            ("电脑信息", self.show_device_info),
            ("设备设置", self.show_settings_info),
            ("主题编辑", lambda: QMessageBox.information(self, "提示", "功能开发中")),
            ("关于", self.show_about_dialog)
        ]

        for text, callback in buttons:
            btn = QPushButton(text)
            btn.setStyleSheet("""
                QPushButton { 
                    background-color: transparent; 
                    color: black; 
                    border: none; 
                    font-size: 16px; 
                    padding: 8px 15px;
                    min-height: 30px;
                    text-align: left;
                }
                QPushButton:hover {
                    background-color: #3D8FD4;
                    color: white;
                    border-radius: 4px;
                }
            """)
            btn.clicked.connect(callback)
            sidebar_layout.addWidget(btn)

        self.main_layout.addWidget(self.sidebar)

    def _init_content_stacked(self):
        """Main content stacked layout"""
        self.stacked_content = QStackedWidget()

        # 按顺序初始化所有页面
        self._init_theme_page()  # 索引 0
        self._init_device_page()  # 索引 1
        self.settings_page = DeviceSetting()  # 索引 2
        self.stacked_content.addWidget(self.settings_page)
        self._init_about_page()  # 新增关于页面 索引3
        self.main_layout.addWidget(self.stacked_content)


    def _init_theme_page(self):
        """Theme page layout"""

        # Theme selection widget
        self.theme_label = QLabel("主题列表:")
        self.theme_label.setStyleSheet("color: #2C3E50; font-size: 14pt;")
        self.theme_dropdown = QComboBox()


        self.theme_dropdown.addItems(self.themes.keys())
        self.theme_dropdown.setItemDelegate(CustomComboBoxDelegate())
        self.theme_dropdown.view().setMinimumWidth(400)
        self.theme_dropdown.setMinimumHeight(40)
        self.theme_dropdown.currentTextChanged.connect(self.update_theme)  # 新增代码
        # GIF display area
        self.stacked_widget = QStackedWidget()
        self.stacked_widget.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        self.theme_page = QWidget()
        layout = QVBoxLayout(self.theme_page)



        # Assemble theme page
        layout.addWidget(self.theme_label)
        layout.addWidget(self.theme_dropdown)
        layout.addWidget(self.stacked_widget)
        # 初始化控制按钮
        self._init_control_buttons()  # 这行需要放在布局组装之前
        self.stacked_content.addWidget(self.theme_page)  # 确保将主题页面添加到堆栈中

    def _init_control_buttons(self):
        # 创建按钮控制器实例
        button_controller = ButtonController(self)

        # 直接将按钮控制器的布局添加到主题页面布局
        self.theme_page.layout().addLayout(button_controller.content_layout)

    def _init_device_page(self):
        """设备信息页面初始化"""
        self.device_page = DeviceInfoPage()
        self.stacked_content.addWidget(self.device_page)

    def update_theme(self, theme_name):
        """更新主题显示"""
        if theme_name not in self.themes:
            return

        theme_data = self.themes[theme_name]

        # 清理旧内容
        if self.current_gif_label:
            self.current_gif_label.movie.stop()
            self.stacked_widget.removeWidget(self.current_gif_label)
            self.current_gif_label.deleteLater()

        try:
            # 创建新GIF标签
            self.current_gif_label = GifLabel(
                theme_data["image_path"],
                theme_data["text_positions"]
            )
            self.stacked_widget.addWidget(self.current_gif_label)
            self.stacked_widget.setCurrentWidget(self.current_gif_label)
        except Exception as e:
            QMessageBox.critical(self, "加载错误", f"无法加载主题资源:\n{str(e)}")

    def _init_about_page(self):
        """初始化关于页面"""
        self.about_page = QWidget()

        # 设置自适应背景
        self.about_page.setAutoFillBackground(True)
        palette = self.about_page.palette()
        palette.setBrush(QPalette.Window, QPixmap(r'image\ui.jpg').scaled(
            self.size(),  # 使用主窗口尺寸
            Qt.IgnoreAspectRatio,
            Qt.SmoothTransformation
        ))
        self.about_page.setPalette(palette)

        main_layout = QVBoxLayout(self.about_page)
        main_layout.setContentsMargins(30, 30, 30, 30)  # 增加外围边距
        main_layout.setSpacing(0)

        # 标题样式优化
        title_label = QLabel("矩阵星球")
        title_label.setAlignment(Qt.AlignCenter)
        title_label.setStyleSheet("""
            QLabel {
                font: bold 32px '微软雅黑';
                color: #2C3E50;
                padding: 20px;
                background: rgba(255,255,255,0.9);
                border-radius: 10px;
                margin-bottom: 30px;
            }
        """)
        main_layout.addWidget(title_label)

        # 内容容器样式
        self.container_frame = QWidget()
        self.container_frame.setStyleSheet("""
            QWidget {
                background: rgba(255,255,255,0.85);
                border-radius: 12px;
                padding: 25px;
                min-width: 400px;
            }
        """)
        self.container_frame.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)

        container_layout = QVBoxLayout(self.container_frame)
        container_layout.setContentsMargins(20, 20, 20, 20)
        container_layout.setSpacing(15)

        # 版本信息
        versions = [
            ("<b style='color:#34495E;'>数据库版本：</b>", "<span style='color:#2C3E50;'>2023/1/31</span>"),
            ("<b style='color:#34495E;'>软件版本：</b>", "<span style='color:#2C3E50;'>2023/1/31</span>")
        ]
        for label, value in versions:
            row = QHBoxLayout()
            row.addWidget(QLabel(label))
            row.addWidget(QLabel(value))
            container_layout.addLayout(row)

        # 分隔线样式
        separator = QFrame()
        separator.setFrameShape(QFrame.HLine)
        separator.setStyleSheet("""
            QFrame {
                border: 1px solid #BDC3C7;
                margin: 20px 0;
            }
        """)
        container_layout.addWidget(separator)

        # 社交媒体链接
        social_links = [
            ("B站：", "@矩阵星球", "https://space.bilibili.com/3546676648216765"),
            ("优酷：", "@矩阵星球", "https://www.youku.com"),
            ("官网：", "www.juzhenxingqiu.com", "http://www.juzhenxingqiu.com/")
        ]
        for platform, account, url in social_links:
            row = QHBoxLayout()
            platform_label = QLabel(f"<span style='color:#34495E;'>{platform}</span>")
            link_label = QLabel(f'<a href="{url}" style="color:#2980B9; text-decoration:none;">{account}</a>')
            link_label.setOpenExternalLinks(True)
            row.addWidget(platform_label)
            row.addWidget(link_label)
            row.addStretch()
            container_layout.addLayout(row)

        # 主布局配置
        main_layout.addWidget(self.container_frame, 1, Qt.AlignCenter)  # 保持居中但可扩展

        self.stacked_content.addWidget(self.about_page)
    def show_device_info(self):
        """显示电脑信息"""
        self.stacked_content.setCurrentIndex(1)
        # 首次加载时触发数据刷新
        self.device_page._refresh_info()

    def show_theme_page(self):
        """显示主题页面"""
        self.stacked_content.setCurrentIndex(0)

    def show_settings_info(self):
        """显示设置信息"""
        self.stacked_content.setCurrentIndex(2)  # 切换到设置页面

    def show_about_dialog(self):
        """显示关于页面"""
        self.stacked_content.setCurrentIndex(3)

    def prev_theme(self):
        current_theme = self.theme_dropdown.currentText()
        self.current_theme_index = self.theme_names.index(current_theme)

        # 更新当前主题索引
        self.current_theme_index = (self.current_theme_index - 1) % len(self.theme_names)

        # 更新界面主题
        self.update_theme(self.theme_names[self.current_theme_index])

        # 更新下拉选择框的当前索引
        self.theme_dropdown.setCurrentIndex(self.current_theme_index)

    def next_theme(self):
        current_theme = self.theme_dropdown.currentText()
        self.current_theme_index = self.theme_names.index(current_theme)

        # 更新当前主题索引
        self.current_theme_index = (self.current_theme_index + 1) % len(self.theme_names)

        # 更新界面主题
        self.update_theme(self.theme_names[self.current_theme_index])

        # 更新下拉选择框的当前索引
        self.theme_dropdown.setCurrentIndex(self.current_theme_index)

    def send_to_device(self):
        current_theme = self.theme_dropdown.currentText()
        theme_data = self.themes.get(current_theme)

        if not theme_data:
            QMessageBox.warning(self, "错误", "无效主题")
            return

        try:

            file = theme_data["image_demo"]
            chmod_path = theme_data["image_chmod"]
            adb_push(file, chmod_path)
            chmod_result = adb_command(chmod_path)
            if "错误" in str(chmod_result):
                raise Exception(f"权限设置失败: {chmod_result}")
            # 4. 发送执行命令
            command = theme_data["image_name"]
            exec_result = execute_adb_command(command, file_log1)

            if exec_result is not None:
                QMessageBox.information(self, "成功", "操作成功完成！")
            else:
                QMessageBox.warning(self, "错误", "命令执行失败，请检查：\n"
                                                  "1. usb连接是否正常\n"
                                                  "2. 设备存储空间是否充足\n"
                                                  )

        except Exception as e:
            QMessageBox.critical(self, "严重错误",
                                 f"操作过程中发生异常:\n{str(e)}\n"
                                 "建议检查:\n"
                                 "1. USB调试模式是否开启\n"
                                 "2. 设备是否已root\n"
                                 "3. 文件路径是否存在")



    def toggle_game_mode(self):
        """切换游戏模式（按钮点击+信号触发都会调用）"""


    def on_tray_activated(self, reason):
            # 左键点击恢复窗口
            if reason == QSystemTrayIcon.Trigger:
                self.showNormal()
                self.activateWindow()

    def quit_app(self):
            self.tray_icon.hide()
            QApplication.quit()
