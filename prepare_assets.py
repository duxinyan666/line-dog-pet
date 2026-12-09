"""线条小狗素材处理：白底抠成透明、按高度归一化、预乘缩放避免边缘发白。"""
import urllib.request
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

BASE = Path(__file__).parent
SRC = BASE / "assets_src"
OUT = BASE / "assets"
SRC.mkdir(exist_ok=True)
OUT.mkdir(exist_ok=True)

JOBS = [
    ("https://aka.doubaocdn.com/s/TV0OtRCVBJ", "pose1"),  # 招手
    ("https://aka.doubaocdn.com/s/tp1OipFZQZ", "pose2"),  # 举爱心
    ("https://aka.doubaocdn.com/s/B2rhiXrRXd", "pose3"),  # 睡觉
    ("https://aka.doubaocdn.com/s/bWdYGIvStU", "pose4"),  # 歪头
    ("https://aka.doubaocdn.com/s/wLdrn3v5WI", "pose5"),  # 奔跑
    ("https://aka.doubaocdn.com/s/5dl09ZSqyW", "pose6"),  # 躺平
]
TARGET_H = 400
MAGENTA = (255, 0, 255)


def cutout(path: Path) -> Image.Image:
    """线稿白底抠图：描边是一段段断线，先强闭运算把断线连起来，再填洞得到狗身轮廓。"""
    import cv2

    im = Image.open(path).convert("RGB")
    rgb = np.array(im)
    gray = cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY)

    lines = ((gray < 200).astype(np.uint8)) * 255
    k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (61, 61))
    closed = cv2.morphologyEx(lines, cv2.MORPH_CLOSE, k)      # 连起断开的描边

    inv = (1 - (closed // 255)).astype(np.uint8)              # 1=空白
    ff = inv.copy()
    h, w = ff.shape
    mask = np.zeros((h + 2, w + 2), np.uint8)
    cv2.floodFill(ff, mask, (0, 0), 2)                        # 标记外部空白
    holes = ((ff == 1)).astype(np.uint8) * 255                # 没被淹到 = 内部空洞
    sil = cv2.bitwise_or(closed, holes)
    sil = cv2.erode(sil, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (7, 7)))
    if sil.sum() == 0:
        sil = np.full_like(lines, 255)
    return Image.fromarray(np.dstack([rgb, sil]), "RGBA")


def resize_premul(im: Image.Image, target_h: int) -> Image.Image:
    w, h = im.size
    scale = target_h / h
    tw, th = max(1, int(w * scale)), target_h
    arr = np.array(im).astype(np.float32)
    a = arr[:, :, 3:4] / 255.0
    premul = arr[:, :, :3] * a
    a_img = Image.fromarray((a[:, :, 0] * 255).astype(np.uint8), "L").resize((tw, th), Image.LANCZOS)
    c_img = Image.fromarray(np.dstack([premul, a[:, :, 0] * 255]).astype(np.uint8), "RGBA").resize((tw, th), Image.LANCZOS)
    carr = np.array(c_img).astype(np.float32)
    aa = np.array(a_img).astype(np.float32) / 255.0
    safe = np.maximum(aa, 1e-4)[:, :, None]
    rgb = np.clip(carr[:, :, :3] / safe, 0, 255)
    out = np.dstack([rgb, aa[:, :, None] * 255]).astype(np.uint8)
    return Image.fromarray(out, "RGBA")


for url, name in JOBS:
    raw = SRC / f"{name}.png"
    if not raw.exists():
        urllib.request.urlretrieve(url, raw)
    cut = cutout(raw)
    bbox = cut.getchannel("A").point(lambda v: 255 if v > 8 else 0).getbbox()
    cut = cut.crop(bbox)
    final = resize_premul(cut, TARGET_H)
    final.save(OUT / f"{name}.png")
    print(name, final.size)

# 托盘 / exe 图标
icon_src = Image.open(OUT / "pose1.png")
canvas = Image.new("RGBA", (256, 256), (0, 0, 0, 0))
bg = Image.new("RGBA", (256, 256), (255, 250, 245, 255))
s = min(1.0, 214 / max(icon_src.size))
r = icon_src.resize((int(icon_src.width * s), int(icon_src.height * s)), Image.LANCZOS)
bg.paste(r, ((256 - r.width) // 2, (256 - r.height) // 2), r)
mask = Image.new("L", (256, 256), 0)
ImageDraw.Draw(mask).rounded_rectangle((0, 0, 255, 255), radius=56, fill=255)
canvas.paste(bg, (0, 0), mask)
canvas.save(BASE / "pet.ico", sizes=[(16, 16), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)])
canvas.save(OUT / "icon.png")
print("icon ok")
