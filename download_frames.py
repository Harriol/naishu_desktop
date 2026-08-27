# -*- coding: utf-8 -*-
"""下载生成的姿态图片，去黑色背景，裁剪为透明 PNG。"""
import urllib.request
import io
import os
from PIL import Image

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

def remove_black_bg(img):
    img = img.convert("RGBA")
    data = img.getdata()
    new_data = []
    for r, g, b, a in data:
        mx = max(r, g, b)
        if mx < 15:
            new_data.append((0, 0, 0, 0))
        elif mx < 45:
            alpha = int((45 - mx) * 7)
            new_data.append((r, g, b, max(0, 255 - alpha)))
        else:
            new_data.append((r, g, b, 255))
    img.putdata(new_data)
    bbox = img.getbbox()
    if bbox:
        img = img.crop((max(0, bbox[0]-3), max(0, bbox[1]-3),
                        min(img.width, bbox[2]+3), min(img.height, bbox[3]+3)))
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

    img = remove_black_bg(img)
    out_path = os.path.join(OUT_DIR, f"{name}.png")
    img.save(out_path, "PNG")
    print(f"  尺寸: {img.size}")

# 清理临时文件
for f in os.listdir(OUT_DIR):
    if f.startswith("_tmp"):
        try:
            os.remove(os.path.join(OUT_DIR, f))
        except Exception:
            pass

print("\n全部完成！")
