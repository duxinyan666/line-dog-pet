# -*- coding: utf-8 -*-
"""
线条小狗桌宠（Maltese）
---------------------
基于 PySide6 的 Windows 桌面宠物：透明置顶、可拖拽、会呼吸、会说话、会掉到桌面底部。
形象取自韩国插画师 moonlab_studio 的线条小狗 Maltese，6 个姿势按原画风（粗黑描边 + 纯白填充）绘制。

操作：
  左键拖动  —— 把它拖到任意位置
  单击      —— 摸摸它（会有反应）
  双击      —— 换个姿势
  滚轮      —— 放大 / 缩小
  右键      —— 功能菜单
"""

import ctypes
import json
import os
import random
import sys

from PySide6.QtCore import (Property, QEasingCurve, QPoint, QPointF, QRectF, QSize,
                            Qt, QTimer, QVariantAnimation, Signal)
from PySide6.QtGui import (QAction, QActionGroup, QColor, QFont, QFontMetrics,
                           QIcon, QPainter, QPainterPath, QPen, QPixmap,
                           QRadialGradient, QPainterPathStroker)
from PySide6.QtWidgets import (QApplication, QMenu, QSystemTrayIcon, QWidget)

APP_NAME = "线条小狗桌宠"
CONFIG_DIR = os.path.join(os.environ.get("APPDATA", os.path.expanduser("~")), "LineDogPet")
CONFIG_PATH = os.path.join(CONFIG_DIR, "config.json")

POSES = [
    ("pose1", "招手", "assets/pose1.png"),
    ("pose2", "举爱心", "assets/pose2.png"),
    ("pose3", "睡觉", "assets/pose3.png"),
    ("pose4", "歪头", "assets/pose4.png"),
    ("pose5", "奔跑", "assets/pose5.png"),
    ("pose6", "躺平", "assets/pose6.png"),
]

LINES = {
    "pose1": ["汪！", "我回来啦", "今天也见到你了", "摸摸头", "我在这儿呢"],
    "pose2": ["给你一颗心", "喜欢你", "收到请回复", "爱你哦", "心心给你，收好"],
    "pose3": ["困了…", "睡一会儿，别吵我", "梦里都是小饼干", "呼…呼…", "陪我睡一会儿嘛"],
    "pose4": ["？", "你说什么", "听不懂，但汪", "嗯？", "我脑子转不过来了"],
    "pose5": ["跑起来！", "去散步吗", "冲冲冲", "出发！", "等等我！"],
    "pose6": ["不想动", "再躺五分钟", "摆烂中", "就这样吧", "今天先到这儿"],
    "touch": ["汪呜～", "别摸尾巴啦", "再摸一下", "嗯…舒服", "痒！"],
}

RARE_LINES = ["汪！", "（盯着你看）", "（假装没听见）", "今天也要开心哦"]


def res_path(rel: str) -> str:
    base = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(base, rel)


