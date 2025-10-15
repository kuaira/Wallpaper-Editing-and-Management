from PySide6.QtGui import QPainter, QLinearGradient, QColor
from PySide6.QtWidgets import QFrame

#左侧标题栏渐变框
class GradientFrame(QFrame):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedWidth(200)

    def paintEvent(self, event):
        painter = QPainter(self)
        rect = self.rect()
        gradient = QLinearGradient(rect.topLeft(), rect.bottomRight())
        gradient.setColorAt(0, QColor("#BC95C6"))
        gradient.setColorAt(1, QColor("#7DC4CC"))
        painter.fillRect(rect, gradient)
        super().paintEvent(event)
