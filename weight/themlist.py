from PySide6.QtCore import Qt, QRectF, QRect, QSize
from PySide6.QtWidgets import QStyledItemDelegate,QStyle
from PySide6.QtGui import QColor, QFont,QLinearGradient,QPen

#列表框
class CustomComboBoxDelegate(QStyledItemDelegate):
    def paint(self, painter, option, index):
        rect = option.rect.adjusted(4, 4, -4, -4)  # 增加更大的内边距
        painter.save()

        # 使用新的渐变颜色
        gradient = QLinearGradient(rect.topLeft(), rect.bottomRight())
        gradient.setColorAt(0, QColor("#a1c4fd"))  # 浅粉色
        gradient.setColorAt(1, QColor("#c2e9fb"))  # 亮绿色
        painter.fillRect(rect, gradient)

        if option.state & QStyle.State_MouseOver:
            # 使用更宽的圆角边框
            painter.setPen(QPen(QColor("#000000"), 2))  # 橙色边框，宽度为2
            rounded_rect = QRectF(rect).adjusted(1, 1, -1, -1)  # 边框稍微内缩以避免视觉上的溢出
            painter.drawRoundedRect(rounded_rect, 5, 5)  # 圆角半径保持为5

        # 文本颜色设置为深色以确保在亮色背景上可读
        painter.setPen(QColor(0, 0, 0, 255))  # 不透明黑色
        font = QFont("Arial", 12, QFont.Bold)
        painter.setFont(font)

        # 文本对齐，并留出边框和内边距的空间
        text_rect = QRect(rect.left() + 10, rect.top() + 2, rect.width() - 20, rect.height() - 4)
        painter.drawText(text_rect, Qt.AlignVCenter | Qt.AlignLeft, index.data(Qt.DisplayRole))

        painter.restore()

    def sizeHint(self, option, index):
        # 获取基础尺寸
        base_size = super().sizeHint(option, index)

        # 动态计算字体高度
        font = QFont("Arial", 12, QFont.Bold)
        font_metrics = option.fontMetrics
        text_height = font_metrics.height()

        # 设置总高度：字体高度 + 上下内边距（各8像素）
        height = text_height + 32  # 16 = 8px上边距 + 8px下边距

        # 宽度至少保持基础值，或根据需求调整
        width = max(400, base_size.width())  # 最小宽度200px

        return QSize(width, height)