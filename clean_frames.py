# -*- coding: utf-8 -*-
"""清理所有帧的边缘半透明像素，加透明边距，消除色边。"""
import os
from PIL import Image

FRAMES_DIR = r"D:\project\ai_project\奶鼠小桌宠\assets\frames"
PADDING = 8  # 透明边距

for fname in os.listdir(FRAMES_DIR):
    if not fname.endswith(".png"):
        continue
    path = os.path.join(FRAMES_DIR, fname)
    img = Image.open(path).convert("RGBA")
    w, h = img.size
    pixels = img.load()

    # Alpha 清理：低 alpha 设为完全透明，高 alpha 设为完全不透明
    for y in range(h):
        for x in range(w):
            r, g, b, a = pixels[x, y]
            if a < 40:
                pixels[x, y] = (0, 0, 0, 0)
            elif a > 230:
                pixels[x, y] = (r, g, b, 255)

    # 裁剪到内容区域
    bbox = img.getbbox()
    if bbox:
        img = img.crop(bbox)

    # 加透明边距
    w, h = img.size
    new_w = w + PADDING * 2
    new_h = h + PADDING * 2
    padded = Image.new("RGBA", (new_w, new_h), (0, 0, 0, 0))
    padded.paste(img, (PADDING, PADDING), img)

    padded.save(path, "PNG")
    print(f"  {fname}: {padded.size}")

print("\n清理完成！")
