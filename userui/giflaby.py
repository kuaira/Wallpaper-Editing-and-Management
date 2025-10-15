from PySide6.QtCore import QSize, Qt
from PySide6.QtGui import QFontMetrics, QFont, QMovie, QPainter
from PySide6.QtWidgets import QSizePolicy, QLabel

class GifLabel(QLabel):
    def __init__(self, gif_path, text_positions, parent=None):
        super().__init__(parent)
        self.text_cache = []
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)

        self.movie = QMovie(gif_path)
        self.movie.setCacheMode(QMovie.CacheAll)
        self.movie.setSpeed(100)
        self.movie.frameChanged.connect(self.handle_first_frame)
        self.setMovie(self.movie)

        self.original_text_positions = text_positions
        self.first_frame_processed = False
        self.content_margin = 20  # 统一四周的边距
        self.movie.start()

    def handle_first_frame(self):
        if not self.first_frame_processed and self.movie.frameCount() > 0:
            self.precompute_text_layout()
            self.first_frame_processed = True
            self.movie.frameChanged.disconnect(self.handle_first_frame)
            self.movie.frameChanged.connect(self.update)

    def precompute_text_layout(self):
        original_pixmap = self.movie.currentPixmap()
        if original_pixmap.isNull():
            return

        # 计算内容区域（考虑四周边距）
        content_width = max(0, self.width() - 2 * self.content_margin)
        content_height = max(0, self.height() - 2 * self.content_margin)

        # 获取原图尺寸
        original_width = original_pixmap.width()
        original_height = original_pixmap.height()

        # 计算缩放比例
        if original_width == 0 or original_height == 0:
            return
        self.scale = min(
            content_width / original_width,
            content_height / original_height
        )

        # 计算缩放后尺寸
        scaled_width = original_width * self.scale
        scaled_height = original_height * self.scale

        # 计算居中偏移量（考虑边距）
        self.x_offset = self.content_margin + (content_width - scaled_width) // 2
        self.y_offset = self.content_margin + (content_height - scaled_height) // 2

        # 预计算文本布局
        self.text_cache = []
        for pos in self.original_text_positions:
            # 转换原始坐标到缩放后坐标
            x = self.x_offset + pos["x"] * self.scale
            y = self.y_offset + pos["y"] * self.scale

            # 动态调整字体大小
            font = QFont("Microsoft YaHei", 20)
            base_size = 20 * self.scale
            font.setPointSizeF(base_size)
            metrics = QFontMetrics(font)
            text = pos["text"]

            # 计算最大可用空间
            max_width = scaled_width - pos["x"] * self.scale
            max_height = scaled_height - pos["y"] * self.scale

            # 自适应调整字体大小
            while (metrics.horizontalAdvance(text) > max_width or
                   metrics.height() > max_height) and base_size > 8:
                base_size -= 1
                font.setPointSizeF(base_size)
                metrics = QFontMetrics(font)

            # 计算最终绘制位置
            final_y = y + metrics.ascent()
            self.text_cache.append({
                "font": font,
                "text": text,
                "pos": (x, final_y)
            })

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)

        # 绘制缩放后的GIF
        if current_pixmap := self.movie.currentPixmap():
            scaled_pixmap = current_pixmap.scaled(
                int(current_pixmap.width() * self.scale),
                int(current_pixmap.height() * self.scale),
                Qt.KeepAspectRatio,
                Qt.SmoothTransformation
            )
            painter.drawPixmap(self.x_offset, self.y_offset, scaled_pixmap)

        # 绘制所有文本
        painter.setPen(Qt.white)
        for item in self.text_cache:
            painter.setFont(item["font"])
            painter.drawText(*map(int, item["pos"]), item["text"])

    def resizeEvent(self, event):
        if self.first_frame_processed:
            self.precompute_text_layout()
        super().resizeEvent(event)