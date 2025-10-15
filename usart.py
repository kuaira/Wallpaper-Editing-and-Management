import keyboard

pressed_keys = set()

def on_key_event(event):
    global pressed_keys
    if event.event_type == keyboard.KEY_DOWN:
        if event.name not in pressed_keys:
            pressed_keys.add(event.name)
            update_combo()
    elif event.event_type == keyboard.KEY_UP:
        if event.name in pressed_keys:
            pressed_keys.remove(event.name)
            update_combo()

def update_combo():
    if pressed_keys:
        combo = "+".join(sorted(pressed_keys))
        print(f" {combo}")

def start_listening():
    """供外部调用的启动函数"""
    keyboard.hook(on_key_event)
    print("键盘监听已启动（按ESC退出）...")
    keyboard.wait("esc")  # 阻塞直到按下ESC
    keyboard.unhook_all()
    print("键盘监听已停止")

if __name__ == "__main__":
    start_listening()  # 直接运行时的入口