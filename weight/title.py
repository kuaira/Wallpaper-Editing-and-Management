
from PySide6.QtCore import Qt, QPoint
from PySide6.QtGui import (QCursor, QPainter,QColor, QLinearGradient)
from PySide6.QtWidgets import( QWidget, QPushButton, QLabel,QHBoxLayout)


#标题栏
class CustomTitleBar(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedHeight(50)
        self.setAttribute(Qt.WA_StyledBackground)
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 8, 0)
        layout.addStretch()

        self.minimize_button = QPushButton("－")
        self.close_button = QPushButton("×")
        self.title_label = QLabel("UI设计", self)
        self.title_label.setStyleSheet("color: green; font-size: 16pt; font-weight: bold;")

        for btn in [self.minimize_button, self.close_button]:
            btn.setFixedSize(40, 30)
            btn.setStyleSheet("""
                QPushButton {
                    background: transparent;
                    font: 20px;
                    color: white;
                }
                QPushButton:hover { background: rgba(255,255,255,0.2); }
            """)

        layout.addWidget(self.minimize_button)
        layout.addWidget(self.close_button)


        self.minimize_button.clicked.connect(self.window().showMinimized)
        self.close_button.clicked.connect(self.window().hide)  # 修改为隐藏窗口
        # 鼠标拖动相关属性
        self.dragging = False
        self.offset = QPoint(0, 0)

    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            self.dragging = True
            # 使用QCursor.pos()获得全局鼠标位置
            self.offset = QCursor.pos() - self.window().pos()  # 当前光标相对窗口的位置
            event.accept()  # 接受事件

    def mouseMoveEvent(self, event):
        if self.dragging:
            # 使用QCursor.pos()获得全局鼠标位置
            new_position = QCursor.pos() - self.offset
            self.window().move(new_position)  # 移动窗口到新的位置
            event.accept()  # 接受事件

    def mouseReleaseEvent(self, event):
        if event.button() == Qt.LeftButton and self.dragging:
            self.dragging = False  # 停止拖动
            event.accept()  # 接受事件
    def paintEvent(self, event):
        painter = QPainter(self)
        gradient = QLinearGradient(0, 0, self.width(), 0)
        gradient.setColorAt(0, QColor("#BC95C6"))
        gradient.setColorAt(1, QColor("#7DC4CC"))
        painter.fillRect(self.rect(), gradient)
