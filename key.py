import keyboard
import serial
import serial.tools.list_ports
import time
from threading import Thread
import queue

from PySide6.QtCore import QObject, Signal

# 设备标识
DEVICE_VID = 0x1A86
DEVICE_PID = 0x5722

class KeyboardListener(QObject):  # 必须继承 QObject
    exit_triggered = Signal()  # 类作用域内定义信号

    def __init__(self):
        super().__init__()  # 初始化 QObject
        self.exit_flag = False
        self.ser = None
        self.pressed_keys = set()
        self.key_queue = queue.Queue()
        self.sender_thread = None
        self.listener_running = False


    def find_device_port(self):
        """查找指定VID/PID的串口设备"""
        ports = serial.tools.list_ports.comports()
        for port in ports:
            if port.vid == DEVICE_VID and port.pid == DEVICE_PID:
                return port.device
        return None

    def _on_key_event(self, event):
        """处理键盘事件"""
        key = event.name.lower()

        # 处理退出组合键
        if event.event_type == keyboard.KEY_DOWN:
            if key in ['q', 'esc']:
                self.stop()
                return

        # 更新按键状态
        if event.event_type == keyboard.KEY_DOWN:
            if key not in self.pressed_keys:
                self.pressed_keys.add(key)
                self._update_queue()
        elif event.event_type == keyboard.KEY_UP:
            if key in self.pressed_keys:
                self.pressed_keys.discard(key)
                self._update_queue()

    def _update_queue(self):
        """更新按键组合到队列"""
        combo = '+'.join(sorted(self.pressed_keys)) if self.pressed_keys else ''
        with self.key_queue.mutex:
            self.key_queue.queue.clear()
        self.key_queue.put(combo)

    def _serial_sender(self):
        """串口数据发送线程"""
        while not self.exit_flag:
            try:
                combo = self.key_queue.get(timeout=0.1)
                if combo and self.ser and self.ser.is_open:
                    data = f"{combo}\n".encode('utf-8')
                    self.ser.write(data)
                    print(f"发送: {data.decode().strip()}")
            except queue.Empty:
                continue
            except Exception as e:
                print(f"发送错误: {e}")
                self.stop()

    def start(self):
        """启动监听"""
        if self.listener_running:
            return

        port = self.find_device_port()
        if not port:
            raise ConnectionError("未找到目标设备")

        try:
            self.ser = serial.Serial(
                port=port,
                baudrate=57600,
                bytesize=serial.EIGHTBITS,
                parity=serial.PARITY_NONE,
                stopbits=serial.STOPBITS_ONE,
                timeout=1
            )
            print(f"已连接串口: {port}")

            # 启动发送线程
            self.exit_flag = False
            self.sender_thread = Thread(target=self._serial_sender, daemon=True)
            self.sender_thread.start()

            # 注册键盘监听
            keyboard.hook(self._on_key_event)
            self.listener_running = True
            print("游戏模式已启动")

        except Exception as e:
            print(f"启动失败: {e}")
            self.stop()

    def stop(self):
        """停止监听"""
        if not self.listener_running:
            return

        self.exit_flag = True
        self.listener_running = False

        if self.sender_thread and self.sender_thread.is_alive():
            self.sender_thread.join(timeout=1)

        if self.ser and self.ser.is_open:
            self.ser.close()
            print("串口连接已关闭")

        keyboard.unhook_all()
        self.pressed_keys.clear()


# 单例实例
_listener = KeyboardListener()


def start_listener():
    """外部启动接口"""
    _listener.start()


def stop_listener():
    """外部停止接口"""
    _listener.stop()

