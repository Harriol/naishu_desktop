# 奶鼠小桌宠 🐭

一只会呼吸、会撒娇、会跟着鼠标跑的桌面宠物，用 Python 写的奶鼠（奶鼠），基于 AI 生成的多姿态图片实现逐帧动画。

<p align="center">
  <img src="assets/nai_shu.png" alt="奶鼠" width="260">
</p>

## 功能特性

- **逐帧动画**：idle（发呆）、wave（挥手）、jump（跳跃）、sleep（睡觉）、cheer（欢呼）、walk（走路）共 7 种姿态，切换自然
- **透明无边框窗口**：置顶悬浮在桌面，用极深灰 `#010101` 作为透明色，避免色边
- **右键菜单交互**：聊天、摸头、喂食、走路、睡觉、跟随鼠标、缩放、置顶开关
- **点击互动**：单击奶鼠会随机触发挥手 / 跳跃 / 欢呼动画，并大概率说一句台词
- **拖拽移动**：按住拖动会切换走路帧，模拟奔跑
- **跟随鼠标**：奶鼠会黏着光标跑
- **对话气泡**：奶油色圆角气泡，随机台词库（聊天 / 吃饭 / 睡觉 / 走路 / 摸头 / 跟随各有专属台词）
- **呼吸动画**：空闲与睡觉时通过 y 轴微移模拟呼吸起伏

## 环境依赖

- Python 3.x
- [Pillow](https://python-pillow.org/)（图像加载与缩放）
- `tkinter`（Python 标准库自带，无需额外安装）

安装依赖：

```bash
pip install Pillow
```

## 运行

```bash
python desktop_pet.py
```

启动后奶鼠会出现在屏幕右下角，并说一句“你好呀！我是奶鼠~”。

> Windows 用户也可以直接运行打包好的 `dist/奶鼠桌宠.exe`，无需安装 Python 环境。

## 交互方式

| 操作 | 效果 |
| --- | --- |
| 鼠标左键拖动 | 移动奶鼠，拖动时切换走路帧 |
| 单击（轻微点击） | 随机触发挥手 / 跳跃 / 欢呼动画 + 说台词 |
| 右键点击 | 打开功能菜单 |
| 鼠标滚轮 / `Button-4` / `Button-5` | 放大 / 缩小 |

右键菜单包含：陪我聊聊天、摸摸头、喂吃的、让她走路、让她睡觉、跟随鼠标、调大一点、调小一点、置顶开关、退出程序。

## 项目结构

```
奶鼠小桌宠/
├── desktop_pet.py          # 主程序（桌宠逻辑、动画、交互）
├── assets/
│   ├── frames/             # 动画帧（透明 PNG，7 种姿态）
│   │   ├── idle.png
│   │   ├── wave.png
│   │   ├── jump.png
│   │   ├── sleep.png
│   │   ├── cheer.png
│   │   ├── walk1.png
│   │   └── walk2.png
│   ├── parts/              # 角色部件（抠图后的身体/耳朵/四肢/尾巴）
│   │   ├── body.png  full.png  left_ear.png  right_ear.png ...
│   │   └── parts_config.json   # 部件切割配置（枢轴点、尺寸等）
│   └── nai_shu.png         # 去水印、去背景后的原图
├── download_frames.py      # 下载 AI 姿态图并去除黑色背景
├── reframe.py              # 泛洪填充去背景（保护眼睛等深色内部）
├── remove_bg.py            # 去除水印 + 白色背景 + 干净裁剪
├── clean_frames.py         # 清理边缘半透明像素，加透明边距
├── split_parts.py          # 切割角色部件（耳朵/四肢/尾巴等）
└── dist/                   # 打包产物（exe 与 zip）
```

## 动画实现说明

- 所有帧以 **idle 帧的高度** 为基准等比缩放，粘贴到**统一画布**，**底部居中**对齐，避免切换帧时角色跳动。
- `_precompute_frames()` 预计算所有帧的 `ImageTk.PhotoImage`，运行时直接切换，性能好。
- 跳跃、欢呼等动画通过 `root.after()` 定时器逐帧播放，并用 `anim_token` 防止动画互相打断。
- 呼吸效果通过 `math.sin()` 周期微调，不重建图片。

## 资源制作脚本

以下脚本用于从 AI 生成的图片制作桌宠素材，`SRC` / 输出路径硬编码在脚本内，按需修改：

| 脚本 | 作用 |
| --- | --- |
| `download_frames.py` | 下载（或读本地）各姿态图，去除黑色背景，裁剪为透明 PNG |
| `reframe.py` | 用**泛洪填充**从四角去黑底，保护眼睛/嘴巴等内部深色像素，消除边缘半透明 |
| `remove_bg.py` | 覆盖右下角水印、去除白色背景、精确裁剪到内容区域 |
| `clean_frames.py` | 清理所有帧的低 alpha 像素，加透明边距，消除色边 |
| `split_parts.py` | 用椭圆遮罩把角色切成耳朵/手臂/腿/尾巴等部件，记录枢轴点，供后续骨骼动画使用 |

## 打包

已使用 PyInstaller 打包为 `dist/奶鼠桌宠.exe`（资源已一并打入，可独立运行）。如需重新打包：

```bash
pip install pyinstaller
pyinstaller --onefile --windowed --add-data "assets;assets" desktop_pet.py
```

> `desktop_pet.py` 中的 `resource_path()` 已兼容 PyInstaller 的 `_MEIPASS` 路径与源码运行路径。
