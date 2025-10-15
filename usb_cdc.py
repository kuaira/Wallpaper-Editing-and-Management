import time

import serial
import serial.tools.list_ports

from gcc import format_data

# 设备的VID和PID
DEVICE_VID = 0x1A86  # 替换为你的设备的VID
DEVICE_PID = 0x5722  # 替换为你的设备的PID

def find_device_port(vid, pid):
    """
    通过VID和PID查找设备的端口号
    """
    ports = serial.tools.list_ports.comports()
    for port in ports:
        if port.vid == vid and port.pid == pid:
            return port.device
    return None

# 查找设备
port = find_device_port(DEVICE_VID, DEVICE_PID)
if port:
    print(f"找到设备: {port}")
else:
    print("未找到匹配的设备。")
    exit(1)



try:
    ser = serial.Serial(
        port=port,
        baudrate=57600,  # 确保波特率与 CH554 一致
        bytesize=serial.EIGHTBITS,  # 数据位
        parity=serial.PARITY_NONE,  # 校验位
        stopbits=serial.STOPBITS_ONE,  # 停止位
        timeout=1
    )
    print(f"已连接到设备: {port}")


    while True:    # 发送数据
        data=format_data()
        data_to_send = f"{{{data}}}\n"
            # 发送数据
        ser.write(data_to_send.encode('utf-8'))
        print(data_to_send)
        time.sleep(3)


finally:
    if 'ser' in locals() and ser.is_open:
        ser.close()
        print("串口已关闭")