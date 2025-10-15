# coding: utf-8
import json
import time
import socket
from threading import Timer, Lock
from typing import List

# 假设这些是来自 HardwareMonitor 库的必要组件
class SensorType:
    Voltage = 0
    Current = 1
    Clock = 2
    Load = 3
    Temperature = 4
    Fan = 5
    Level = 6
    Power = 7
    Frequency = 8

class ISensor:
    pass  # 实际实现应来自 HardwareMonitor 库

class IHardware:
    pass  # 实际实现应来自 HardwareMonitor 库

class IComputer:
    pass  # 实际实现应来自 HardwareMonitor 库

def OpenComputer(*args, **kwargs):
    return IComputer()  # 返回实际计算机对象

def GroupSensorsByType(sensors):
    return []  # 实际实现应来自 HardwareMonitor 库

HardwareTypeString = {}
SensorTypeString = {}
SensorValueToString = lambda x, y: str(x)

# ------------------------------------------------------------------------------
SensorTypeStringPlurals = {
    SensorType.Voltage: "Voltages",
    SensorType.Current: "Currents",
    SensorType.Clock: "Clocks",
    SensorType.Load: "Loads",
    SensorType.Temperature: "Temperatures",
    SensorType.Fan: "Fans",
    SensorType.Level: "Levels",
    SensorType.Power: "Powers",
    SensorType.Frequency: "Frequencies",
}

# ------------------------------------------------------------------------------
class NodeFormatter():
    _counter = 0
    def getId(self):
        node_id = self._counter
        self._counter += 1
        return node_id

    def _makeNode(self, Text, Min="", Value="", Max="", ImageURL="", **kwargs):
        return dict(id=self.getId(), Text=Text, Min=Min, Value=Value, Max=Max,
                    ImageURL=ImageURL, Children=[], **kwargs)

    def makeSensorGroupNode(self, sensors: List[ISensor]):
        sensor_type = sensors[0].SensorType
        type_str    = SensorTypeString[sensor_type]
        def makeSensorNode(sensor: ISensor):
            min_str = SensorValueToString(sensor.Min,   sensor_type)
            val_str = SensorValueToString(sensor.Value, sensor_type)
            max_str = SensorValueToString(sensor.Max,   sensor_type)
            return self._makeNode(sensor.Name, Min=min_str, Value=val_str, Max=max_str, Type=type_str,
                                  SensorId=sensor.Identifier.ToString())

        group_node = self._makeNode(SensorTypeStringPlurals.get(sensor_type, type_str))
        group_node["Children"].extend(map(makeSensorNode, sensors))
        return group_node

    def makeHardwareNode(self, hardware: IHardware):
        sensors_grouped = GroupSensorsByType(hardware.Sensors)
        hardware_type   = HardwareTypeString[hardware.HardwareType]
        hardware_node   = self._makeNode(hardware.Name, Type=hardware_type)
        hardware_node["Children"].extend(map(self.makeSensorGroupNode, sensors_grouped))
        hardware_node["Children"].extend(map(self.makeHardwareNode, hardware.SubHardware))
        return hardware_node

    def buildNodeTree(self, computer: IComputer):
        self._counter = 0
        root_node = self._makeNode("Sensor")
        computer_node = self._makeNode(socket.gethostname())

        root_node["Children"].append(computer_node)
        computer_node["Children"].extend(map(self.makeHardwareNode, computer.Hardware))
        return root_node

# ------------------------------------------------------------------------------
class IndefiniteTimer(Timer):
    def start(self):
        self.daemon = True
        super().start()
        return self

    def run(self):
        delay = self.interval
        while not self.finished.wait(delay):
            start_time = time.perf_counter()
            self.function(*self.args, **self.kwargs)
            delay = max(0, self.interval - (time.perf_counter() - start_time))

