import lvgl as lv
from lv_utils import driver
from pynes import NES
import time

# 初始化LVGL和驱动
driver.init()
scr = lv.scr_act()

# 创建画布
W, H = 256, 240
canvas = lv.canvas(scr)
canvas.set_size(W, H)
canvas_buffer = bytearray(W * H * 2)
canvas.set_buffer(canvas_buffer, W, H, lv.COLOR_FORMAT.RGB565)

# 加载NES模拟器
nes = NES()
with open("game.nes", "rb") as f:
    nes.load_rom(f.read())

# 按键映射
keyboard = driver.indev_create(lv.INDEV_TYPE.KEYPAD)
key_map = {lv.KEY.LEFT: 'LEFT', lv.KEY.RIGHT: 'RIGHT', ord('a'): 'A'}

def keyboard_cb(evt):
    code = evt.get_key()
    if code in key_map:
        nes.set_button(key_map[code], evt.get_state() == lv.KEY_STATE.PRESSED)

keyboard.add_event_cb(keyboard_cb, lv.EVENT.KEY, None)

# 主循环
def update_frame(timer):
    nes.run_frame()
    frame = nes.get_frame()
    for i in range(W * H):
        canvas.set_pixel(i % W, i // W, lv.color_hex(frame[i]))
    lv.refr_now()

lv.timer_create(update_frame, 20, None)  # 50FPS

while True:
    lv.tick_inc(5)
    lv.task_handler()
    time.sleep(0.01)