# 线条小狗桌宠（Maltese）

用 PySide6 写的 Windows 桌面宠物，形象取自韩国插画师 **moonlab_studio** 的原创角色**线条小狗 Maltese**（白色马尔济斯）。
6 个姿势按原画风绘制：粗而圆润的黑描边、纯白平涂、极小圆点眼睛。

![六姿势预览](preview_six.png)

## 下载 / 直接使用

到 [Releases](https://github.com/duxinyan666/line-dog-pet/releases) 下载 `line-dog-pet.exe`（约 46 MB，Windows x64），双击即用，无需安装 Python。

- 单文件 exe，首次启动有 3–5 秒解压时间
- 若弹 SmartScreen，点「更多信息 → 仍要运行」
- 建议先放到固定目录（如 `D:\Tools\LineDog\`），「开机自启」会记录这个路径
- 位置、大小、姿势记在 `%APPDATA%\LineDogPet\config.json`

## 操作方式

| 操作 | 效果 |
| --- | --- |
| 左键按住拖动 | 拖到屏幕任意位置，松手掉到屏幕底部 |
| 单击 | 摸摸头，挤压回弹 + 一句台词 |
| 双击 | 换姿势（6 个循环） |
| 滚轮 | 放大缩小 |
| 右键 | 换姿势、大小、重力下落、说话气泡、总是最上层、隐藏到托盘、开机自启、退出 |
| 托盘图标双击 | 显示 / 隐藏 |

待机时会呼吸、每 12–22 秒随机换个姿势或嘀咕一句，偶尔触发稀有台词。

## 6 个姿势与台词

| 姿势 | 素材 | 台词示例 |
| --- | --- | --- |
| 招手 | pose1 | 汪！ / 我回来啦 / 今天也见到你了 / 摸摸头 |
| 举爱心 | pose2 | 给你一颗心 / 喜欢你 / 收到请回复 / 爱你哦 |
| 睡觉 | pose3 | 困了… / 睡一会儿，别吵我 / 梦里都是小饼干 |
| 歪头 | pose4 | ？ / 你说什么 / 听不懂，但汪 / 嗯？ |
| 奔跑 | pose5 | 跑起来！ / 去散步吗 / 冲冲冲 / 出发！ |
| 躺平 | pose6 | 不想动 / 再躺五分钟 / 摆烂中 / 就这样吧 |

- 摸头彩蛋：汪呜～ / 别摸尾巴啦 / 再摸一下 / 嗯…舒服
- 稀有台词：汪！ /（盯着你看）/（假装没听见）/ 今天也要开心哦

## 实现要点

- `QWidget` + `FramelessWindowHint | Tool | WindowStaysOnTopHint` + `WA_TranslucentBackground` 透明无边框置顶
- 横构图姿势（睡觉、奔跑、躺平）会限制宽度，避免换姿势时窗口突然变超宽
- 呼吸、挤压回弹、抖动都是绘制时对 QPixmap 做缩放变换，脚下用 `QRadialGradient` 画接触阴影
- 拖拽用 `globalPosition` 计算偏移，松手后 16ms 定时器做重力 + 落地挤压
- 气泡是独立透明 Tool 窗口，圆角矩形 + 小尖角，跟随移动并在屏幕内自动收边
- 开机自启走 `HKCU\Software\Microsoft\Windows\CurrentVersion\Run`
- 单实例用 `CreateMutexW` 判断

## 素材是怎么来的

线条小狗原版表情包是位图 + 大量水印，直接拿来当素材会糊，所以按原画风重绘了 6 个姿势，再自己抠成透明底。

线稿抠图的坑：描边是一段段断线，白底和狗身都是白色，普通泛洪会漏进身体里。`prepare_assets.py` 里的做法是
「大核闭运算接上断线 → 从外部泛洪标记背景 → 剩下的空洞当成身体 → 轻微腐蚀回到描边位置」。

## 文件结构

```
LineDog/
├── main.py                  # 桌宠主程序
├── assets/                  # 透明底素材 pose1-6 + icon.png
├── assets_src/              # 生成的原图（白底）
├── pet.ico                  # exe / 托盘图标
├── preview_six.png          # 六姿势预览
├── prepare_assets.py        # 抠图、归一化、生成 ico
├── 线条小狗桌宠.spec         # PyInstaller 配置
└── dist/线条小狗桌宠.exe
```

## 自己跑 / 重新打包

```powershell
python -m pip install PySide6 pillow pyinstaller
python main.py        # 直接跑源码

python -m PyInstaller --noconfirm --clean --onefile --windowed --icon pet.ico --add-data "assets;assets" --name "线条小狗桌宠" main.py
```

## 加姿势 / 改台词

1. 新姿势图放 `assets_src/`，在 `prepare_assets.py` 的 `JOBS` 里加一行，跑一遍；或直接把处理好的透明 PNG 缩放成高 400 放进 `assets/pose7.png`；
2. `main.py` 的 `POSES` 加 `("pose7", "姿势名", "assets/pose7.png")`；
3. `LINES` 里加同名 key 的台词列表。

## 版权说明

线条小狗 Maltese 的版权归原作者 moonlab_studio 所有，本项目是照着公开作品风格做的同人桌宠，仅作个人学习与桌面玩具使用，不要商用。
