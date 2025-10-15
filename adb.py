# 全局变量
# handlers.py
import subprocess
import re

file_log1 = r"/root/log.txt"
file_log2 = r"/root/loguser.txt"


def list_device_files(path, callback):
    """ADB文件列表获取函数（带ANSI转义处理）"""
    try:
        result = subprocess.run(
            ["adb", "shell", "ls", path],
            capture_output=True,
            text=True,
            encoding='utf-8'
        )

        if result.returncode == 0:
            # 使用正则表达式清理ANSI转义字符
            cleaned = re.sub(r'\x1B\[[0-9;]*[mK]', '', result.stdout)
            files = [f for f in cleaned.splitlines() if f]
            callback("\n".join(files))
        else:
            error = re.sub(r'\x1B\[[0-9;]*[mK]', '', result.stderr)
            callback(f"错误：{error.strip()}")
    except Exception as e:
        callback(f"执行出错：{str(e)}")


def restart_secondary_screen(info_callback):
    try:
        # 终止ADB服务
        kill_result = subprocess.run(
            ['adb', 'kill-server'],
            check=True,
            capture_output=True,
            text=True,
            encoding='utf-8'
        )

        # 启动ADB服务
        start_result = subprocess.run(
            ['adb', 'start-server'],
            check=True,
            capture_output=True,
            text=True,
            encoding='utf-8'
        )

        # 检查设备连接状态
        devices_result = subprocess.run(
            ['adb', 'devices'],
            check=True,
            capture_output=True,
            text=True,
            encoding='utf-8'
        )

        # 解析设备列表
        devices = []
        for line in devices_result.stdout.splitlines():
            if line.strip() and not line.startswith('List of devices attached'):
                parts = line.split()
                if len(parts) >= 2 and parts[1] == 'device':
                    devices.append(parts[0])

        if not devices:
            raise RuntimeError("ADB服务重启成功，但未检测到已连接的设备。")

        # 成功信息
        info = "ADB服务重启成功！\n"
        info += f"kill-server输出：{kill_result.stdout}\n"
        info += f"start-server输出：{start_result.stdout}\n"
        info_callback(info)

    except subprocess.CalledProcessError as e:
        error_msg = f"命令执行失败：{e.cmd}\n错误码：{e.returncode}\n错误信息：{e.stderr}"
        info_callback(error_msg)
    except FileNotFoundError:
        info_callback("错误：未找到adb命令，请确认ADB已安装并配置环境变量。")
    except RuntimeError as e:
        # 设备未连接的自定义错误
        info_callback(str(e))
    except Exception as e:
        info_callback(f"未知错误：{str(e)}")
def execute_adb_command(new_content, file_log1):
    # 将整个shell命令作为单个字符串传递
    full_command = f"echo '{new_content}' > {file_log1}"
    try:
        result = subprocess.run(
            ['adb', 'shell', full_command],
            capture_output=True,
            text=True,
            check=True,
            timeout=10  # 添加超时防止卡死
        )
        # 验证是否真正写入成功
        verification = read_file_content(file_log1)
        if new_content.strip() not in verification:
            raise subprocess.CalledProcessError(1, 'adb', "Content verification failed")
        return result.stdout
    except subprocess.CalledProcessError as e:
        error_msg = f"命令执行失败: {e.stderr}\n完整命令: adb shell {full_command}"
        print(error_msg)
        return None
    except Exception as e:
        print(f"未知错误: {str(e)}")
        return None

def adb_py(file_log2):
    # 构造命令列表
    command = ['adb', 'shell', 'python3',file_log2, 'init.py']
    try:
        result = subprocess.run( command, capture_output=True, text=True, check=True)
        return result.stdout
    except subprocess.CalledProcessError as e:
        print(f"错误: {e.stderr}")
        return None
def adb_command(file_path):
    # 构造命令列表
    command = ['adb', 'shell', 'chmod', '777', file_path]
    try:
        result = subprocess.run( command, capture_output=True, text=True, check=True)
        return result.stdout
    except subprocess.CalledProcessError as e:
        print(f"错误: {e.stderr}")
        return None




def adb_push(local_path, remote_path):
    try:
        subprocess.run(["adb", "push", local_path, remote_path], check=True, capture_output=True, text=True)
        print(f"文件已成功推送到远程设备: {remote_path}")
    except subprocess.CalledProcessError as e:
        print(f"文件推送失败: {e}")


def adb_pull(remote_path, local_path):
    try:
        subprocess.run(["adb", "pull", remote_path, local_path], check=True)
        print(f"文件已成功拉取到本地: {local_path}")
    except subprocess.CalledProcessError as e:
        print(f"文件拉取失败: {e}")
def read_file_content(remote_path):
    try:
        result = subprocess.run(
            ["adb", "shell", "cat", remote_path],
            capture_output=True,
            text=True,
            encoding="utf-8",
            check=True
        )
        return result.stdout
    except subprocess.CalledProcessError as e:
        return f"Error: {e.stderr}"

