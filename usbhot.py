import keyboard
import time
import serial
import serial.tools.list_ports
import threading
import queue
from gcc import format_data

# 全局配置
DEVICE_VID = 0x1A86
DEVICE_PID = 0x5722

class KeyboardModeController:
    """键盘监听模式控制器"""
    def __init__(self):
        self.pressed_keys = set()
        self.ser = None
        self.key_queue = queue.Queue()
        self.sender_thread = None
        self.running = False
        self.exit_flag = threading.Event()
        self.lock = threading.Lock()

    def find_device_port(self):
        """查找串口设备"""
        ports = serial.tools.list_ports.comports()
        for port in ports:
            if port.vid == DEVICE_VID and port.pid == DEVICE_PID:
                return port.device
        return None

    def _keyboard_handler(self, event):
        """处理键盘事件"""
        if event.event_type == keyboard.KEY_DOWN:
            key = event.name.lower()
            if key == 'esc':
                self.stop()
                return

            if key not in self.pressed_keys:
                self.pressed_keys.add(key)
                self._update_queue()

        elif event.event_type == keyboard.KEY_UP:
            key = event.name.lower()
            if key in self.pressed_keys:
                self.pressed_keys.remove(key)
                self._update_queue()

    def _update_queue(self):
        """更新按键队列"""
        combo = '+'.join(sorted(self.pressed_keys)) if self.pressed_keys else ''
        with self.key_queue.mutex:
            self.key_queue.queue.clear()
        self.key_queue.put(combo)

    def _send_thread(self):
        """数据发送线程"""
        while not self.exit_flag.is_set():
            try:
                combo = self.key_queue.get(timeout=0.1)
                if combo and self.ser and self.ser.is_open:
                    data = f"{combo}\n".encode('utf-8')
                    self.ser.write(data)
                    print(f"[键盘模式] 发送: {data.decode().strip()}")
            except (queue.Empty, serial.SerialException):
                continue
            except Exception as e:
                print(f"[键盘模式] 发送错误: {e}")
                self.stop()

    def start(self):
        """启动键盘监听模式"""
        with self.lock:
            if self.running:
                return

            port = self.find_device_port()
            if not port:
                print("[键盘模式] 未找到设备")
                return

            try:
                self.ser = serial.Serial(
                    port=port,
                    baudrate=57600,
                    bytesize=serial.EIGHTBITS,
                    parity=serial.PARITY_NONE,
                    stopbits=serial.STOPBITS_ONE,
                    timeout=1
                )
                print(f"[键盘模式] 已连接 {port}")

                self.exit_flag.clear()
                self.sender_thread = threading.Thread(target=self._send_thread)
                self.sender_thread.start()

                keyboard.hook(self._keyboard_handler)
                self.running = True
                print("[键盘模式] 已启动（按ESC退出）")

            except Exception as e:
                print(f"[键盘模式] 启动失败: {e}")
                self.stop()

    def stop(self):
        """停止键盘监听模式"""
        with self.lock:
            if not self.running:
                return

            self.exit_flag.set()
            self.running = False

            if self.sender_thread and self.sender_thread.is_alive():
                self.sender_thread.join(timeout=1)

            if self.ser and self.ser.is_open:
                self.ser.close()
                print("[键盘模式] 串口已关闭")

            keyboard.unhook(self._keyboard_handler)
            self.pressed_keys.clear()

class DataSender:
    """周期数据发送控制器"""
    def __init__(self):
        self.ser = None
        self.sending = False
        self.send_thread = None
        self.exit_flag = threading.Event()
        self.lock = threading.Lock()

    def initialize_serial(self):
        """初始化串口连接"""
        port = self.find_device_port()
        if not port:
            print("[数据模式] 未找到设备")
            return False

        try:
            if self.ser and self.ser.is_open:
                self.ser.close()

            self.ser = serial.Serial(
                port=port,
                baudrate=57600,
                bytesize=serial.EIGHTBITS,
                parity=serial.PARITY_NONE,
                stopbits=serial.STOPBITS_ONE,
                timeout=1
            )
            print(f"[数据模式] 已连接 {port}")
            return True
        except Exception as e:
            print(f"[数据模式] 连接失败: {e}")
            return False

    def find_device_port(self):
        """查找设备端口"""
        ports = serial.tools.list_ports.comports()
        for port in ports:
            if port.vid == DEVICE_VID and port.pid == DEVICE_PID:
                return port.device
        return None

    def _send_loop(self):
        """数据发送循环"""
        while not self.exit_flag.is_set() and self.sending:
            try:
                if not self.ser or not self.ser.is_open:
                    print("[数据模式] 连接已断开")
                    self.stop()
                    return

                data = format_data()
                packet = f"{{{data}}}\n"
                self.ser.write(packet.encode('utf-8'))
                print(f"[数据模式] 发送: {packet.strip()}")
                time.sleep(1)
            except Exception as e:
                print(f"[数据模式] 发送错误: {e}")
                self.stop()

    def toggle(self):
        """切换发送状态"""
        with self.lock:
            if self.sending:
                self.stop()
            else:
                if self.initialize_serial():
                    self.sending = True
                    self.exit_flag.clear()
                    self.send_thread = threading.Thread(target=self._send_loop)
                    self.send_thread.start()
                    print("[数据模式] 已启动")

    def stop(self):
        """停止发送"""
        with self.lock:
            if not self.sending:
                return

            self.exit_flag.set()
            self.sending = False
            if self.send_thread and self.send_thread.is_alive():
                self.send_thread.join(timeout=1)
            if self.ser and self.ser.is_open:
                self.ser.close()
                print("[数据模式] 串口已关闭")
            print("[数据模式] 已停止")

class USBHotManager:
    """USB热键管理器"""
    def __init__(self):
        self.keyboard_mode = KeyboardModeController()
        self.data_sender = DataSender()
        self.exit_flag = threading.Event()

    def start_keyboard_mode(self):
        """启动键盘模式"""
        self.data_sender.stop()
        self.keyboard_mode.start()

    def toggle_data_sender(self):
        """切换数据发送模式"""
        self.keyboard_mode.stop()
        self.data_sender.toggle()

    def stop(self):
        """停止所有模式"""
        self.exit_flag.set()
        self.keyboard_mode.stop()
        self.data_sender.stop()

    def start_main_loop(self):
        """主循环（在子线程运行）"""
        try:
            while not self.exit_flag.is_set():
                time.sleep(0.1)
        finally:
            self.stop()
            print("程序已退出")