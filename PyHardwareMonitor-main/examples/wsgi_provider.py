# coding: utf-8
import os

import requests
import json
import time
import socket
from threading import Timer, Lock
from typing import List
from wsgiref import simple_server
from HardwareMonitor.Util import OpenComputer, HardwareTypeString, SensorTypeString, SensorValueToString, GroupSensorsByType
from HardwareMonitor.Hardware import SensorType, IComputer, IHardware, ISensor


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
    def __init__(self, port=8085, interval=1.0):
        self.interval = interval
        self.mutex    = Lock()
        self.computer = OpenComputer(all=True, time_window=interval)
        self.timer    = IndefiniteTimer(interval, self.update).start()
        self.http     = simple_server.make_server('', port, self.handler)

    @property
    def port(self):
        return self.http.server_port

    def update(self):
        with self.mutex:
            self.computer.Update()

    def getSensors(self):
        with self.mutex:
            return NodeFormatter().buildNodeTree(self.computer)

    def serve(self):
        self.http.serve_forever()

    def close(self):
        self.timer.cancel()
        self.http.shutdown()

    def handler(self, environ, respond):
        if environ['PATH_INFO'].lower() == "/data.json":
            json_str = json.dumps(self.getSensors(), ensure_ascii=False)
            respond('200 OK', [('Content-Type', 'application/json')])
            return [json_str.encode("utf-8")]
        else:
            respond('404 Not Found', [('Content-Type', 'application/json')])
            return [b'not found']


def collect_filtered_sensors(data):
    """收集传感器数据并返回字典及错误日志"""
    target_sensors = [
        ("CPU Total", "Load", "CPU总负载", "%", 1, "CPU"),
        ("Core Average", "Temperature", "CPU平均温度", "°C", 1, "CPU"),
        ("GPU Core", "Temperature", "GPU温度", "°C", 1, "GPU"),
        ("GPU Total", "Load", "GPU负载", "%", 1, "GPU"),
        ("Core", "Clock", "CPU核心速度", "MHz", 1, "CPU"),
        ("Memory", "Load", "内存使用率", "%", 1, "内存"),
        ("WiFi", "Load", "WiFi强度", "%", 1, "网络"),
        ("Network Utilization", "Load", "网络利用率", "%", 1, "网络"),
        ("Upload Speed", "Throughput", "上传速度", "MB/s", 1, "网络"),
        ("Download Speed", "Throughput", "下载速度", "MB/s", 1, "网络"),
        ("GPU Core", "Clock", "GPU频率", "MHz", 1, "GPU"),
        ("Memory", "Data", "内存占用", "GB", 1 / 1024, "内存")
    ]

    sensor_dict = {}
    error_log = []

    def convert_value(value, factor):
        try:
            return float(value) * factor
        except:
            return value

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
            for keyword, sensor_type, display_name, unit, factor, category in target_sensors:
                if keyword in node['Text'] and node['Type'] == sensor_type:
                    raw_value = node.get('Value', '')
                    value = extract_value(raw_value, unit, factor)
                    if value is None:
                        continue
                    if sensor_type == "Temperature" and not (0 <= value <= 150):
                        error_log.append(f"异常温度值: {display_name} {value}{unit}")
                        continue
                    elif sensor_type == "Load" and not (0 <= value <= 100):
                        error_log.append(f"异常负载值: {display_name} {value}{unit}")
                        continue
                    formatted_value = f"{int(value)}" if value >= 100 else f"{value:.1f}"
                    return (display_name, f"{formatted_value}{unit}")
        return None

    def traverse(node):
        res = sensor_matcher(node)
        if res:
            name, value = res
            sensor_dict[name] = value
        for child in node.get('Children', []):
            traverse(child)

    traverse(data)
    return sensor_dict, error_log


def print_and_save_sensors(data):
    """打印并保存传感器数据"""
    sensor_data, error_log = collect_filtered_sensors(data)

    # 控制台打印
    print("\033c", end="")
    print(f"{'监控指标':20} | {'当前值':>10}")
    print("-" * 35)

    categories = {
        "CPU": [],
        "GPU": [],
        "内存": [],
        "网络": []
    }

    for name, value in sensor_data.items():
        if "CPU" in name:
            categories["CPU"].append(f"{name:20} | {value:>6}")
        elif "GPU" in name:
            categories["GPU"].append(f"{name:20} | {value:>6}")
        elif "内存" in name:
            categories["内存"].append(f"{name:20} | {value:>6}")
        else:
            categories["网络"].append(f"{name:20} | {value:>6}")

    for cat in ["CPU", "GPU", "内存", "网络"]:
        if categories[cat]:
            print("\n".join(sorted(categories[cat])))
            print("-" * 35)

    if error_log:
        print("\n异常检测：")
        print("\n".join(error_log[:3]))

    # 写入到txt文件
    with open('sensors.txt', 'w', encoding='utf-8') as f:
        json.dump(sensor_data, f, ensure_ascii=False, indent=4, sort_keys=True)


def main():
    print(f"初始化硬件监控...")
    app = SensorApp(interval=2)
    print(f"文件将保存至：{os.path.abspath('sensors.txt')}")
    try:
        for _ in range(3):
            data = app.getSensors()
            if any(n['Text'] == socket.gethostname() for n in data['Children']):
                break
            time.sleep(1)
        else:
            raise RuntimeError("硬件初始化失败")

        print_and_save_sensors(data)

    except Exception as e:
        print(f"错误: {str(e)}")
    finally:
        app.close()


if __name__ == "__main__":
    main()