# 矩阵星球硬件监控副屏工具  
*Matrix Planet Hardware Monitor Side-Panel*

![Python](https://img.shields.io/badge/Python-3.12+-blue.svg)
![License](https://img.shields.io/badge/License-MIT-green.svg)
![Platform](https://img.shields.io/badge/Platform-Windows-blue.svg)

---

## 功能
- 实时采集 CPU / GPU 温度、频率、占用率  
- 通过串口/USB-CDC 把数据推送到副屏（ESP32/CH554）  
- 支持主题切换、GIF 动图、文字叠加  
- 支持键盘模式（按键组合发送）  
- 系统托盘常驻，一键最小化

---
---

##  快速开始
### 安装依赖
```bash
git clone https://github.com/kuaira/Wallpaper-Editing-and-Management.git
cd Wallpaper-Editing-and-Management
pip install -r requirements.txt

```连接副屏
插入 USB-C 数据线（CH554/ESP32）
设备管理器出现 USB-SERIAL CH340 端口即可

3.3 运行程序(管理员身份运行)
```bash
python main.py
```

---
## 打包 EXE（可选）
```bash
pip install pyinstaller
pyinstaller -F main.py
```
输出在 dist/main.exe 文件中

## 目录结构
```
MatrixHardwareMonitor/
├── equipment/               # 副屏通信模块
├── gcc.py                   # 硬件监控核心
├── weight/                  # 自定义控件
├── image/                   # 图标、GIF、主题
├── LibreHardwareMonitorLib.dll  # MIT 协议
├── LICENSE                  # MIT
├── README.md
└── requirements.txt
```

## 开源组件
| 名称 | 开源协议 | 链接 |
|--------|----------|------|
|LibreHardwareMonitorLib | MIT | https://github.com/LibreHardwareMonitor/LibreHardwareMonitor |

## 致谢
感谢 [LibreHardwareMonitor] 提供的硬件监控库。
