# -*- coding: utf-8 -*-
"""
奶鼠角色部件切割 v3
- 用椭圆遮罩精确分离每个部件
- 主体上真正移除部件区域，然后用身体色自然修补
- 每个部件带枢轴点
"""
from PIL import Image, ImageDraw, ImageFilter
import os
import json

SRC = r"D:\Users\Lenovo\xwechat_files\wxid_9hy8o7e1uc522_85a0\temp\RWTemp\2026-08\784d465e772840b703a5562fb2a7ec2e\1f9b21c51cdce6ce8bc8f280fe28da73.jpg"
OUT_DIR = r"D:\project\ai_project\奶鼠小桌宠\assets\parts"
os.makedirs(OUT_DIR, exist_ok=True)

# ============ 1. 去背景 ============
img = Image.open(SRC).convert("RGBA")
w, h = img.size
print(f"原图: {w}x{h}")

data = img.getdata()
new_data = []
for r, g, b, a in data:
    mx = max(r, g, b)
    if mx < 20:
        new_data.append((0, 0, 0, 0))
    elif mx < 50:
        alpha = int((50 - mx) * 7)
        new_data.append((r, g, b, max(0, 255 - alpha)))
    else:
        new_data.append((r, g, b, 255))
img.putdata(new_data)

bbox = img.getbbox()
if bbox:
    img = img.crop((max(0, bbox[0]-2), max(0, bbox[1]-2),
                    min(w, bbox[2]+2), min(h, bbox[3]+2)))
    w, h = img.size
print(f"裁剪后: {w}x{h}")
img.save(os.path.join(OUT_DIR, "full.png"), "PNG")

# 身体主色（多点取样平均）
samples = [(w//2, h//2), (w//2-100, h//2+50), (w//2+100, h//2+50),
           (w//2, h//2+150), (w//2-50, h//2-100)]
r_sum = g_sum = b_sum = 0
for sx, sy in samples:
    p = img.getpixel((sx, sy))
    r_sum += p[0]; g_sum += p[1]; b_sum += p[2]
n = len(samples)
BODY_COLOR = (r_sum // n, g_sum // n, b_sum // n, 255)
print(f"身体主色: {BODY_COLOR}")

# ============ 2. 部件定义（椭圆遮罩） ============
# mask_ellipse: (cx, cy, rx, ry) 用于提取部件和从主体移除
# pivot: 旋转枢轴点（原图坐标）
# bbox_pad: 切割时的边距扩展
parts_def = {
    "left_ear": {
        "mask": (170, 150, 150, 160),
        "pivot": (255, 255),
        "pad": 3,
    },
    "right_ear": {
        "mask": (690, 150, 150, 160),
        "pivot": (605, 255),
        "pad": 3,
    },
    "left_arm": {
        "mask": (70, 600, 85, 125),
        "pivot": (120, 510),
        "pad": 3,
    },
    "right_arm": {
        "mask": (880, 600, 85, 125),
        "pivot": (830, 510),
        "pad": 3,
    },
    "left_leg": {
        "mask": (260, 1010, 105, 165),
        "pivot": (260, 870),
        "pad": 3,
    },
    "right_leg": {
        "mask": (650, 1010, 105, 165),
        "pivot": (650, 870),
        "pad": 3,
    },
    "tail": {
        "mask": (860, 860, 175, 80),
        "pivot": (710, 865),
        "pad": 3,
    },
}

# ============ 3. 创建总遮罩（所有部件区域） ============
total_mask = Image.new("L", (w, h), 0)
total_draw = ImageDraw.Draw(total_mask)
for name, pdef in parts_def.items():
    cx, cy, rx, ry = pdef["mask"]
    total_draw.ellipse([cx-rx, cy-ry, cx+rx, cy+ry], fill=255)

# ============ 4. 切割每个部件 ============
parts_info = {}
for name, pdef in parts_def.items():
    cx, cy, rx, ry = pdef["mask"]
    pad = pdef["pad"]
    x1 = max(0, cx - rx - pad)
    y1 = max(0, cy - ry - pad)
    x2 = min(w, cx + rx + pad)
    y2 = min(h, cy + ry + pad)

    # 用椭圆遮罩提取部件
    part_mask = Image.new("L", (w, h), 0)
    ImageDraw.Draw(part_mask).ellipse([cx-rx, cy-ry, cx+rx, cy+ry], fill=255)
    # 遮罩边缘模糊，让部件边缘自然
    part_mask = part_mask.filter(ImageFilter.GaussianBlur(radius=2))

    part_full = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    part_full.paste(img, (0, 0), part_mask)
    part = part_full.crop((x1, y1, x2, y2))
    part.save(os.path.join(OUT_DIR, f"{name}.png"), "PNG")

    px = pdef["pivot"][0] - x1
    py = pdef["pivot"][1] - y1
    parts_info[name] = {
        "file": f"{name}.png",
        "pivot": [px, py],
        "origin": [x1, y1],
        "size": [part.width, part.height],
    }
    print(f"  {name}: {part.size}, pivot=({px},{py})")

# ============ 5. 创建主体（移除部件 + 修补） ============
# 5a. 从主体移除部件区域（设为透明）
body = img.copy()
body_pixels = body.load()
mask_pixels = total_mask.load()
for y in range(h):
    for x in range(w):
        if mask_pixels[x, y] > 128:
            body_pixels[x, y] = (0, 0, 0, 0)

# 5b. 创建修补层：在移除区域用身体色填充，边缘模糊
patch = Image.new("RGBA", (w, h), (0, 0, 0, 0))
patch_pixels = patch.load()
bc = BODY_COLOR
for y in range(h):
    for x in range(w):
        if mask_pixels[x, y] > 128:
            patch_pixels[x, y] = bc
# 模糊修补层边缘
patch = patch.filter(ImageFilter.GaussianBlur(radius=4))

# 5c. 合成：主体透明区域用修补层填充
body = Image.alpha_composite(body, patch)

# 5d. 再做一次整体轻微模糊，让修补过渡更自然
body_smooth = body.filter(ImageFilter.GaussianBlur(radius=1))
# 只在修补区域使用模糊版
body = Image.composite(body_smooth, body, total_mask.filter(ImageFilter.GaussianBlur(radius=3)))

body.save(os.path.join(OUT_DIR, "body.png"), "PNG")
print(f"  body: {body.size}")

parts_info["body"] = {
    "file": "body.png",
    "pivot": [0, 0],
    "origin": [0, 0],
    "size": [body.width, body.height],
}

# ============ 6. 保存配置 ============
config = {
    "canvas_size": [w, h],
    "parts": parts_info,
}
with open(os.path.join(OUT_DIR, "parts_config.json"), "w", encoding="utf-8") as f:
    json.dump(config, f, ensure_ascii=False, indent=2)

print(f"\n完成！保存在: {OUT_DIR}")
