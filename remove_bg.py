# -*- coding: utf-8 -*-
"""重新处理奶鼠图片：去除水印、精确去背景、干净裁剪。"""
from PIL import Image, ImageFilter
import os

SRC = r"D:\Users\Lenovo\xwechat_files\wxid_9hy8o7e1uc522_85a0\temp\RWTemp\2026-08\784d465e772840b703a5562fb2a7ec2e\a7c4cb2a3dd0ce612668aa70b1afbf64.jpg"
DST_DIR = r"D:\project\ai_project\奶鼠小桌宠\assets"
os.makedirs(DST_DIR, exist_ok=True)
DST = os.path.join(DST_DIR, "nai_shu.png")

img = Image.open(SRC).convert("RGBA")
w, h = img.size
print(f"原图尺寸: {w}x{h}")

# ---- 1. 涂掉右下角水印 ----
# 水印在右下角，覆盖右下角约 35% 宽、12% 高的区域为纯白
paint = Image.new("RGBA", (w, h), (255, 255, 255, 255))
mask = Image.new("L", (w, h), 0)
from PIL import ImageDraw
draw = ImageDraw.Draw(mask)
# 右下角矩形区域
x0 = int(w * 0.60)
y0 = int(h * 0.88)
draw.rectangle([x0, y0, w, h], fill=255)
img = Image.composite(paint, img, mask)

# ---- 2. 去除白色背景 ----
data = img.getdata()
new_data = []
for r, g, b, a in data:
    # 纯白或极接近白色 -> 完全透明
    if r > 240 and g > 240 and b > 240:
        new_data.append((255, 255, 255, 0))
    elif r > 220 and g > 220 and b > 220:
        # 较浅的白色 -> 半透明过渡（边缘抗锯齿）
        min_v = min(r, g, b)
        alpha = int((245 - min_v) * 12)
        alpha = max(0, min(255, alpha))
        new_data.append((r, g, b, alpha))
    else:
        new_data.append((r, g, b, 255))

img.putdata(new_data)

# ---- 3. 精确裁剪：只保留非透明区域 ----
bbox = img.getbbox()
if bbox:
    # 稍微收紧底部（去掉可能的残留空白）
    left, top, right, bottom = bbox
    # 从底部往上扫描，找到真正有内容的行
    pixels = img.load()
    real_bottom = bottom
    for y in range(bottom - 1, top, -1):
        has_content = False
        for x in range(left, right):
            if pixels[x, y][3] > 10:
                has_content = True
                break
        if has_content:
            real_bottom = y + 1
            break
    img = img.crop((left, top, right, real_bottom))

# ---- 4. 边缘净化：去除孤立的半透明噪点 ----
# 用 alpha 通道做轻微的腐蚀，去掉边缘杂色
alpha = img.split()[3]
# 阈值化：alpha < 30 的直接变透明
alpha = alpha.point(lambda p: p if p >= 30 else 0)
img.putalpha(alpha)

# 再次裁剪（因为净化后可能边缘变化）
bbox = img.getbbox()
if bbox:
    img = img.crop(bbox)

img.save(DST, "PNG")
print(f"已保存: {DST}")
print(f"最终尺寸: {img.size}")
