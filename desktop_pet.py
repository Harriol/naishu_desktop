# -*- coding: utf-8 -*-
"""
奶鼠桌面宠物 v3 - 多帧逐帧动画
使用 AI 生成的多姿态图片，实现真正的肢体运动
"""
import tkinter as tk
from tkinter import font as tkfont
from PIL import Image, ImageTk
import random
import os
import sys
import math
import time

# ============ 资源路径 ============
def resource_path(relative_path):
    if hasattr(sys, '_MEIPASS'):
        base_path = sys._MEIPASS
    else:
        base_path = os.path.dirname(os.path.abspath(__file__))
    return os.path.join(base_path, relative_path)

FRAMES_DIR = resource_path("assets/frames")

# ============ 对话库 ============
CHAT_LINES = [
    "在干嘛呀？", "今天也要开心哦~", "陪我玩嘛！", "我好无聊呀",
    "你工作好认真", "要不要休息一下？", "我喜欢你！", "嘿嘿嘿",
    "肚子饿了...", "想睡觉了zzz", "今天天气真好", "你是最棒的！",
    "摸摸头~", "一起加油吧！", "不要太累哦", "我在这儿呢",
    "看我看我！", "蹦蹦跳跳真开心", "你笑起来真好看", "需要我帮忙吗？",
    "哼！不理你了", "才没有想你呢", "抱抱~", "你身上好暖和",
    "哈喽哈喽！", "今天也要元气满满！", "嘿嘿，被你发现了",
]
EAT_LINES = ["好好吃！", "还要还要！", "吧唧吧唧~", "谢谢投喂！", "真美味呀~", "幸福！"]
SLEEP_LINES = ["晚安...zzz", "好困呀...", "让我睡一会儿", "呼~呼~", "做个好梦~"]
WALK_LINES = ["散步去咯~", "走走走！", "今天也要运动", "我来啦！", "探险去！"]
PAT_LINES = ["好舒服~", "再摸摸！", "嘿嘿~", "最喜欢你了", "呼噜呼噜~", "不要停~"]
FOLLOW_LINES = ["我跟着你！", "别走那么快嘛", "等等我呀~", "你去哪我去哪", "黏着你！"]

# ============ 缓动函数 ============
def ease_out(t):
    return 1 - (1 - t) ** 3

def ease_in_out(t):
    return t * t * (3 - 2 * t)

