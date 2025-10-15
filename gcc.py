import re
from datetime import datetime
import time
import os
import clr
import ctypes
import sys
from threading import Thread, Lock

dll_relative_path = r"LibreHardwareMonitorLib\LibreHardwareMonitorLib.dll"
dll_path = os.path.abspath(dll_relative_path)

if not os.path.exists(dll_path):
    raise FileNotFoundError(f"DLL file not found at {dll_path}")

# 将 DLL 目录添加到系统路径
sys.path.append(os.path.dirname(dll_path))

# 通过名称加载 DLL（不带扩展名）
clr.AddReference("LibreHardwareMonitorLib")

# 然后才能导入类
from LibreHardwareMonitor.Hardware import Computer, HardwareType, SensorType

# +++ 新增正则定义 +++
_MODEL_CLEAN_PATTERN = re.compile(r'[®™(R)(TM)]+')
_TEMP_KEYWORDS = re.compile(r'Core|Package|CPU|Tdie|Tctl', re.IGNORECASE)

# ---------- 全局硬件对象（延迟初始化） ----------
_cpu_computer = None
_gpu_computer = None
_hw_lock = Lock()
def _init_cpu_hardware():
    """确保在访问前初始化"""
    global _cpu_computer
    if _cpu_computer is None:
        with _hw_lock:
            _cpu_computer = Computer()
            _cpu_computer.IsCpuEnabled = True
            _cpu_computer.Open()  # 此操作耗时较长

def _init_gpu_hardware():
    """延迟初始化GPU监控硬件"""
    global _gpu_computer
    if _gpu_computer is not None:
        return

    with _hw_lock:
        if _gpu_computer is None:
            _gpu_computer = Computer()
            _gpu_computer.IsGpuEnabled = True
            _gpu_computer.Open()

# ================= CPU监控优化 =================
def get_cpu_info():
    """获取CPU信息（速度优化版）"""
    cpu_info = {
        "type": "Unknown",
        "temp": "N/A",
        "fan": "N/A",
        "freq": "N/A",
        "usage": "N/A"
    }
    _init_cpu_hardware()  # 确保使用时才初始化
    try:
        for hardware in _cpu_computer.Hardware:
            if hardware.HardwareType == HardwareType.Cpu:
                # 型号清理（正则优化）
                cpu_info["type"] = _MODEL_CLEAN_PATTERN.sub('', hardware.Name).strip()

                # 单次更新（实测足够获取数据）
                hardware.Update()

                # 快速扫描传感器
                load_found = False
                for sensor in hardware.Sensors:
                    # 温度检测（正则匹配优化）
                    if sensor.SensorType == SensorType.Temperature:
                        if _TEMP_KEYWORDS.search(sensor.Name):
                            cpu_info["temp"] = f"{sensor.Value:.1f}"

                    # 风扇检测（放宽匹配条件）
                    elif sensor.SensorType == SensorType.Fan:
                        cpu_info["fan"] = f"{sensor.Value:.0f}"

                    # 频率检测
                    elif sensor.SensorType == SensorType.Clock and "Core" in sensor.Name:
                        cpu_info["freq"] = f"{sensor.Value:.1f}"

                    # 使用率检测（优先捕获Total）
                    elif sensor.SensorType == SensorType.Load and not load_found:
                        if "Total" in sensor.Name or "Package" in sensor.Name:
                            cpu_info["usage"] = f"{sensor.Value:.1f}"
                            load_found = True
                break  # 找到CPU后立即退出循环
    except Exception as e:
        print(f"CPU监控严重错误: {str(e)}")
        return {"type": "Error", "temp": "N/A", "fan": "N/A", "freq": "N/A", "usage": "N/A"}

    return {k: v if v not in [None, "0.0", "0"] else "N/A" for k, v in cpu_info.items()}