# ------------------------------------------------------------------------------
class SensorApp():
    def __init__(self, interval=1.0):
        self.interval = interval
        self.mutex    = Lock()
        self.computer = OpenComputer(all=True, time_window=interval)
        self.timer    = IndefiniteTimer(interval, self.update).start()

    def update(self):
        with self.mutex:
            self.computer.Update()

    def getSensors(self):
        with self.mutex:
            return NodeFormatter().buildNodeTree(self.computer)

    def close(self):
        self.timer.cancel()

def print_filtered_sensors(data):
    """增强版传感器匹配逻辑"""
    target_sensors = [
        # (传感器关键词, 类型, 显示名称, 单位, 转换系数)
        ("CPU Total", "Load", "CPU总负载", "%", 1),
        ("Core Average", "Temperature", "CPU平均温度", "°C", 1),
        ("GPU Core", "Temperature", "GPU温度", "°C", 1),
        ("GPU Total", "Load", "GPU负载", "%", 1),
        ("Core", "Clock", "CPU核心速度", "MHz", 1),
        ("Memory", "Load", "内存使用率", "%", 1),
        ("WiFi", "Load", "WiFi强度", "%", 1),
        ("Network Utilization", "Load", "网络利用率", "%", 1),
        ("Upload Speed", "Throughput", "上传速度", "MB/s", 1),
        ("Download Speed", "Throughput", "下载速度", "MB/s", 1),
        ("GPU Core", "Clock", "GPU频率", "MHz", 1),
        ("Memory", "Data", "内存占用", "GB", 1 / 1024)
    ]

    results = []
    error_log = []

    def extract_value(raw_value, unit, factor):
        try:
            clean_str = ''.join([c for c in str(raw_value) if c.isdigit() or c in ('.', '-')]).strip()
            if not clean_str:
                return None
            base_value = float(clean_str)
            if "Mbps" in str(raw_value):
                return base_value / 8
            elif "KB/s" in str(raw_value):
                return base_value / 1024
            return base_value * factor
        except Exception as e:
            error_log.append(f"数值解析失败: {raw_value} | 错误: {str(e)}")
            return None

    def sensor_matcher(node):
        if 'SensorId' in node:
            for keyword, sensor_type, display_name, unit, factor in target_sensors:
                if keyword in node['Text'] and node['Type'] == sensor_type:
                    value = extract_value(node['Value'], unit, factor)
                    if value is None:
                        continue

                    valid = True
                    if sensor_type == "Temperature":
                        valid = 0 <= value <= 150
                    elif sensor_type == "Load":
                        valid = 0 <= value <= 100

                    if not valid:
                        error_log.append(f"异常值: {display_name} {value}{unit}")
                        continue

                    formatted_value = f"{int(value)}" if value >= 100 else f"{value:.1f}"
                    return f"{display_name:20} | {formatted_value:>6}{unit}"
        return None

    def traverse(node):
        if res := sensor_matcher(node):
            results.append(res)
        for child in node.get('Children', []):
            traverse(child)

    traverse(data)

    print("\033c", end="")
    print(f"{'监控指标':20} | {'当前值':>10}")
    print("-" * 35)

    categories = {
        "CPU": [],
        "GPU": [],
        "内存": [],
        "网络": []
    }

    for item in results:
        if "CPU" in item:
            categories["CPU"].append(item)
        elif "GPU" in item:
            categories["GPU"].append(item)
        elif "内存" in item:
            categories["内存"].append(item)
        else:
            categories["网络"].append(item)

    for category in categories.values():
        if category:
            print("\n".join(sorted(list(set(category)))))
            print("-" * 35)

    if error_log:
        print("\n异常检测：")
        print("\n".join(error_log[:3]))

def main():
    print(f"初始化硬件监控...")
    app = SensorApp(interval=2)

    try:
        while True:
            data = app.getSensors()
            print_filtered_sensors(data)
            time.sleep(2)
    except KeyboardInterrupt:
        app.close()
        print("监控已停止")

if __name__ == "__main__":
    main()