# ============ 主程序 ============
class NaiShuPet:
    def __init__(self):
        self.root = tk.Tk()
        self.root.title("奶鼠桌宠")

        # 透明窗口（用极深灰做透明色，避免和图片颜色混合产生色边）
        self.TRANSPARENT = "#010101"
        self.root.overrideredirect(True)
        self.root.wm_attributes("-topmost", True)
        self.root.config(bg=self.TRANSPARENT)
        self.root.wm_attributes("-transparentcolor", self.TRANSPARENT)

        # ---- 加载所有帧 ----
        self.frame_names = ["idle", "wave", "jump", "sleep", "cheer", "walk1", "walk2"]
        self.frames_raw = {}
        for name in self.frame_names:
            path = os.path.join(FRAMES_DIR, f"{name}.png")
            if os.path.exists(path):
                self.frames_raw[name] = Image.open(path).convert("RGBA")
                print(f"加载帧 {name}: {self.frames_raw[name].size}")
            else:
                print(f"警告: 找不到帧 {name}")

        # 以 idle 帧为基准
        self.base_img = self.frames_raw["idle"]
        self.base_w, self.base_h = self.base_img.size

        # 缩放
        self.scale = 0.20
        self.min_scale = 0.12
        self.max_scale = 0.8
        self._precompute_frames()

        # 初始位置
        sw = self.root.winfo_screenwidth()
        sh = self.root.winfo_screenheight()
        self.x = sw - self.canvas_w - 50
        self.y = sh - self.canvas_h - 80
        self.root.geometry(f"+{int(self.x)}+{int(self.y)}")

        # 显示标签
        self.current_frame_name = "idle"
        self.label = tk.Label(
            self.root, image=self.frames_tk["idle"], bg=self.TRANSPARENT,
            bd=0, highlightthickness=0, cursor="hand2"
        )
        self.label.pack()

        # ---- 状态 ----
        self.is_dragging = False
        self.drag_start_x = 0
        self.drag_start_y = 0
        self.win_start_x = 0
        self.win_start_y = 0
        self.drag_distance = 0
        self.drag_anim_tick = 0

        self.is_walking = False
        self.walk_direction = 1
        self.walk_speed = 2.5
        self.walk_tick = 0
        self.is_sleeping = False
        self.is_following = False
        self.follow_speed = 4
        self.is_topmost = True

        self.anim_busy = False
        self.anim_token = 0
        self.last_interaction = -1

        self.bubble_window = None
        self.bubble_after_id = None

        # 呼吸动画
        self.breath_tick = 0

        # ---- 事件 ----
        self.label.bind("<ButtonPress-1>", self.on_press)
        self.label.bind("<B1-Motion>", self.on_drag)
        self.label.bind("<ButtonRelease-1>", self.on_release)
        self.label.bind("<MouseWheel>", self.on_wheel)
        self.label.bind("<Button-4>", lambda e: self._zoom(0.05))
        self.label.bind("<Button-5>", lambda e: self._zoom(-0.05))
        self.label.bind("<Button-3>", self.show_menu)

        # ---- 右键菜单 ----
        self.menu = tk.Menu(self.root, tearoff=0)
        self.menu.add_command(label="陪我聊聊天", command=self.action_chat)
        self.menu.add_command(label="摸摸头", command=self.action_pat)
        self.menu.add_command(label="喂吃的", command=self.action_feed)
        self.menu.add_separator()
        self.menu.add_command(label="让她走路", command=self.toggle_walk)
        self.menu.add_command(label="让她睡觉", command=self.toggle_sleep)
        self.menu.add_command(label="跟随鼠标", command=self.toggle_follow)
        self.menu.add_separator()
        self.menu.add_command(label="调大一点", command=lambda: self._zoom(0.05))
        self.menu.add_command(label="调小一点", command=lambda: self._zoom(-0.05))
        self.menu.add_command(label="置顶开关", command=self.toggle_topmost)
        self.menu.add_separator()
        self.menu.add_command(label="退出程序", command=self.quit_app)

        # ---- 启动循环 ----
        self.root.after(100, self._breath_loop)
        self.root.after(80, self._walk_loop)
        self.root.after(50, self._follow_loop)
        self.say("你好呀！我是奶鼠~", 2500)

    # ============ 帧预计算 ============
    def _precompute_frames(self):
        """预计算所有帧的缩放版本，统一画布大小，底部居中对齐。"""
        target_h = int(self.base_h * self.scale)
        # 计算所有帧缩放后的尺寸，找最大宽度
        max_w = 0
        sized = {}
        for name, img in self.frames_raw.items():
            w, h = img.size
            new_h = target_h
            new_w = int(w * (target_h / h))
            sized[name] = (new_w, new_h)
            if new_w > max_w:
                max_w = new_w

        self.canvas_w = max_w
        self.canvas_h = target_h

        # 每帧粘贴到统一画布，底部居中
        self.frames_tk = {}
        for name, img in self.frames_raw.items():
            new_w, new_h = sized[name]
            resized = img.resize((new_w, new_h), Image.LANCZOS)
            canvas = Image.new("RGBA", (self.canvas_w, self.canvas_h), (0, 0, 0, 0))
            px = (self.canvas_w - new_w) // 2
            py = self.canvas_h - new_h  # 底部对齐
            canvas.paste(resized, (px, py), resized)
            self.frames_tk[name] = ImageTk.PhotoImage(canvas)

    def _show_frame(self, name):
        """切换显示帧。"""
        if name in self.frames_tk and name != self.current_frame_name:
            self.label.config(image=self.frames_tk[name])
            self.current_frame_name = name

    # ============ 缩放 ============
    def _zoom(self, delta):
        if self.anim_busy:
            return
        new_scale = max(self.min_scale, min(self.max_scale, self.scale + delta))
        if new_scale == self.scale:
            return
        old_h = self.canvas_h
        self.scale = new_scale
        self._precompute_frames()
        self.label.config(image=self.frames_tk[self.current_frame_name])
        self.y += (old_h - self.canvas_h)
        self._move_window()

    def on_wheel(self, event):
        self._zoom(0.04 if event.delta > 0 else -0.04)

    # ============ 窗口移动 ============
    def _move_window(self):
        self.root.geometry(f"+{int(self.x)}+{int(self.y)}")

    # ============ 鼠标拖动 ============
    def on_press(self, event):
        self.is_dragging = True
        self.drag_start_x = event.x_root
        self.drag_start_y = event.y_root
        self.win_start_x = self.x
        self.win_start_y = self.y
        self.drag_distance = 0
        self.drag_anim_tick = 0
        self.is_walking = False
        self.is_following = False

    def on_drag(self, event):
        if not self.is_dragging:
            return
        dx = event.x_root - self.drag_start_x
        dy = event.y_root - self.drag_start_y
        self.drag_distance = abs(dx) + abs(dy)
        self.x = self.win_start_x + dx
        self.y = self.win_start_y + dy
        self._move_window()
        # 拖动时切换走路帧，模拟跑步
        if self.drag_distance > 5 and not self.anim_busy:
            self.drag_anim_tick += 1
            if self.drag_anim_tick % 6 < 3:
                self._show_frame("walk1")
            else:
                self._show_frame("walk2")

    def on_release(self, event):
        self.is_dragging = False
        if not self.anim_busy and not self.is_sleeping and not self.is_walking:
            self._show_frame("idle")
        if self.drag_distance < 8:
            self._trigger_interaction()

    # ============ 互动动画（轮流触发） ============
    def _trigger_interaction(self):
        if self.anim_busy:
            return
        anims = [self._anim_wave, self._anim_jump, self._anim_cheer]
        idx = random.randint(0, len(anims) - 1)
        while idx == self.last_interaction and len(anims) > 1:
            idx = random.randint(0, len(anims) - 1)
        self.last_interaction = idx
        anims[idx]()
        if random.random() < 0.75:
            self.say(random.choice(CHAT_LINES), 2000)

    def _anim_token_new(self):
        self.anim_token += 1
        return self.anim_token

    def _anim_wave(self):
        """挥手动画：idle → wave → idle"""
        self.anim_busy = True
        token = self._anim_token_new()
        orig_y = self.y
        frames_seq = [
            ("idle", 150, 0),
            ("wave", 500, -8),
            ("wave", 150, -4),
            ("idle", 200, 0),
        ]
        def play(i):
            if self.anim_token != token:
                return
            if i >= len(frames_seq):
                self.y = orig_y
                self._show_frame("idle")
                self._move_window()
                self.anim_busy = False
                return
            fname, delay, yoff = frames_seq[i]
            self._show_frame(fname)
            self.y = orig_y + yoff
            self._move_window()
            self.root.after(delay, lambda: play(i + 1))
        play(0)

    def _anim_jump(self):
        """跳跃动画：idle → jump帧腾空 → idle"""
        self.anim_busy = True
        token = self._anim_token_new()
        orig_y = self.y
        total = 20
        jump_h = 80

        def frame(i):
            if self.anim_token != token:
                return
            t = i / total
            if t < 0.15:
                # 预备
                self._show_frame("idle")
                self.y = orig_y
            elif t < 0.75:
                # 空中：jump帧 + 抛物线
                p = (t - 0.15) / 0.60
                if p < 0.5:
                    jt = ease_out(p * 2)
                else:
                    jt = 1 - ease_in_out((p - 0.5) * 2)
                self._show_frame("jump")
                self.y = orig_y - jump_h * jt
            else:
                # 落地恢复
                self._show_frame("idle")
                self.y = orig_y
            self._move_window()
            if i < total:
                self.root.after(28, lambda: frame(i + 1))
            else:
                self.y = orig_y
                self._show_frame("idle")
                self._move_window()
                self.anim_busy = False
        frame(0)

    def _anim_cheer(self):
        """欢呼动画：idle → cheer → idle，配合小跳跃"""
        self.anim_busy = True
        token = self._anim_token_new()
        orig_y = self.y
        frames_seq = [
            ("idle", 100, 0),
            ("cheer", 200, -20),
            ("cheer", 150, -10),
            ("cheer", 200, -25),
            ("idle", 200, 0),
        ]
        def play(i):
            if self.anim_token != token:
                return
            if i >= len(frames_seq):
                self.y = orig_y
                self._show_frame("idle")
                self._move_window()
                self.anim_busy = False
                return
            fname, delay, yoff = frames_seq[i]
            self._show_frame(fname)
            self.y = orig_y + yoff
            self._move_window()
            self.root.after(delay, lambda: play(i + 1))
        play(0)

    # ============ 对话气泡 ============
    def say(self, text, duration=2500):
        if self.bubble_window is not None:
            try:
                self.bubble_window.destroy()
            except Exception:
                pass
            self.bubble_window = None
        if self.bubble_after_id is not None:
            try:
                self.root.after_cancel(self.bubble_after_id)
            except Exception:
                pass
            self.bubble_after_id = None

        bubble = tk.Toplevel(self.root)
        bubble.overrideredirect(True)
        bubble.wm_attributes("-topmost", True)
        bg_color = "#FFF9E6"
        bubble.config(bg=bg_color)

        fnt = tkfont.Font(family="Microsoft YaHei", size=11)
        text_w = fnt.measure(text)
        pad_x = 18
        pad_y = 10
        bw = text_w + pad_x * 2
        bh = fnt.metrics("linespace") + pad_y * 2

        bx = self.x + self.canvas_w // 2 - bw // 2
        by = self.y - bh - 14
        sw = self.root.winfo_screenwidth()
        sh = self.root.winfo_screenheight()
        bx = max(5, min(bx, sw - bw - 5))
        if by < 5:
            by = self.y + self.canvas_h + 14
        by = max(5, min(by, sh - bh - 5))

        bubble.geometry(f"{bw}x{bh}+{int(bx)}+{int(by)}")

        border = tk.Frame(bubble, bg="#FFD180", bd=0)
        border.pack(fill="both", expand=True, padx=1, pady=1)
        inner = tk.Frame(border, bg=bg_color, bd=0)
        inner.pack(fill="both", expand=True, padx=1, pady=1)
        tk.Label(inner, text=text, font=fnt, bg=bg_color,
                fg="#6D4C41", bd=0, padx=pad_x, pady=pad_y).pack()

        self.bubble_window = bubble

        def close_bubble():
            if self.bubble_window is not None:
                try:
                    self.bubble_window.destroy()
                except Exception:
                    pass
                self.bubble_window = None
        self.bubble_after_id = self.root.after(duration, close_bubble)

    # ============ 右键菜单动作 ============
    def action_chat(self):
        self.say(random.choice(CHAT_LINES), 3000)

    def action_pat(self):
        if self.anim_busy:
            return
        # 摸摸头：欢呼 + 开心跳跃
        self._anim_cheer()
        self.say(random.choice(PAT_LINES), 2500)

    def action_feed(self):
        if self.anim_busy:
            return
        self._anim_jump()
        self.say(random.choice(EAT_LINES), 2500)

    def toggle_walk(self):
        if self.is_sleeping:
            self.is_sleeping = False
            self._show_frame("idle")
        self.is_walking = not self.is_walking
        self.walk_tick = 0
        if self.is_walking:
            self.is_following = False
            self.say(random.choice(WALK_LINES), 2000)
        elif not self.anim_busy:
            self._show_frame("idle")

    def toggle_sleep(self):
        self.is_sleeping = not self.is_sleeping
        if self.is_sleeping:
            self.is_walking = False
            self.is_following = False
            self._show_frame("sleep")
            self.say(random.choice(SLEEP_LINES), 2500)
        elif not self.anim_busy:
            self._show_frame("idle")

    def toggle_follow(self):
        if self.is_sleeping:
            self.is_sleeping = False
            self._show_frame("idle")
        self.is_following = not self.is_following
        self.walk_tick = 0
        if self.is_following:
            self.is_walking = False
            self.say(random.choice(FOLLOW_LINES), 2000)
        elif not self.anim_busy:
            self._show_frame("idle")

    def toggle_topmost(self):
        self.is_topmost = not self.is_topmost
        self.root.wm_attributes("-topmost", self.is_topmost)

    def show_menu(self, event):
        try:
            self.menu.tk_popup(event.x_root, event.y_root)
        finally:
            self.menu.grab_release()

    def quit_app(self):
        if self.bubble_window:
            try:
                self.bubble_window.destroy()
            except Exception:
                pass
        self.root.destroy()

    # ============ 循环：呼吸 ============
    def _breath_loop(self):
        """空闲和睡觉时轻微呼吸（通过 y 轴微移模拟）"""
        if not self.anim_busy and not self.is_dragging:
            if self.is_sleeping:
                self.breath_tick += 0.05
                yoff = math.sin(self.breath_tick) * 2
                self._show_frame("sleep")
            elif not self.is_walking and not self.is_following:
                self.breath_tick += 0.08
                yoff = math.sin(self.breath_tick) * 1.5
                self._show_frame("idle")
            else:
                yoff = 0
            # 呼吸效果通过微调 y 实现（不重建图片，性能好）
            # 这里不实际移动，避免累积误差，仅切换帧
        self.root.after(120, self._breath_loop)

    # ============ 循环：走路 ============
    def _walk_loop(self):
        if (self.is_walking or self.is_following) and not self.is_dragging and not self.anim_busy:
            sw = self.root.winfo_screenwidth()
            if self.is_walking:
                self.x += self.walk_speed * self.walk_direction
                if self.x + self.canvas_w > sw - 10:
                    self.walk_direction = -1
                elif self.x < 10:
                    self.walk_direction = 1

            # 走路帧交替 + 上下颠簸
            self.walk_tick += 1
            if self.walk_tick % 8 < 4:
                self._show_frame("walk1")
                yoff = -2
            else:
                self._show_frame("walk2")
                yoff = 0
            # 轻微颠簸
            self._move_window()
        self.root.after(60, self._walk_loop)

    # ============ 循环：跟随鼠标 ============
    def _follow_loop(self):
        if self.is_following and not self.is_dragging and not self.anim_busy:
            mx = self.root.winfo_pointerx()
            my = self.root.winfo_pointery()
            target_x = mx - self.canvas_w // 2
            target_y = my + 40
            dx = target_x - self.x
            dy = target_y - self.y
            dist = (dx ** 2 + dy ** 2) ** 0.5
            if dist > 10:
                speed = min(self.follow_speed, dist / 12)
                self.x += dx / dist * speed
                self.y += dy / dist * speed
                self._move_window()
        self.root.after(40, self._follow_loop)

    # ============ 运行 ============
    def run(self):
        self.root.mainloop()


if __name__ == "__main__":
    pet = NaiShuPet()
    pet.run()
