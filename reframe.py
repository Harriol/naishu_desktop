# -*- coding: utf-8 -*-
"""
重新处理所有帧：flood fill 去背景（保护眼睛），消除边缘半透明像素。
"""
import urllib.request
import io
import os
from PIL import Image, ImageDraw

OUT_DIR = r"D:\project\ai_project\奶鼠小桌宠\assets\frames"
os.makedirs(OUT_DIR, exist_ok=True)

frames = {
    "idle": r"D:\Users\Lenovo\xwechat_files\wxid_9hy8o7e1uc522_85a0\temp\RWTemp\2026-08\784d465e772840b703a5562fb2a7ec2e\1f9b21c51cdce6ce8bc8f280fe28da73.jpg",
    "wave": "https://aka.doubaocdn.com/s/CjS86gAMYv",
    "jump": "https://aka.doubaocdn.com/s/e9O4ed3R9m",
    "sleep": "https://aka.doubaocdn.com/s/gdVDS9UUB4",
    "cheer": "https://aka.doubaocdn.com/s/RUbiQdQr5s",
    "walk1": "https://aka.doubaocdn.com/s/0gr4jdTncL",
    "walk2": "https://aka.doubaocdn.com/s/Cb3oxF8VmN",
}

def flood_fill_remove_bg(img):
    """
    用泛洪填充从四个角去除黑色背景。
    只去除与边缘连通的黑色区域，保护角色内部的黑色（眼睛、嘴巴）。
    """
    img = img.convert("RGBA")
    w, h = img.size
    pixels = img.load()

    # 背景判断阈值：像素足够暗且与边缘连通
    BG_THRESHOLD = 35  # max(r,g,b) < 此值视为背景色

    # 创建访问标记
    visited = [[False] * h for _ in range(w)]
    from collections import deque
    q = deque()

    # 从四个边的所有像素开始泛洪
    for x in range(w):
        for y in [0, h - 1]:
            if not visited[x][y]:
                r, g, b, a = pixels[x, y]
                if max(r, g, b) < BG_THRESHOLD:
                    visited[x][y] = True
                    q.append((x, y))
    for y in range(h):
        for x in [0, w - 1]:
            if not visited[x][y]:
                r, g, b, a = pixels[x, y]
                if max(r, g, b) < BG_THRESHOLD:
                    visited[x][y] = True
                    q.append((x, y))

    # BFS 泛洪
    while q:
        cx, cy = q.popleft()
        for dx, dy in [(1, 0), (-1, 0), (0, 1), (0, -1)]:
            nx, ny = cx + dx, cy + dy
            if 0 <= nx < w and 0 <= ny < h and not visited[nx][ny]:
                r, g, b, a = pixels[nx, ny]
                if max(r, g, b) < BG_THRESHOLD:
                    visited[nx][ny] = True
                    q.append((nx, ny))

    # 将标记为背景的像素设为透明
    # 同时处理边缘：与背景相邻的角色像素做 alpha 渐变
    for y in range(h):
        for x in range(w):
            if visited[x][y]:
                pixels[x, y] = (0, 0, 0, 0)
            else:
                # 检查是否与背景相邻，做边缘抗锯齿
                r, g, b, a = pixels[x, y]
                if max(r, g, b) < BG_THRESHOLD + 25:
                    # 这是角色的深色边缘，检查周围背景比例
                    bg_count = 0
                    total = 0
                    for dx in range(-1, 2):
                        for dy in range(-1, 2):
                            nx, ny = x + dx, y + dy
                            if 0 <= nx < w and 0 <= ny < h:
                                total += 1
                                if visited[nx][ny]:
                                    bg_count += 1
                    if bg_count > 0 and total > 0:
                        # 背景比例越高，alpha 越低
                        ratio = bg_count / total
                        new_a = int(255 * (1 - ratio * 0.7))
                        pixels[x, y] = (r, g, b, new_a)

    # 裁剪到内容区域
    bbox = img.getbbox()
    if bbox:
        img = img.crop((max(0, bbox[0] - 2), max(0, bbox[1] - 2),
                        min(w, bbox[2] + 2), min(h, bbox[3] + 2)))
    return img

for name, src in frames.items():
    print(f"处理 {name}...")
    if src.startswith("http"):
        req = urllib.request.Request(src, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=30) as resp:
            img_data = resp.read()
        img = Image.open(io.BytesIO(img_data))
    else:
        img = Image.open(src)

    img = flood_fill_remove_bg(img)
    out_path = os.path.join(OUT_DIR, f"{name}.png")
    img.save(out_path, "PNG")
    print(f"  尺寸: {img.size}")

print("\n全部完成！")
