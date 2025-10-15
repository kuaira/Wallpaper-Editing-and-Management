import sys
from PySide6.QtCore import QThread, Signal
from PySide6.QtWidgets import QApplication
import usbhot
from rect import MainWindow
import keyboard

class USBHotThread(QThread):
    finished = Signal()

    def __init__(self, manager):
        super().__init__()
        self.manager = manager

    def run(self):
        self.manager.start_main_loop()
        self.finished.emit()

def main():
    app = QApplication(sys.argv)
    app.setQuitOnLastWindowClosed(False)

    # 初始化界面
    window = MainWindow()
    window.show()
    window.tray_icon.show()

    # 初始化USB热键管理器
    manager = usbhot.USBHotManager()

    # 注册系统级热键（在主线程）
    keyboard.add_hotkey('ctrl+1', manager.toggle_data_sender)
    keyboard.add_hotkey('ctrl+2', manager.start_keyboard_mode)
    keyboard.add_hotkey('esc', manager.stop)

    # 启动USB监控线程
    usbhot_thread = USBHotThread(manager)
    usbhot_thread.finished.connect(app.quit)
    usbhot_thread.start()

    # 进入主循环
    sys.exit(app.exec())

if __name__ == "__main__":
    main()