from PySide6.QtWidgets import QPushButton, QHBoxLayout, QWidget, QVBoxLayout
#主页按键布局
class ButtonController:
    def __init__(self, main_window):
        self.main_window = main_window
        self.content_layout = QVBoxLayout()  # 确保这里正确初始化
        self._init_control_buttons()

    def _init_control_buttons(self):
        button_container = QWidget()
        button_layout = QHBoxLayout(button_container)

        # Create buttons
        self.up_button = QPushButton("上一张")
        self.next_button = QPushButton("下一张")
        self.random_button = QPushButton("随机播放")
        self.run_button = QPushButton("下载")
        self.order_button = QPushButton("顺序播放")
        self.game_mode_button = QPushButton("游戏模式")  # 新增按钮

        # Set button styles and sizes
        for btn in [self.up_button, self.next_button, self.random_button, self.order_button,self.game_mode_button]:
            btn.setFixedSize(150, 50)
            btn.setStyleSheet("""
            QPushButton {
                background-color: #3D8FD4;  /* 图片中的蓝色背景 */
                color: black;                /* 黑色字体 */
                border: 2px solid #2C6DA5;   /* 深蓝色边框 */
                border-radius: 5px;
                font: bold 14px '微软雅黑';  /* 加粗中文字体 */
                padding: 8px 15px;
                min-width: 100px;
            }
            QPushButton:hover {
                background-color: #2C6DA5;   /* 悬停深蓝色 */
                border-color: #1E4A7E;
            }
            QPushButton:pressed {
                background-color: #1E4A7E;   /* 按下更深蓝色 */
            }
            QPushButton:disabled {
                background-color: #A0C4E4;  /* 禁用浅蓝色 */
                color: #666666;
            }
        """)
        self.main_window.game_mode_button = self.game_mode_button  # 新增这行
        self.up_button.clicked.connect(self.main_window.prev_theme)
        self.next_button.clicked.connect(self.main_window.next_theme)
        self.run_button.clicked.connect(self.main_window.send_to_device)
        self.game_mode_button.clicked.connect(self.main_window.toggle_game_mode)
        # Style for the run button
        self.run_button.setStyleSheet("""
            QPushButton {
                background-color: #3D8FD4;  /* 图片中的蓝色背景 */
                color: black;                /* 黑色字体 */
                border: 2px solid #2C6DA5;   /* 深蓝色边框 */
                border-radius: 5px;
                font: bold 14px '微软雅黑';  /* 加粗中文字体 */
                padding: 8px 15px;
                min-width: 100px;
            }
            QPushButton:hover {
                background-color: #2C6DA5;   /* 悬停深蓝色 */
                border-color: #1E4A7E;
            }
            QPushButton:pressed {
                background-color: #1E4A7E;   /* 按下更深蓝色 */
            }
            QPushButton:disabled {
                background-color: #A0C4E4;  /* 禁用浅蓝色 */
                color: #666666;
            }
        """)

        # Add buttons to layout
        button_layout.addWidget(self.up_button)
        button_layout.addWidget(self.next_button)

        button_qlabe = QWidget()
        button_lay = QHBoxLayout(button_qlabe)
        button_lay.addWidget(self.order_button)
        button_lay.addWidget(self.game_mode_button)
        button_lay.addWidget(self.random_button)

        # Create remaining layout for run button
        self.content_layout = QVBoxLayout()  # 这里替换原来的局部变量
        self.content_layout.addWidget(button_container)
        self.content_layout.addWidget(button_qlabe)
        self.content_layout.addWidget(self.run_button)

    def on_save(self):
        """保存按钮点击事件（新增游戏模式检测）"""
        # 如果游戏模式正在运行，则先退出
        if getattr(self.main_window, '_game_mode_running', False):
            self.main_window.toggle_game_mode()