# ================= GPU监控优化 =================
def get_gpu_info():
    """获取GPU信息（速度优化版）"""
    gpu_info = {
        "type": "Unknown",
        "temp": "N/A",
        "fan": "N/A",
        "freq": "N/A",
        "Usage": "N/A"
    }
    _init_gpu_hardware()
    try:
        for hardware in _gpu_computer.Hardware:
            if hardware.HardwareType in (HardwareType.GpuNvidia, HardwareType.GpuAmd, HardwareType.GpuIntel):
                # 型号清理
                gpu_info["type"] = _MODEL_CLEAN_PATTERN.sub('', hardware.Name).strip()
                hardware.Update()  # 单次更新

                # 快速扫描传感器
                usage_found = False
                for sensor in hardware.Sensors:
                    # 温度检测
                    if sensor.SensorType == SensorType.Temperature and "Core" in sensor.Name:
                        gpu_info["temp"] = f"{sensor.Value:.1f}"

                    # 风扇检测
                    elif sensor.SensorType == SensorType.Fan and ("GPU" in sensor.Name or "Fan" in sensor.Name):
                        gpu_info["fan"] = f"{sensor.Value:.0f}"

                    # 频率检测
                    elif sensor.SensorType == SensorType.Clock and "Core" in sensor.Name:
                        gpu_info["freq"] = f"{sensor.Value:.1f}"

                    # 使用率检测
                    elif sensor.SensorType == SensorType.Load and not usage_found:
                        # 扩展匹配逻辑
                        if any(kw in sensor.Name for kw in ["Core", "3D", "GPU"]):
                            gpu_info["Usage"] = f"{sensor.Value:.1f}"
                            usage_found = True
                break  # 找到GPU后立即退出循环
    except Exception as e:
        print(f"GPU监控异常: {str(e)}")

    return {k: v if v not in [None, "0.0", "0"] else "N/A" for k, v in gpu_info.items()}


# ================= 辅助函数 =================
def get_date_info():
    """获取日期信息（无优化必要）"""
    now = datetime.now()
    return {
        "year": now.year,
        "month": f"{now.month:02d}",
        "day": f"{now.day:02d}"
    }


# ================= 数据格式化 =================
def format_data():
    """并行获取数据（速度关键优化）"""
    results = {}

    def fetch_cpu():
        results['cpu'] = get_cpu_info()

    def fetch_gpu():
        results['gpu'] = get_gpu_info()

    # 启动并行线程
    t1 = Thread(target=fetch_cpu)
    t2 = Thread(target=fetch_gpu)
    t1.start();
    t2.start()
    t1.join();
    t2.join()

    # 同步获取时间数据
    date = get_date_info()

    # 格式化输出
    cpu = results['cpu']
    gpu = results['gpu']
    return (
        f"CPU:(type:\"{cpu['type']}\", temp:\"{cpu['temp']}\", "
        f"fan:\"{cpu['fan']}\", freq:\"{cpu['freq']}\", usage:\"{cpu['usage']}\");"
        f"GPU:(type:\"{gpu['type']}\", temp:\"{gpu['temp']}\", "
        f"fan:\"{gpu['fan']}\", freq:\"{gpu['freq']}\", Usage:\"{gpu['Usage']}\");"
        f"DATA:(year:\"{date['year']}\",month:\"{date['month']}\",day:\"{date['day']}\");"
    )


# ================= 主程序 =================
if __name__ == "__main__":
    try:
        if not ctypes.windll.shell32.IsUserAnAdmin():
            print("请以管理员权限运行此脚本！")
            sys.exit(1)

        # 测试输出
        print("优化版硬件监控（采集间隔3秒）")
        while True:
            start_time = time.time()
            data = format_data()
            print(f"\n{data}")
            print(f"本次采集耗时: {time.time() - start_time:.2f}秒")
            time.sleep(3)

    except KeyboardInterrupt:
        pass
    finally:
        # 确保释放硬件资源
        _cpu_computer.Close()
        _gpu_computer.Close()
        print("\n监控已安全退出")