def load_config() -> dict:
    try:
        with open(CONFIG_PATH, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {}


def save_config(data: dict) -> None:
    try:
        os.makedirs(CONFIG_DIR, exist_ok=True)
        with open(CONFIG_PATH, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
    except Exception:
        pass


def autostart_path() -> str:
    return sys.executable if getattr(sys, "frozen", False) else ""


def set_autostart(enable: bool) -> None:
    """写入/删除 HKCU 启动项。仅在打包成 exe 后有效。"""
    exe = autostart_path()
    if not exe:
        return
    try:
        import winreg
        key = winreg.OpenKey(winreg.HKEY_CURRENT_USER,
                             r"Software\Microsoft\Windows\CurrentVersion\Run",
                             0, winreg.KEY_SET_VALUE)
        if enable:
            winreg.SetValueEx(key, "LineDogPet", 0, winreg.REG_SZ, f'"{exe}"')
        else:
            try:
                winreg.DeleteValue(key, "LineDogPet")
            except FileNotFoundError:
                pass
        winreg.CloseKey(key)
    except Exception:
        pass


def autostart_enabled() -> bool:
    try:
        import winreg
        key = winreg.OpenKey(winreg.HKEY_CURRENT_USER,
                             r"Software\Microsoft\Windows\CurrentVersion\Run")
        try:
            winreg.QueryValueEx(key, "LineDogPet")
            return True
        except FileNotFoundError:
            return False
        finally:
            winreg.CloseKey(key)
    except Exception:
        return False


class Bubble(QWidget):
    """跟随桌宠的对话气泡。"""

    def __init__(self):
        super().__init__(None, Qt.FramelessWindowHint | Qt.Tool |
                         Qt.WindowStaysOnTopHint | Qt.WindowTransparentForInput |
                         Qt.NoDropShadowWindowHint)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setAttribute(Qt.WA_ShowWithoutActivating)
        self.setAttribute(Qt.WA_TransparentForMouseEvents)
        self._text = ""
        self._font = QFont("Microsoft YaHei", 10)
        self._font.setStyleStrategy(QFont.PreferAntialias)
        self._timer = QTimer(self)
        self._timer.setSingleShot(True)
        self._timer.timeout.connect(self.hide)

    def say(self, text: str, msec: int = 3200):
        self._text = text
        fm = QFontMetrics(self._font)
        max_w = 270
        rect = fm.boundingRect(0, 0, max_w, 1000, Qt.TextWordWrap, text)
        pad_x, pad_y, tail = 16, 11, 10
        self.resize(rect.width() + pad_x * 2 + 6, rect.height() + pad_y * 2 + tail + 6)
        self._timer.start(msec)
        self.show()
        self.raise_()
        self.update()

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        r = QRectF(1, 1, self.width() - 2, self.height() - 2 - 10)
        path = QPainterPath()
        path.addRoundedRect(r, 14, 14)
        # 小尖角
        cx = self.width() / 2
        tail = QPainterPath()
        tail.moveTo(cx - 9, r.bottom() - 1)
        tail.lineTo(cx, r.bottom() + 10)
        tail.lineTo(cx + 9, r.bottom() - 1)
        tail.closeSubpath()
        path = path.united(tail)

        p.setPen(QPen(QColor(232, 185, 58), 2))
        p.setBrush(QColor(255, 250, 235, 246))
        p.drawPath(path)

        p.setFont(self._font)
        p.setPen(QColor(74, 58, 26))
        p.drawText(r.adjusted(16, 10, -16, -10), Qt.TextWordWrap | Qt.AlignCenter, self._text)


class Pet(QWidget):
    def __init__(self, cfg: dict):
        super().__init__(None, Qt.FramelessWindowHint | Qt.Tool |
                         Qt.WindowStaysOnTopHint | Qt.NoDropShadowWindowHint)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setAttribute(Qt.WA_ShowWithoutActivating)
        self.setWindowTitle(APP_NAME)
        self.setCursor(Qt.OpenHandCursor)

        self.cfg = cfg
        self.scale = float(cfg.get("scale", 0.85))
        self.gravity = bool(cfg.get("gravity", True))
        self.bubbles_on = bool(cfg.get("bubbles", True))
        self.always_top = bool(cfg.get("on_top", True))
        self.pose_index = int(cfg.get("pose", 0)) % len(POSES)

        self.pix = QPixmap()
        self.disp_w = self.disp_h = 0
        self._sx = 1.0
        self._sy = 1.0
        self._phase = 0.0
        self._shake_x = 0.0
        self._facing = 1
        self._dragging = False
        self._drag_off = QPoint()
        self._vy = 0.0
        self._falling = False
        self._press_pos = QPoint()
        self._moved = False
        self._pad_x = 18
        self._pad_bottom = 16
        self._pad_top = 26

        self.bubble = Bubble()
        self.flip_lock = 0

        self._load_pose(self.pose_index, keep_pos=True)

        # 呼吸 / 抖动计时器
        self._anim_timer = QTimer(self)
        self._anim_timer.timeout.connect(self._on_anim)
        self._anim_timer.start(33)

        # 重力
        self._fall_timer = QTimer(self)
        self._fall_timer.timeout.connect(self._on_fall)
        self._fall_timer.start(16)

        # 空闲小动作
        self._idle_timer = QTimer(self)
        self._idle_timer.timeout.connect(self._on_idle)
        self._idle_timer.start(14000)

        self._squash_anim = QVariantAnimation(self)
        self._squash_anim.setDuration(420)
        self._squash_anim.setKeyValueAt(0.0, 0.0)
        self._squash_anim.setKeyValueAt(0.35, 1.0)
        self._squash_anim.setKeyValueAt(1.0, 0.0)
        self._squash_anim.valueChanged.connect(self._apply_squash)

        self._place_initially()

    # ---------- 素材 ----------
    def _load_pose(self, index: int, keep_pos: bool = True):
        old_center = self.geometry().center() if keep_pos and self.isVisible() else None
        self.pose_index = index % len(POSES)
        self.pix = QPixmap(res_path(POSES[self.pose_index][2]))
        if self.pix.isNull():
            self.pix = QPixmap(200, 200)
            self.pix.fill(QColor(250, 200, 60))
        self._relayout()
        if old_center is not None:
            self.move(old_center.x() - self.width() // 2, old_center.y() - self.height() // 2)
        self.update()

    def _relayout(self):
        # 横构图（睡觉、奔跑、躺平）限制宽度，避免换姿势时窗口突然变超宽
        target_h = 420 * self.scale
        aspect = self.pix.width() / max(1, self.pix.height())
        if aspect > 1.4:
            self.disp_w = max(1, int(target_h * 1.4))
            self.disp_h = max(1, int(self.disp_w / aspect))
        else:
            self.disp_h = max(40, int(target_h))
            self.disp_w = max(1, int(self.pix.width() * self.disp_h / max(1, self.pix.height())))
        self.setFixedSize(int(self.disp_w * 1.12) + self._pad_x * 2,
                          int(self.disp_h * 1.10) + self._pad_top + self._pad_bottom)

    def _place_initially(self):
        screen = QApplication.primaryScreen().availableGeometry()
        if "x" in self.cfg and "y" in self.cfg:
            x, y = int(self.cfg["x"]), int(self.cfg["y"])
        else:
            x = screen.right() - self.width() - 30
            y = screen.bottom() - self.height() + 6
        self.move(x, y)
        self._clamp_to_screen()
        if self.gravity:
            self._vy = 0.0
            self._falling = True

    def _clamp_to_screen(self):
        """保证整个窗口落在屏幕可用区域内。"""
        scr = self._screen_geo()
        x = min(max(self.x(), scr.left()), scr.right() + 1 - self.width())
        y = min(max(self.y(), scr.top() + 8), scr.bottom() + 1 - self.height())
        if (x, y) != (self.x(), self.y()):
            self.move(x, y)

    # ---------- 绘制 ----------
    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setRenderHint(QPainter.SmoothPixmapTransform)

        cx = self.width() / 2 + self._shake_x
        bottom = self.height() - self._pad_bottom
        w, h = float(self.disp_w), float(self.disp_h)

        # 脚下接触阴影（画在身体下沿外侧，避免被身体完全盖住）
        sw = w * 0.86 * max(0.55, self._sy)
        sh = max(7.0, h * 0.045)
        cy = bottom + sh * 0.15
        grad = QRadialGradient(QPointF(cx, cy), sw / 2)
        grad.setColorAt(0.0, QColor(70, 45, 0, 85))
        grad.setColorAt(0.55, QColor(70, 45, 0, 38))
        grad.setColorAt(1.0, QColor(70, 45, 0, 0))
        p.setPen(Qt.NoPen)
        p.setBrush(grad)
        p.drawEllipse(QPointF(cx, cy), sw / 2, sh)

        p.save()
        p.translate(cx, bottom)
        p.scale(self._facing * self._sx, self._sy)
        p.drawPixmap(QRectF(-w / 2, -h, w, h), self.pix, QRectF(self.pix.rect()))
        p.restore()

    # ---------- 动画 ----------
    def _on_anim(self):
        import math
        self._phase += 0.033
        breath = 1.0 + 0.012 * math.sin(self._phase * 2.1)
        base_sy = breath
        self._sy = base_sy * getattr(self, "_squash_sy", 1.0)
        self._sx = getattr(self, "_squash_sx", 1.0)
        if self._shake_x:
            self._shake_x *= 0.82
            if abs(self._shake_x) < 0.4:
                self._shake_x = 0.0
        self.update()
        if self.bubble.isVisible():
            self._follow_bubble()

    def _apply_squash(self, v: float):
        v = float(v)
        self._squash_sx = 1.0 + 0.085 * v
        self._squash_sy = 1.0 - 0.11 * v

    def _squash(self):
        self._squash_anim.stop()
        self._squash_anim.start()

    def _on_fall(self):
        if not self.gravity or self._dragging:
            return
        scr = self._screen_geo()
        floor = scr.bottom() + 1 - self.height() + self._pad_bottom // 2
        if self._falling or self.y() < floor:
            self._vy = min(self._vy + 1.15, 26.0)
            ny = int(self.y() + self._vy)
            if ny >= floor:
                ny = floor
                if self._vy > 7:
                    self._vy = -self._vy * 0.32
                    self._falling = True
                else:
                    self._vy = 0.0
                    if self._falling:
                        self._squash()
                    self._falling = False
            self.move(self.x(), ny)

    def _on_idle(self):
        r = random.random()
        if r < 0.40:
            self._load_pose(random.choice([i for i in range(len(POSES)) if i != self.pose_index]))
        elif r < 0.68:
            self._say(random.choice(LINES[POSES[self.pose_index][0]]), 3000)
        elif r < 0.76:
            self._say(random.choice(RARE_LINES), 3600)
        else:
            self._squash()
        self._idle_timer.setInterval(random.randint(12000, 22000))

    # ---------- 气泡 ----------
    def _say(self, text: str, msec: int = 3200):
        if not self.bubbles_on:
            return
        self.bubble.say(text, msec)
        self._follow_bubble()

    def _follow_bubble(self):
        scr = self._screen_geo()
        x = self.x() + self.width() // 2 - self.bubble.width() // 2
        x = min(max(x, scr.left() + 4), scr.right() + 1 - self.bubble.width() - 4)
        y = self.y() + self._pad_top - self.bubble.height() + 14
        if y < scr.top():
            y = self.y() + self.height() - self._pad_bottom - 10
        self.bubble.move(x, y)

    def _screen_geo(self):
        scr = QApplication.screenAt(self.geometry().center()) or QApplication.primaryScreen()
        return scr.availableGeometry()

    def showEvent(self, e):
        super().showEvent(e)
        self._clamp_to_screen()

    def moveEvent(self, e):
        super().moveEvent(e)
        if self.bubble.isVisible():
            self._follow_bubble()

    # ---------- 鼠标交互 ----------
    def mousePressEvent(self, e):
        if e.button() == Qt.LeftButton:
            self._dragging = True
            self._moved = False
            self._press_pos = e.globalPosition().toPoint()
            self._drag_off = self._press_pos - self.frameGeometry().topLeft()
            self.setCursor(Qt.ClosedHandCursor)
        e.accept()

    def mouseMoveEvent(self, e):
        if self._dragging:
            gp = e.globalPosition().toPoint()
            if (gp - self._press_pos).manhattanLength() > 3:
                self._moved = True
            self.move(gp - self._drag_off)
        e.accept()

    def mouseReleaseEvent(self, e):
        if e.button() == Qt.LeftButton and self._dragging:
            self._dragging = False
            self.setCursor(Qt.OpenHandCursor)
            if not self._moved:
                self._squash()
                self._say(random.choice(LINES["touch"]), 2600)
            elif self.gravity:
                self._falling = True
                self._vy = 0.0
            self._save_pos()
        e.accept()

    def mouseDoubleClickEvent(self, e):
        self._dragging = False
        self._load_pose(self.pose_index + 1)
        self._squash()
        self._say(random.choice(LINES[POSES[self.pose_index][0]]), 3000)
        e.accept()

    def wheelEvent(self, e):
        step = 0.06 if e.angleDelta().y() > 0 else -0.06
        self.set_scale(self.scale + step)
        e.accept()

    def contextMenuEvent(self, e):
        menu = QMenu()
        menu.setStyleSheet("QMenu{font-family:'Microsoft YaHei';font-size:13px;padding:6px;}"
                           "QMenu::item{padding:6px 26px 6px 20px;border-radius:4px;}"
                           "QMenu::item:selected{background:#FFE9A8;}")

        pose_menu = menu.addMenu("换个姿势")
        for i, (_, label, _) in enumerate(POSES):
            act = QAction(label, pose_menu, checkable=True)
            act.setChecked(i == self.pose_index)
            act.triggered.connect(lambda _c=False, i=i: self._change_pose(i))
            pose_menu.addAction(act)
        pose_menu.addSeparator()
        nd = pose_menu.addAction("随机一个")
        nd.triggered.connect(lambda: self._change_pose(random.randrange(len(POSES))))

        menu.addAction("摸摸头", self._pet_head)
        menu.addSeparator()

        size_menu = menu.addMenu("大小")
        for label, s in [("小 60%", 0.6), ("中 80%", 0.8), ("大 100%", 1.0), ("超大 130%", 1.3)]:
            act = QAction(label, size_menu, checkable=True)
            act.setChecked(abs(self.scale - s) < 0.02)
            act.triggered.connect(lambda _c=False, s=s: self.set_scale(s))
            size_menu.addAction(act)

        act = menu.addAction("掉到地上")
        act.triggered.connect(self._drop)

        act = menu.addAction("重力下落")
        act.setCheckable(True)
        act.setChecked(self.gravity)
        act.triggered.connect(lambda c: self._toggle_gravity(c))

        act = menu.addAction("说话气泡")
        act.setCheckable(True)
        act.setChecked(self.bubbles_on)
        act.triggered.connect(lambda c: self._toggle_bubbles(c))

        act = menu.addAction("总是最上层")
        act.setCheckable(True)
        act.setChecked(self.always_top)
        act.triggered.connect(lambda c: self._toggle_top(c))

        menu.addSeparator()
        act = menu.addAction("隐藏到托盘")
        act.triggered.connect(self._hide_to_tray)

        act = menu.addAction("退出")
        act.triggered.connect(QApplication.instance().quit)

        menu.exec(e.globalPos())

    # ---------- 菜单动作 ----------
    def _change_pose(self, i: int):
        self._load_pose(i)
        self._squash()
        self._say(random.choice(LINES[POSES[self.pose_index][0]]), 3000)
        self._save_all()

    def _pet_head(self):
        self._squash()
        self._shake_x = 6.0
        self._say(random.choice(LINES["touch"]), 2600)

    def set_scale(self, s: float):
        self.scale = max(0.45, min(1.6, round(s, 2)))
        self._relayout()
        scr = self._screen_geo()
        self.move(min(self.x(), scr.right() - self.width()),
                  min(self.y(), scr.bottom() - self.height()))
        self._save_all()

    def _drop(self):
        if not self._dragging:
            self._falling = True
            self._vy = 0.0

    def _toggle_gravity(self, c: bool):
        self.gravity = bool(c)
        if not c:
            self._falling = False
            self._vy = 0.0
        else:
            self._drop()
        self._save_all()

    def _toggle_bubbles(self, c: bool):
        self.bubbles_on = bool(c)
        if not c:
            self.bubble.hide()
        self._save_all()

    def _toggle_top(self, c: bool):
        self.always_top = bool(c)
        flags = self.windowFlags()
        if c:
            flags |= Qt.WindowStaysOnTopHint
        else:
            flags &= ~Qt.WindowStaysOnTopHint
        self.setWindowFlags(flags)
        self.show()
        self._save_all()

    def _hide_to_tray(self):
        self.bubble.hide()
        self.hide()

    # ---------- 配置 ----------
    def _save_pos(self):
        self._save_all()

    def _save_all(self):
        save_config({
            "x": self.x(), "y": self.y(),
            "scale": self.scale, "pose": self.pose_index,
            "gravity": self.gravity, "bubbles": self.bubbles_on,
            "on_top": self.always_top,
        })


class App:
    def __init__(self, argv):
        self.qapp = QApplication(argv)
        self.qapp.setQuitOnLastWindowClosed(False)
        self.qapp.setApplicationName(APP_NAME)

        cfg = load_config()
        self.pet = Pet(cfg)
        self.pet.show()

        icon = QIcon(res_path("assets/icon.png"))
        self.qapp.setWindowIcon(icon)

        self.tray = QSystemTrayIcon(icon)
        self.tray.setToolTip(APP_NAME)
        menu = QMenu()
        menu.setStyleSheet("QMenu{font-family:'Microsoft YaHei';font-size:13px;padding:6px;}"
                           "QMenu::item{padding:6px 26px 6px 20px;border-radius:4px;}"
                           "QMenu::item:selected{background:#FFE9A8;}")
        menu.addAction("显示 / 隐藏", self.toggle_visible)
        menu.addAction("摸摸头", lambda: (self.pet.show(), self.pet._pet_head()))
        menu.addSeparator()
        auto = QAction("开机自动启动", menu, checkable=True)
        auto.setChecked(autostart_enabled())
        auto.triggered.connect(self.toggle_autostart)
        menu.addAction(auto)
        menu.addSeparator()
        menu.addAction("退出", self.quit)
        self.tray.setContextMenu(menu)
        self.tray.activated.connect(self._tray_clicked)
        self.tray.show()

        QTimer.singleShot(900, self.welcome)

    def welcome(self):
        self.pet._say("汪！我是线条小狗", 3800)

    def _tray_clicked(self, reason):
        if reason == QSystemTrayIcon.Trigger:
            self.toggle_visible()

    def toggle_visible(self):
        if self.pet.isVisible():
            self.pet._hide_to_tray()
        else:
            self.pet.show()
            self.pet.raise_()

    def toggle_autostart(self, c: bool):
        set_autostart(c)

    def quit(self):
        self.pet._save_all()
        self.tray.hide()
        self.qapp.quit()

    def run(self):
        return self.qapp.exec()


def main():
    # 只允许一个实例
    try:
        ctypes.windll.kernel32.CreateMutexW(None, False, "LineDogDesktopPetMutex")
        if ctypes.windll.kernel32.GetLastError() == 183:
            return
    except Exception:
        pass

    app = App(sys.argv)
    sys.exit(app.run())


if __name__ == "__main__":
    main()
