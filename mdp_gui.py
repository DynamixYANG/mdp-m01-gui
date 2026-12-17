#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""MDP-M01 GUI: a PyQt5 front end for Miniware MDP-M01 / MDP-P906 power supplies.

Every device access goes through the unmodified ``mdp_control.py`` from
Zubax/miniware_mdp_control (``MDPController.read_status`` / ``apply``), and the
batch box uses that module's CLI command parser. The look follows
ElluIFX/MDP-P906-Controller: dark Material theme, LCD readouts, dual live plots.
"""

from __future__ import annotations

import csv
import json
import os
import queue
import sys
import time
from collections import deque
from dataclasses import dataclass

import numpy as np
import pyqtgraph as pg
import qdarktheme
from PyQt5 import QtCore, QtGui, QtWidgets
from serial.tools import list_ports

import mdp_control as mdp

APP_DIR = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
APP_TITLE = "MDP-M01 数控电源上位机"
APP_VERSION = "1.0.0"
SETTINGS_FILE = os.path.join(os.path.expanduser("~"), ".config", "mdp_m01_gui.json")
BUFFER_LEN = 20000

LCD_COLORS = {
    "dark": {
        "voltage": "#ff8a65",
        "current": "#4dd0e1",
        "power": "#ffd54f",
        "avg_power": "#ffd54f",
        "energy": "#aed581",
        "resistance": "#ce93d8",
        "line1": "#ff7043",
        "line2": "#26c6da",
        "green": "#69f0ae",
        "red": "#ff5252",
        "yellow": "#ffd740",
        "muted": "#8a8f98",
    },
    "light": {
        "voltage": "#d84315",
        "current": "#00838f",
        "power": "#b28704",
        "avg_power": "#b28704",
        "energy": "#558b2f",
        "resistance": "#7b1fa2",
        "line1": "#e64a19",
        "line2": "#00838f",
        "green": "#2e7d32",
        "red": "#c62828",
        "yellow": "#b28704",
        "muted": "#6b6f76",
    },
}


# --------------------------------------------------------------------------- i18n
# Chinese is the source language; English strings are looked up here.
LANG = "zh"
LANGUAGES = {"zh": "中文", "en": "English"}
EN = {
    "MDP-M01 数控电源上位机": "MDP-M01 Power Supply Controller",
    "读取状态": "Read status",
    "CH{ch}\n离线": "CH{ch}\nOffline",
    "MDP 浮窗": "MDP Mini View",
    "电压 U": "Voltage U",
    "电流 I": "Current I",
    "功率 P": "Power P",
    "电压": "Voltage",
    "电流": "Current",
    "功率": "Power",
    "电压 (V)": "Voltage (V)",
    "功率 (W)": "Power (W)",
    "平均功率": "Avg Power",
    "电流 (A)": "Current (A)",
    "能量 (J)": "Energy (J)",
    "负载阻值": "Load (Ω)",
    "通道选择 / CHANNEL": "CHANNEL",
    "输出设定 / OUTPUT": "OUTPUT",
    "输出状态": "Output",
    "设定电压": "Set Voltage",
    "设定电流": "Set Current",
    "设定功率 {p} W / 300 W": "Set power {p} W / 300 W",
    " 超出 300 W 限制": " exceeds 300 W limit",
    "（未应用）": " (not applied)",
    "应用设定": "Apply",
    "读回设定": "Revert",
    "批量命令 / BATCH": "BATCH COMMAND",
    "执行": "Run",
    "与 mdp-control 命令行语法相同，整批校验后先关后设再开": (
        "Same syntax as the mdp-control CLI; the whole batch is validated, then off → setpoints → on"
    ),
    "系统状态 / SYSTEM STATE": "SYSTEM STATE",
    "串口（自动检测 = 按 Miniware / 0416:DC01 识别）": "Serial port (Auto = match Miniware / 0416:DC01)",
    "刷新": "Refresh",
    "超时 ": "Timeout ",
    "切换主题": "Theme",
    "未连接": "Disconnected",
    "已连接": "Connected",
    "连接 / 断开": "Connect / Disconnect",
    "数据波形 / LINE CHART": "LINE CHART",
    "显示数据:": "Show:",
    "时间窗:": "Window:",
    "全部": "All",
    "录制": "Record",
    "停止": "Stop",
    "导出": "Export",
    "导出当前六通道状态（与 mdp-control --json status 相同格式）": (
        "Export the six-channel status (same format as mdp-control --json status)"
    ),
    "适应": "Fit",
    "保持": "Hold",
    "清空": "Clear",
    "浮窗": "Float",
    "就绪": "Ready",
    "自动检测": "Auto detect",
    "断开中…": "Disconnecting…",
    "连接中…": "Connecting…",
    "已连接 {port}": "Connected to {port}",
    "连接": "Connection",
    "连接失败/断开: {reason}": "Connection failed/lost: {reason}",
    "已断开": "Disconnected",
    "-  离线  -": "-  OFFLINE  -",
    "M01 选中 CH{n}": "M01 selected CH{n}",
    "CH{n} 离线": "CH{n} offline",
    " [已锁定: 仅允许关闭输出]": " [LOCKED: output can only be turned off]",
    "确认打开输出": "Confirm output ON",
    "打开输出会给所连接的负载上电。请确认设定值、极性、接线和负载无误。": (
        "Turning the output on energizes the connected load. Check setpoints, polarity, wiring and load first."
    ),
    "执行中: {label}": "Running: {label}",
    "打开 CH{n} 输出？": "Turn CH{n} output on?",
    "命令错误": "Invalid command",
    "该批命令会打开 CH{chs} 输出：": "This batch turns on CH{chs}:",
    "完成: {label}": "Done: {label}",
    "失败: {label}: {err}": "Failed: {label}: {err}",
    "执行失败": "Command failed",
    "CH{n} 暂无数据（通道离线）": "CH{n}: no data (channel offline)",
    "导出数据": "Export data",
    "导出状态": "Export status",
    "已导出 {path}": "Exported {path}",
    "录制已保存 {path}": "Recording saved to {path}",
    "录制到文件": "Record to file",
    "录制中 → {path}": "Recording → {path}",
    "语言": "Language",
}


def tr(text: str) -> str:
    """Translate a Chinese UI string into the active language."""
    if LANG == "en":
        return EN.get(text, text)
    return text


# --------------------------------------------------------------------------- settings
def load_settings() -> dict:
    try:
        with open(SETTINGS_FILE, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


def save_settings(data: dict) -> None:
    try:
        os.makedirs(os.path.dirname(SETTINGS_FILE), exist_ok=True)
        with open(SETTINGS_FILE, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
    except OSError:
        pass


# --------------------------------------------------------------------------- worker
@dataclass
class _Job:
    commands: tuple
    label: str


class DeviceWorker(QtCore.QThread):
    """Owns the serial port. Polls status and runs queued apply() batches.

    All device I/O is done through mdp_control.MDPController exactly as the CLI
    does, so validation, safe on/off ordering and confirmation are preserved.
    """

    connected = QtCore.pyqtSignal(str)
    disconnected = QtCore.pyqtSignal(str)
    status = QtCore.pyqtSignal(object, float)
    job_done = QtCore.pyqtSignal(str, bool, str)

    def __init__(self, port: str | None, timeout: float) -> None:
        super().__init__()
        self.port = port
        self.timeout = timeout
        self._jobs: queue.Queue[_Job] = queue.Queue()
        self._running = True
        self.latest: mdp.Status | None = None
        self.port_name = ""

    def submit(self, commands, label: str) -> None:
        self._jobs.put(_Job(tuple(commands), label))

    def stop(self) -> None:
        self._running = False

    def run(self) -> None:  # noqa: C901
        reason = ""
        try:
            controller = mdp.MDPController(port=self.port, timeout=self.timeout)
            with controller as ctl:
                self.port_name = ctl.port
                self.connected.emit(ctl.port)
                while self._running:
                    try:
                        job = self._jobs.get_nowait()
                    except queue.Empty:
                        job = None
                    if job is not None:
                        try:
                            st = ctl.apply(job.commands)
                            self.latest = st
                            self.status.emit(st, time.monotonic())
                            self.job_done.emit(job.label, True, "")
                        except mdp.MDPConnectionError:
                            raise
                        except mdp.MDPError as exc:
                            self.job_done.emit(job.label, False, str(exc))
                        continue
                    try:
                        st = ctl.read_status()
                    except mdp.MDPCommandTimeoutError as exc:
                        self.job_done.emit(tr("读取状态"), False, str(exc))
                        continue
                    self.latest = st
                    self.status.emit(st, time.monotonic())
        except mdp.MDPError as exc:
            reason = str(exc)
        except Exception as exc:  # pragma: no cover - defensive
            reason = f"{type(exc).__name__}: {exc}"
        self.disconnected.emit(reason)


# --------------------------------------------------------------------------- widgets
def panel_title(text: str) -> QtWidgets.QLabel:
    lab = QtWidgets.QLabel(text)
    lab.setAlignment(QtCore.Qt.AlignCenter)
    lab.setObjectName("panelTitle")
    return lab


class Panel(QtWidgets.QFrame):
    def __init__(self, title: str | None = None, parent=None) -> None:
        super().__init__(parent)
        self.setObjectName("panel")
        self.setFrameShape(QtWidgets.QFrame.StyledPanel)
        self.lay = QtWidgets.QVBoxLayout(self)
        self.lay.setContentsMargins(10, 8, 10, 10)
        self.lay.setSpacing(6)
        if title:
            self.lay.addWidget(panel_title(title))


class Lcd(QtWidgets.QLCDNumber):
    def __init__(self, digits: int = 6) -> None:
        super().__init__(digits)
        self.setSegmentStyle(QtWidgets.QLCDNumber.Flat)
        self.setFrameShape(QtWidgets.QFrame.StyledPanel)
        self.setObjectName("lcd")
        self.setMinimumHeight(64)
        self.setSizePolicy(QtWidgets.QSizePolicy.Expanding, QtWidgets.QSizePolicy.Expanding)
        self._digits = digits

    def show_value(self, value: float | None) -> None:
        if value is None or not np.isfinite(value):
            self.display("--")
            return
        digits = self._digits
        whole = len(str(int(abs(value)))) if abs(value) >= 1 else 1
        decimals = max(0, digits - whole - 1)
        text = f"{value:.{decimals}f}"
        if len(text.replace(".", "")) > digits:
            text = f"{value:.0f}"
        self.display(text)


class ChannelButton(QtWidgets.QPushButton):
    def __init__(self, ch: int) -> None:
        super().__init__()
        self.ch = ch
        self.setCheckable(True)
        self.setMinimumHeight(46)
        self.setObjectName("chButton")
        self.set_info(None)

    def set_info(self, st: mdp.ChannelStatus | None) -> None:
        if st is None or not st.online:
            self.setText(tr("CH{ch}\n离线").format(ch=self.ch))
            self.setProperty("state", "offline")
        else:
            out = st.mode if st.output_enabled else "OFF"
            self.setText(f"CH{self.ch} {st.machine}\n{st.voltage:.2f}V {out}")
            self.setProperty("state", "on" if st.output_enabled else "online")
        self.style().unpolish(self)
        self.style().polish(self)


class FloatWindow(QtWidgets.QWidget):
    """Always-on-top mini readout (浮窗)."""

    def __init__(self) -> None:
        super().__init__(None, QtCore.Qt.Tool | QtCore.Qt.WindowStaysOnTopHint)
        self.setWindowTitle(tr("MDP 浮窗"))
        lay = QtWidgets.QGridLayout(self)
        lay.setContentsMargins(10, 8, 10, 8)
        self.title = QtWidgets.QLabel("MDP-M01")
        lay.addWidget(self.title, 0, 0)
        self.labels = {}
        for row, (key, name) in enumerate((("v", tr("电压 U")), ("i", tr("电流 I")), ("p", tr("功率 P"))), start=1):
            head = QtWidgets.QLabel(name)
            val = QtWidgets.QLabel("--")
            f = val.font()
            f.setPointSize(16)
            val.setFont(f)
            lay.addWidget(head, row * 2 - 1, 0)
            lay.addWidget(val, row * 2, 0)
            self.labels[key] = (head, val)

    def set_colors(self, colors: dict) -> None:
        for key, ckey in (("v", "voltage"), ("i", "current"), ("p", "power")):
            for w in self.labels[key]:
                w.setStyleSheet(f"color: {colors[ckey]}")

    def update_values(self, ch: int, st: mdp.ChannelStatus | None) -> None:
        self.title.setText(f"MDP-M01  CH{ch}")
        if st is None or not st.online:
            for _, val in self.labels.values():
                val.setText("--")
            return
        self.labels["v"][1].setText(f"{st.voltage:06.3f} V")
        self.labels["i"][1].setText(f"{st.current:06.3f} A")
        self.labels["p"][1].setText(f"{st.power:06.3f} W")


# --------------------------------------------------------------------------- data
class ChannelHistory:
    def __init__(self) -> None:
        self.t = deque(maxlen=BUFFER_LEN)
        self.v = deque(maxlen=BUFFER_LEN)
        self.i = deque(maxlen=BUFFER_LEN)
        self.p = deque(maxlen=BUFFER_LEN)
        self.energy = 0.0
        self.energy_t = 0.0
        self._last_t: float | None = None

    def add(self, t: float, st: mdp.ChannelStatus) -> None:
        if self._last_t is not None and st.output_enabled:
            dt = t - self._last_t
            if 0 < dt < 5:
                self.energy += st.power * dt
                self.energy_t += dt
        self._last_t = t
        self.t.append(t)
        self.v.append(st.voltage)
        self.i.append(st.current)
        self.p.append(st.power)

    def clear(self) -> None:
        self.__init__()

    @property
    def avg_power(self) -> float:
        return self.energy / self.energy_t if self.energy_t > 0 else 0.0


# --------------------------------------------------------------------------- main window
class MainWindow(QtWidgets.QMainWindow):
    SERIES = {"v": ("电压", "V"), "i": ("电流", "A"), "p": ("功率", "W")}

    def __init__(self) -> None:
        super().__init__()
        self.settings = load_settings()
        self.theme = self.settings.get("theme", "dark")
        self.worker: DeviceWorker | None = None
        self.status: mdp.Status | None = None
        self.port_name = ""
        self.channel = int(self.settings.get("channel", 1))
        self.history = {ch: ChannelHistory() for ch in range(1, 7)}
        self.t0 = time.monotonic()
        self.rate_times: deque[float] = deque(maxlen=20)
        self.setpoint_dirty = False
        self.hold = False
        self.recording = None  # (file, csv.writer)
        self.float_window: FloatWindow | None = None
        self.err_count = 0
        self.poll_count = 0

        self.setWindowTitle(tr(APP_TITLE))
        self.resize(1600, 1000)
        self._build_ui()
        self.apply_theme(self.theme)
        self.refresh_ports()
        self.select_channel(self.channel)
        self.update_conn_ui(False)

        self.plot_timer = QtCore.QTimer(self)
        self.plot_timer.timeout.connect(self.update_plots)
        self.plot_timer.start(200)

        if self.settings.get("autoconnect", True):
            QtCore.QTimer.singleShot(300, self.toggle_connection)

    # ------------------------------------------------------------------ UI build
    def _build_ui(self) -> None:
        central = QtWidgets.QWidget()
        self.setCentralWidget(central)
        root = QtWidgets.QVBoxLayout(central)
        root.setContentsMargins(10, 10, 10, 10)
        root.setSpacing(8)

        # --- LCD panel -------------------------------------------------------
        lcd_panel = Panel()
        grid = QtWidgets.QGridLayout()
        grid.setHorizontalSpacing(14)
        grid.setVerticalSpacing(8)
        lcd_panel.lay.addLayout(grid)
        self.lcds: dict[str, Lcd] = {}
        self.lcd_labels: dict[str, QtWidgets.QLabel] = {}
        cells = [
            ("voltage", tr("电压 (V)"), 0, 0),
            ("power", tr("功率 (W)"), 0, 1),
            ("avg_power", tr("平均功率"), 0, 2),
            ("current", tr("电流 (A)"), 1, 0),
            ("energy", tr("能量 (J)"), 1, 1),
            ("resistance", tr("负载阻值"), 1, 2),
        ]
        for key, text, r, c in cells:
            lab = QtWidgets.QLabel(text)
            lab.setObjectName("lcdLabel")
            lcd = Lcd(6)
            grid.addWidget(lab, r, c * 2)
            grid.addWidget(lcd, r, c * 2 + 1)
            grid.setColumnStretch(c * 2 + 1, 1)
            self.lcds[key] = lcd
            self.lcd_labels[key] = lab
        lcd_panel.setSizePolicy(QtWidgets.QSizePolicy.Preferred, QtWidgets.QSizePolicy.Fixed)
        lcd_panel.setFixedHeight(180)
        root.addWidget(lcd_panel)

        body = QtWidgets.QHBoxLayout()
        body.setSpacing(8)
        root.addLayout(body, 1)

        # --- left column -----------------------------------------------------
        left = QtWidgets.QVBoxLayout()
        left.setSpacing(8)
        left_w = QtWidgets.QWidget()
        left_w.setLayout(left)
        left_w.setFixedWidth(360)
        left.setContentsMargins(0, 0, 0, 0)
        body.addWidget(left_w)

        # channel selector
        ch_panel = Panel(tr("通道选择 / CHANNEL"))
        ch_grid = QtWidgets.QGridLayout()
        ch_grid.setSpacing(6)
        self.ch_group = QtWidgets.QButtonGroup(self)
        self.ch_group.setExclusive(True)
        self.ch_buttons: dict[int, ChannelButton] = {}
        for ch in range(1, 7):
            b = ChannelButton(ch)
            self.ch_group.addButton(b, ch)
            ch_grid.addWidget(b, (ch - 1) // 3, (ch - 1) % 3)
            self.ch_buttons[ch] = b
        self.ch_group.buttonClicked.connect(lambda b: self.select_channel(b.ch))
        ch_panel.lay.addLayout(ch_grid)
        left.addWidget(ch_panel)

        # output settings
        out_panel = Panel(tr("输出设定 / OUTPUT"))
        form = QtWidgets.QGridLayout()
        form.setHorizontalSpacing(10)
        form.setVerticalSpacing(8)
        form.addWidget(QtWidgets.QLabel(tr("输出状态")), 0, 0)
        out_row = QtWidgets.QHBoxLayout()
        self.chk_output = QtWidgets.QCheckBox()
        self.chk_output.clicked.connect(self.on_output_clicked)
        self.lbl_mode = QtWidgets.QLabel("-  --  -")
        self.lbl_mode.setObjectName("modeLabel")
        self.lbl_mode.setAlignment(QtCore.Qt.AlignCenter)
        out_row.addWidget(self.chk_output)
        out_row.addWidget(self.lbl_mode, 1)
        form.addLayout(out_row, 0, 1)

        form.addWidget(QtWidgets.QLabel(tr("设定电压")), 1, 0)
        self.spin_v = QtWidgets.QDoubleSpinBox()
        self.spin_v.setRange(0.0, mdp._P906_MAX_VOLTAGE)
        self.spin_v.setDecimals(3)
        self.spin_v.setSingleStep(0.1)
        self.spin_v.setSuffix(" V")
        form.addWidget(self.spin_v, 1, 1)
        form.addWidget(QtWidgets.QLabel(tr("设定电流")), 2, 0)
        self.spin_i = QtWidgets.QDoubleSpinBox()
        self.spin_i.setRange(0.0, mdp._P906_MAX_CURRENT)
        self.spin_i.setDecimals(3)
        self.spin_i.setSingleStep(0.05)
        self.spin_i.setSuffix(" A")
        form.addWidget(self.spin_i, 2, 1)
        for sp in (self.spin_v, self.spin_i):
            sp.setKeyboardTracking(False)
            sp.valueChanged.connect(self.on_setpoint_edited)
            sp.lineEdit().textEdited.connect(self.on_setpoint_edited)
        form.setColumnStretch(1, 1)
        out_panel.lay.addLayout(form)

        self.bar_power = QtWidgets.QProgressBar()
        self.bar_power.setRange(0, 1000)
        self.bar_power.setTextVisible(False)
        self.bar_power.setFixedHeight(8)
        self.bar_power.setObjectName("powerBar")
        out_panel.lay.addWidget(self.bar_power)
        self.lbl_power_hint = QtWidgets.QLabel(tr("设定功率 {p} W / 300 W").format(p="0.0"))
        self.lbl_power_hint.setAlignment(QtCore.Qt.AlignCenter)
        self.lbl_power_hint.setObjectName("hint")
        out_panel.lay.addWidget(self.lbl_power_hint)

        btn_row = QtWidgets.QHBoxLayout()
        self.btn_apply = QtWidgets.QPushButton(tr("应用设定"))
        self.btn_apply.clicked.connect(self.on_apply_setpoints)
        self.btn_revert = QtWidgets.QPushButton(tr("读回设定"))
        self.btn_revert.clicked.connect(self.revert_setpoints)
        btn_row.addWidget(self.btn_apply)
        btn_row.addWidget(self.btn_revert)
        out_panel.lay.addLayout(btn_row)
        left.addWidget(out_panel)

        # batch commands (CLI syntax)
        batch_panel = Panel(tr("批量命令 / BATCH"))
        self.edit_batch = QtWidgets.QLineEdit()
        self.edit_batch.setPlaceholderText("ch1 9V 750mA on ch2 off  |  status")
        self.edit_batch.returnPressed.connect(self.on_batch)
        b_row = QtWidgets.QHBoxLayout()
        b_row.addWidget(self.edit_batch, 1)
        self.btn_batch = QtWidgets.QPushButton(tr("执行"))
        self.btn_batch.clicked.connect(self.on_batch)
        b_row.addWidget(self.btn_batch)
        batch_panel.lay.addLayout(b_row)
        hint = QtWidgets.QLabel(tr("与 mdp-control 命令行语法相同，整批校验后先关后设再开"))
        hint.setObjectName("hint")
        hint.setWordWrap(True)
        batch_panel.lay.addWidget(hint)
        left.addWidget(batch_panel)

        # system state
        sys_panel = Panel(tr("系统状态 / SYSTEM STATE"))
        sg = QtWidgets.QGridLayout()
        sg.setVerticalSpacing(2)
        self.sys_labels = {}
        for idx, key in enumerate(("rate", "machine", "error", "input", "lock", "temp", "selected", "port")):
            lab = QtWidgets.QLabel("--")
            lab.setObjectName("sysLabel")
            lab.setAlignment(QtCore.Qt.AlignCenter)
            sg.addWidget(lab, idx // 2, idx % 2)
            self.sys_labels[key] = lab
        sys_panel.lay.addLayout(sg)
        left.addWidget(sys_panel)
        left.addStretch(1)

        # connection
        conn_panel = Panel()
        cg = QtWidgets.QGridLayout()
        cg.setSpacing(6)
        self.combo_port = QtWidgets.QComboBox()
        self.combo_port.setToolTip(tr("串口（自动检测 = 按 Miniware / 0416:DC01 识别）"))
        btn_refresh = QtWidgets.QPushButton(tr("刷新"))
        btn_refresh.clicked.connect(self.refresh_ports)
        self.spin_timeout = QtWidgets.QDoubleSpinBox()
        self.spin_timeout.setRange(0.5, 30.0)
        self.spin_timeout.setSingleStep(0.5)
        self.spin_timeout.setDecimals(1)
        self.spin_timeout.setPrefix(tr("超时 "))
        self.spin_timeout.setSuffix(" s")
        self.spin_timeout.setValue(float(self.settings.get("timeout", 3.0)))
        cg.addWidget(self.combo_port, 0, 0, 1, 2)
        cg.addWidget(btn_refresh, 0, 2)
        cg.addWidget(self.spin_timeout, 1, 0)
        self.btn_theme = QtWidgets.QPushButton(tr("切换主题"))
        self.btn_theme.clicked.connect(lambda: self.apply_theme("light" if self.theme == "dark" else "dark"))
        cg.addWidget(self.btn_theme, 1, 1)
        self.combo_lang = QtWidgets.QComboBox()
        self.combo_lang.setToolTip(tr("语言"))
        for code, name in LANGUAGES.items():
            self.combo_lang.addItem(name, code)
        self.combo_lang.setCurrentIndex(self.combo_lang.findData(LANG))
        self.combo_lang.currentIndexChanged.connect(self.on_language_changed)
        cg.addWidget(self.combo_lang, 1, 2)
        self.lbl_conn = QtWidgets.QLabel(tr("未连接"))
        self.lbl_conn.setAlignment(QtCore.Qt.AlignCenter)
        self.lbl_conn.setObjectName("connLabel")
        self.btn_conn = QtWidgets.QPushButton(tr("连接 / 断开"))
        self.btn_conn.clicked.connect(self.toggle_connection)
        cg.addWidget(self.lbl_conn, 2, 0)
        cg.addWidget(self.btn_conn, 2, 1, 1, 2)
        conn_panel.lay.addLayout(cg)
        left.addWidget(conn_panel)

        # --- chart column ----------------------------------------------------
        chart = Panel(tr("数据波形 / LINE CHART"))
        tb = QtWidgets.QHBoxLayout()
        tb.setSpacing(6)
        tb.addWidget(QtWidgets.QLabel(tr("显示数据:")))
        self.combo_s1 = QtWidgets.QComboBox()
        self.combo_s2 = QtWidgets.QComboBox()
        for cb, default in ((self.combo_s1, "v"), (self.combo_s2, "i")):
            for key, (name, _unit) in self.SERIES.items():
                cb.addItem(tr(name), key)
            cb.setCurrentIndex(cb.findData(default))
            cb.currentTextChanged.connect(self.on_series_changed)
            tb.addWidget(cb)
        tb.addWidget(QtWidgets.QLabel(tr("时间窗:")))
        self.combo_window = QtWidgets.QComboBox()
        self.combo_window.addItems(["30 s", "60 s", "5 min", "30 min", tr("全部")])
        self.combo_window.setCurrentText("60 s")
        tb.addWidget(self.combo_window)
        self.lbl_rate = QtWidgets.QLabel("0.0Hz")
        self.lbl_rate.setMinimumWidth(60)
        tb.addWidget(self.lbl_rate)
        tb.addStretch(1)
        self.btn_record = QtWidgets.QPushButton(tr("录制"))
        self.btn_record.setCheckable(True)
        self.btn_record.clicked.connect(self.toggle_record)
        btn_export = QtWidgets.QPushButton(tr("导出"))
        btn_export.clicked.connect(self.export_csv)
        btn_json = QtWidgets.QPushButton("JSON")
        btn_json.setToolTip(tr("导出当前六通道状态（与 mdp-control --json status 相同格式）"))
        btn_json.clicked.connect(self.export_json)
        btn_fit = QtWidgets.QPushButton(tr("适应"))
        btn_fit.clicked.connect(self.fit_plots)
        self.btn_hold = QtWidgets.QPushButton(tr("保持"))
        self.btn_hold.setCheckable(True)
        self.btn_hold.toggled.connect(lambda on: setattr(self, "hold", on))
        btn_clear = QtWidgets.QPushButton(tr("清空"))
        btn_clear.clicked.connect(self.clear_history)
        btn_float = QtWidgets.QPushButton(tr("浮窗"))
        btn_float.clicked.connect(self.toggle_float)
        for b in (self.btn_record, btn_export, btn_json, btn_fit, self.btn_hold, btn_clear, btn_float):
            b.setObjectName("toolButton")
            tb.addWidget(b)
        chart.lay.addLayout(tb)

        pg.setConfigOptions(antialias=True)
        self.plot1 = pg.PlotWidget()
        self.plot2 = pg.PlotWidget()
        self.plot2.setXLink(self.plot1)
        self.curve1 = self.plot1.plot([], [])
        self.curve2 = self.plot2.plot([], [])
        for p in (self.plot1, self.plot2):
            p.showGrid(x=True, y=True, alpha=0.25)
            p.setMouseEnabled(x=True, y=True)
            p.getPlotItem().setContentsMargins(4, 4, 8, 4)
            chart.lay.addWidget(p, 1)
        self.lbl_stats = QtWidgets.QLabel("--")
        self.lbl_stats.setAlignment(QtCore.Qt.AlignCenter)
        self.lbl_stats.setObjectName("stats")
        chart.lay.addWidget(self.lbl_stats)
        body.addWidget(chart, 1)

        self.statusBar().showMessage(tr("就绪"))
        self.on_series_changed()

    # ------------------------------------------------------------------ theme
    def apply_theme(self, theme: str) -> None:
        self.theme = theme
        c = LCD_COLORS[theme]
        dark = theme == "dark"
        panel_bg = "rgba(255,255,255,0.03)" if dark else "rgba(0,0,0,0.025)"
        border = "rgba(255,255,255,0.10)" if dark else "rgba(0,0,0,0.12)"
        lcd_bg = "#16171b" if dark else "#f3f4f6"
        qss = f"""
            QFrame#panel {{ background: {panel_bg}; border: 1px solid {border}; border-radius: 6px; }}
            QLabel#panelTitle {{ font-size: 15px; padding: 2px 0 4px 0; }}
            QLabel#lcdLabel {{ font-size: 22px; padding: 0 6px; }}
            QLCDNumber#lcd {{ background: {lcd_bg}; border: 1px solid {border}; border-radius: 4px; }}
            QLabel#modeLabel {{ border: 1px solid {border}; border-radius: 4px; padding: 4px; font-size: 15px; }}
            QLabel#hint {{ color: {c['muted']}; font-size: 12px; }}
            QLabel#sysLabel {{ font-size: 13px; padding: 1px; }}
            QLabel#stats {{ font-size: 14px; padding: 4px; }}
            QPushButton#toolButton {{ padding: 4px 10px; }}
            QPushButton#chButton {{ text-align: center; font-size: 14px; }}
            QPushButton#chButton[state="offline"] {{ color: {c['muted']}; }}
            QPushButton#chButton[state="on"] {{ color: {c['green']}; }}
            QProgressBar#powerBar {{ border: 1px solid {border}; border-radius: 4px; background: transparent; }}
            QProgressBar#powerBar::chunk {{ background: {c['voltage']}; border-radius: 3px; }}
        """
        qdarktheme.setup_theme(theme, additional_qss=qss)
        fg = "#d0d3d8" if dark else "#303236"
        for p in (self.plot1, self.plot2):
            p.setBackground(None)
            for ax in ("left", "bottom"):
                p.getAxis(ax).setPen(pg.mkPen(fg))
                p.getAxis(ax).setTextPen(pg.mkPen(fg))
        for key, lcd in self.lcds.items():
            lcd.setStyleSheet(f"color: {c[key]};")
        self.update_pens()
        if self.float_window is not None:
            self.float_window.set_colors(c)
        self.settings["theme"] = theme
        save_settings(self.settings)

    def update_pens(self) -> None:
        c = LCD_COLORS[self.theme]
        self.curve1.setPen(pg.mkPen(c["line1"], width=1.6))
        self.curve2.setPen(pg.mkPen(c["line2"], width=1.6))

    # ------------------------------------------------------------------ connection
    def refresh_ports(self) -> None:
        current = self.combo_port.currentData()
        self.combo_port.clear()
        self.combo_port.addItem(tr("自动检测"), None)
        for p in sorted(list_ports.comports(), key=lambda x: x.device):
            desc = p.description if p.description and p.description != "n/a" else ""
            tag = " ★M01" if (p.vid == 0x0416 and p.pid == 0xDC01) else ""
            self.combo_port.addItem(f"{p.device} {desc}{tag}".strip(), p.device)
        want = current or self.settings.get("port")
        idx = self.combo_port.findData(want) if want else 0
        self.combo_port.setCurrentIndex(max(idx, 0))

    def toggle_connection(self) -> None:
        if self.worker is not None:
            self.worker.stop()
            self.btn_conn.setEnabled(False)
            self.lbl_conn.setText(tr("断开中…"))
            return
        port = self.combo_port.currentData()
        timeout = self.spin_timeout.value()
        self.settings.update(port=port, timeout=timeout)
        save_settings(self.settings)
        self.worker = DeviceWorker(port, timeout)
        self.worker.connected.connect(self.on_connected)
        self.worker.disconnected.connect(self.on_disconnected)
        self.worker.status.connect(self.on_status)
        self.worker.job_done.connect(self.on_job_done)
        self.lbl_conn.setText(tr("连接中…"))
        self.btn_conn.setEnabled(False)
        self.worker.start()

    def on_connected(self, port: str) -> None:
        self.port_name = port
        self.err_count = 0
        self.poll_count = 0
        self.update_conn_ui(True)
        self.statusBar().showMessage(tr("已连接 {port}").format(port=port))

    def on_disconnected(self, reason: str) -> None:
        if self.worker is not None:
            self.worker.wait(2000)
        self.worker = None
        self.update_conn_ui(False)
        if reason:
            self.statusBar().showMessage(tr("连接失败/断开: {reason}").format(reason=reason))
            QtWidgets.QMessageBox.warning(self, tr("连接"), reason)
        else:
            self.statusBar().showMessage(tr("已断开"))

    def update_conn_ui(self, connected: bool) -> None:
        c = LCD_COLORS[self.theme]
        self.btn_conn.setEnabled(True)
        self.lbl_conn.setText(tr("已连接") if connected else tr("未连接"))
        self.lbl_conn.setStyleSheet(f"color: {c['green'] if connected else c['muted']}")
        self.combo_port.setEnabled(not connected)
        self.spin_timeout.setEnabled(not connected)
        for w in (self.btn_apply, self.btn_batch, self.chk_output, self.edit_batch):
            w.setEnabled(connected)
        if not connected:
            self.sys_labels["port"].setText("NO PORT")

    # ------------------------------------------------------------------ status
    def on_status(self, st: mdp.Status, t: float) -> None:
        self.status = st
        self.poll_count += 1
        self.rate_times.append(t)
        rel = t - self.t0
        for chs in st.channels:
            if chs.online:
                self.history[chs.channel].add(rel, chs)
            self.ch_buttons[chs.channel].set_info(chs)
        if self.recording is not None:
            _, writer = self.recording
            for chs in st.channels:
                if chs.online:
                    writer.writerow(
                        [f"{rel:.3f}", chs.channel, chs.voltage, chs.current, f"{chs.power:.4f}",
                         chs.set_voltage, chs.current_limit, int(chs.output_enabled), chs.mode]
                    )
        self.refresh_channel_view()

    def current_ch(self) -> mdp.ChannelStatus | None:
        if self.status is None:
            return None
        return self.status.channels[self.channel - 1]

    def refresh_channel_view(self) -> None:
        c = LCD_COLORS[self.theme]
        st = self.current_ch()
        hist = self.history[self.channel]
        online = st is not None and st.online
        if online:
            self.lcds["voltage"].show_value(st.voltage)
            self.lcds["current"].show_value(st.current)
            self.lcds["power"].show_value(st.power)
            self.lcds["energy"].show_value(hist.energy)
            self.lcds["avg_power"].show_value(hist.avg_power)
            r = st.voltage / st.current if st.current > 0.001 else None
            self.lcds["resistance"].show_value(r)
        else:
            for lcd in self.lcds.values():
                lcd.show_value(None)

        locked = online and st.locked
        self.chk_output.blockSignals(True)
        self.chk_output.setChecked(bool(online and st.output_enabled))
        self.chk_output.blockSignals(False)
        if online:
            mode = st.mode if st.output_enabled else "OFF"
            color = {"CV": c["green"], "CC": c["yellow"]}.get(mode, c["muted"])
            self.lbl_mode.setText(f"-  {mode}  -")
            self.lbl_mode.setStyleSheet(f"color: {color}")
        else:
            self.lbl_mode.setText(tr("-  离线  -"))
            self.lbl_mode.setStyleSheet(f"color: {c['muted']}")

        connected = self.worker is not None
        self.spin_v.setEnabled(connected and online and not locked)
        self.spin_i.setEnabled(connected and online and not locked)
        self.btn_apply.setEnabled(connected and online and not locked)
        self.chk_output.setEnabled(connected and online)
        if online and not self.setpoint_dirty:
            self._set_spins(st.set_voltage, st.current_limit)
        elif not online:
            # Do not leave another channel's setpoints on screen.
            self.setpoint_dirty = False
            self._set_spins(0.0, 0.0)
        self.update_power_bar()

        # system state
        sl = self.sys_labels
        if len(self.rate_times) >= 2:
            span = self.rate_times[-1] - self.rate_times[0]
            rate = (len(self.rate_times) - 1) / span if span > 0 else 0.0
        else:
            rate = 0.0
        self.lbl_rate.setText(f"{rate:.1f}Hz")
        sl["rate"].setText(f"{rate:.1f} Hz")
        sl["port"].setText(self.port_name or "NO PORT")
        if self.status is not None:
            sl["selected"].setText(tr("M01 选中 CH{n}").format(n=self.status.selected_channel))
        if online:
            sl["machine"].setText(f"CH{st.channel} {st.machine} #{st.number}")
            sl["error"].setText("ERROR" if st.error else "NO ERROR")
            sl["error"].setStyleSheet(f"color: {c['red'] if st.error else ''}")
            sl["lock"].setText("LOCKED" if st.locked else "UNLOCKED")
            sl["lock"].setStyleSheet(f"color: {c['yellow'] if st.locked else ''}")
            sl["input"].setText(f"{st.input_voltage:.2f}V {st.input_current:.2f}A")
            sl["temp"].setText(f"TEMP {st.temperature_c:.1f}℃")
        else:
            for k in ("machine", "error", "lock", "input", "temp"):
                sl[k].setText("--")
                sl[k].setStyleSheet("")
            sl["machine"].setText(tr("CH{n} 离线").format(n=self.channel))
        if self.float_window is not None and self.float_window.isVisible():
            self.float_window.update_values(self.channel, st)
        lock_txt = tr(" [已锁定: 仅允许关闭输出]") if locked else ""
        self.setWindowTitle(f"{tr(APP_TITLE)}  -  CH{self.channel}{lock_txt}")

    def _set_spins(self, v: float, i: float) -> None:
        for sp, val in ((self.spin_v, v), (self.spin_i, i)):
            if sp.hasFocus():
                continue
            sp.blockSignals(True)
            sp.setValue(val)
            sp.blockSignals(False)

    def update_power_bar(self) -> None:
        p = self.spin_v.value() * self.spin_i.value()
        self.bar_power.setValue(int(min(p / 300.0, 1.0) * 1000))
        warn = tr(" 超出 300 W 限制") if p > 300.0 else ""
        dirty = tr("（未应用）") if self.setpoint_dirty else ""
        self.lbl_power_hint.setText(tr("设定功率 {p} W / 300 W").format(p=f"{p:.1f}") + warn + dirty)

    # ------------------------------------------------------------------ channel/controls
    def select_channel(self, ch: int) -> None:
        self.channel = ch
        self.ch_buttons[ch].setChecked(True)
        self.setpoint_dirty = False
        self.settings["channel"] = ch
        save_settings(self.settings)
        self.refresh_channel_view()
        self.update_plots(force=True)

    def on_setpoint_edited(self, *_args) -> None:
        self.setpoint_dirty = True
        self.update_power_bar()

    def revert_setpoints(self) -> None:
        self.setpoint_dirty = False
        st = self.current_ch()
        if st is not None and st.online:
            self.spin_v.clearFocus()
            self.spin_i.clearFocus()
            self._set_spins(st.set_voltage, st.current_limit)
        self.update_power_bar()

    def _confirm_on(self, text: str) -> bool:
        r = QtWidgets.QMessageBox.question(
            self,
            tr("确认打开输出"),
            text + "\n\n" + tr("打开输出会给所连接的负载上电。请确认设定值、极性、接线和负载无误。"),
            QtWidgets.QMessageBox.Yes | QtWidgets.QMessageBox.No,
            QtWidgets.QMessageBox.No,
        )
        return r == QtWidgets.QMessageBox.Yes

    def _submit(self, commands, label: str) -> None:
        if self.worker is None:
            return
        self.statusBar().showMessage(tr("执行中: {label}").format(label=label))
        self.worker.submit(commands, label)

    def on_output_clicked(self, checked: bool) -> None:
        # Revert the visual state until the device confirms it.
        self.chk_output.blockSignals(True)
        self.chk_output.setChecked(not checked)
        self.chk_output.blockSignals(False)
        if checked and not self._confirm_on(tr("打开 CH{n} 输出？").format(n=self.channel)):
            return
        self._submit([mdp.ChannelCommand(self.channel, output=checked)], f"CH{self.channel} {'ON' if checked else 'OFF'}")

    def on_apply_setpoints(self) -> None:
        self.spin_v.interpretText()
        self.spin_i.interpretText()
        cmd = mdp.ChannelCommand(self.channel, voltage=self.spin_v.value(), current=self.spin_i.value())
        self._submit([cmd], f"CH{self.channel} {cmd.voltage:.3f}V {cmd.current:.3f}A")
        self.setpoint_dirty = False

    def on_batch(self) -> None:
        text = self.edit_batch.text().strip()
        if not text:
            return
        try:
            commands = mdp._parse_cli_tokens(text.split())
        except mdp.MDPValidationError as exc:
            QtWidgets.QMessageBox.warning(self, tr("命令错误"), str(exc))
            return
        if commands is None:  # "status"
            if self.worker is not None and self.worker.latest is not None:
                self._show_status_text(self.worker.latest)
            return
        on = [c.channel for c in commands if c.output is True]
        if on and not self._confirm_on(tr("该批命令会打开 CH{chs} 输出：").format(chs=", CH".join(map(str, on))) + "\n" + text):
            return
        self._submit(commands, text)

    def _show_status_text(self, st: mdp.Status) -> None:
        import contextlib
        import io

        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            mdp._print_status(st, self.port_name)
        box = QtWidgets.QMessageBox(self)
        box.setWindowTitle("status")
        box.setText(f"<pre>{buf.getvalue()}</pre>")
        box.exec_()

    def on_job_done(self, label: str, ok: bool, err: str) -> None:
        if ok:
            self.statusBar().showMessage(tr("完成: {label}").format(label=label), 5000)
            self.revert_setpoints()
        else:
            self.err_count += 1
            self.statusBar().showMessage(tr("失败: {label}: {err}").format(label=label, err=err))
            if label != tr("读取状态"):
                QtWidgets.QMessageBox.warning(self, tr("执行失败"), f"{label}\n\n{err}")

    # ------------------------------------------------------------------ plots
    def on_series_changed(self, *_args) -> None:
        for plot, combo in ((self.plot1, self.combo_s1), (self.plot2, self.combo_s2)):
            name, unit = self.SERIES[combo.currentData()]
            plot.setLabel("left", tr(name), units=unit)
        self.update_plots(force=True)

    def _window_seconds(self) -> float | None:
        return {"30 s": 30, "60 s": 60, "5 min": 300, "30 min": 1800}.get(self.combo_window.currentText())

    def update_plots(self, force: bool = False) -> None:
        if self.hold and not force:
            return
        hist = self.history[self.channel]
        if not hist.t:
            self.curve1.setData([], [])
            self.curve2.setData([], [])
            self.lbl_stats.setText(tr("CH{n} 暂无数据（通道离线）").format(n=self.channel))
            for p in (self.plot1, self.plot2):
                p.setXRange(0, 60, padding=0)
                p.setYRange(0, 1, padding=0)
            return
        t = np.fromiter(hist.t, float)
        win = self._window_seconds()
        mask = t >= (t[-1] - win) if win else np.ones_like(t, bool)
        stats = []
        for curve, combo in ((self.curve1, self.combo_s1), (self.curve2, self.combo_s2)):
            key = combo.currentData()
            unit = self.SERIES[key][1]
            y = np.fromiter(getattr(hist, key), float)[mask]
            curve.setData(t[mask], y)
            u = {"V": "V", "A": "I", "W": "P"}[unit]
            stats.append(
                f"{u}avg: {y.mean():.3f}  {u}max: {y.max():.3f}  {u}min: {y.min():.3f}  {u}pp: {np.ptp(y):.3f}"
            )
        self.lbl_stats.setText("   |   ".join(stats))
        if win:
            self.plot1.setXRange(max(t[-1] - win, t[0]), t[-1], padding=0.02)
        for p in (self.plot1, self.plot2):
            p.enableAutoRange(axis="y")

    def fit_plots(self) -> None:
        for p in (self.plot1, self.plot2):
            p.enableAutoRange()

    def clear_history(self) -> None:
        for h in self.history.values():
            h.clear()
        self.update_plots(force=True)
        self.refresh_channel_view()

    # ------------------------------------------------------------------ export/record
    def export_csv(self) -> None:
        hist = self.history[self.channel]
        if not hist.t:
            return
        name = time.strftime(f"mdp_ch{self.channel}_%Y%m%d_%H%M%S.csv")
        path, _ = QtWidgets.QFileDialog.getSaveFileName(self, tr("导出数据"), os.path.join(os.path.expanduser("~"), name), "CSV (*.csv)")
        if not path:
            return
        with open(path, "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow(["time_s", "voltage_V", "current_A", "power_W"])
            for row in zip(hist.t, hist.v, hist.i, hist.p):
                w.writerow([f"{row[0]:.3f}", row[1], row[2], f"{row[3]:.4f}"])
        self.statusBar().showMessage(tr("已导出 {path}").format(path=path), 5000)

    def export_json(self) -> None:
        if self.status is None:
            return
        name = time.strftime("mdp_status_%Y%m%d_%H%M%S.json")
        path, _ = QtWidgets.QFileDialog.getSaveFileName(self, tr("导出状态"), os.path.join(os.path.expanduser("~"), name), "JSON (*.json)")
        if not path:
            return
        with open(path, "w", encoding="utf-8") as f:
            json.dump(mdp._status_dict(self.status, self.port_name), f, indent=2)
        self.statusBar().showMessage(tr("已导出 {path}").format(path=path), 5000)

    def toggle_record(self, on: bool) -> None:
        if not on:
            if self.recording is not None:
                self.recording[0].close()
                self.statusBar().showMessage(tr("录制已保存 {path}").format(path=self.recording[0].name), 5000)
            self.recording = None
            self.btn_record.setText(tr("录制"))
            return
        name = time.strftime("mdp_record_%Y%m%d_%H%M%S.csv")
        path, _ = QtWidgets.QFileDialog.getSaveFileName(self, tr("录制到文件"), os.path.join(os.path.expanduser("~"), name), "CSV (*.csv)")
        if not path:
            self.btn_record.setChecked(False)
            return
        f = open(path, "w", newline="", encoding="utf-8")
        w = csv.writer(f)
        w.writerow(["time_s", "channel", "voltage_V", "current_A", "power_W", "set_voltage_V", "current_limit_A", "output", "mode"])
        self.recording = (f, w)
        self.btn_record.setText(tr("停止"))
        self.statusBar().showMessage(tr("录制中 → {path}").format(path=path))

    def toggle_float(self) -> None:
        if self.float_window is None:
            self.float_window = FloatWindow()
            self.float_window.set_colors(LCD_COLORS[self.theme])
        if self.float_window.isVisible():
            self.float_window.hide()
        else:
            self.float_window.show()
            self.float_window.update_values(self.channel, self.current_ch())

    def on_language_changed(self) -> None:
        """Save the language and restart the window so every label is rebuilt."""
        self.settings["language"] = self.combo_lang.currentData()
        save_settings(self.settings)
        self.close()  # releases the serial port before the new instance opens it
        if getattr(sys, "frozen", False):
            QtCore.QProcess.startDetached(sys.executable, sys.argv[1:])
        else:
            QtCore.QProcess.startDetached(sys.executable, [os.path.abspath(__file__), *sys.argv[1:]])

    # ------------------------------------------------------------------ shutdown
    def closeEvent(self, e: QtGui.QCloseEvent) -> None:
        if self.worker is not None:
            self.worker.stop()
            self.worker.wait(5000)
        if self.recording is not None:
            self.recording[0].close()
        if self.float_window is not None:
            self.float_window.close()
        save_settings(self.settings)
        super().closeEvent(e)


def main() -> int:
    QtWidgets.QApplication.setAttribute(QtCore.Qt.AA_EnableHighDpiScaling, True)
    QtWidgets.QApplication.setAttribute(QtCore.Qt.AA_UseHighDpiPixmaps, True)
    global LANG
    LANG = load_settings().get("language", "zh")
    if LANG not in LANGUAGES:
        LANG = "zh"
    app = QtWidgets.QApplication(sys.argv)
    # Use "." as decimal separator regardless of the system locale.
    QtCore.QLocale.setDefault(QtCore.QLocale(QtCore.QLocale.English, QtCore.QLocale.UnitedStates))
    app.setApplicationName("MDP-M01 GUI")
    app.setApplicationVersion(APP_VERSION)
    font_path = os.path.join(APP_DIR, "fonts", "SarasaFixedSC-SemiBold.ttf")
    fid = QtGui.QFontDatabase.addApplicationFont(font_path) if os.path.exists(font_path) else -1
    if fid >= 0:
        family = QtGui.QFontDatabase.applicationFontFamilies(fid)[0]
        app.setFont(QtGui.QFont(family, 11))
    icon = os.path.join(APP_DIR, "icon.png")
    if os.path.exists(icon):
        app.setWindowIcon(QtGui.QIcon(icon))
    w = MainWindow()
    w.show()
    return app.exec_()


if __name__ == "__main__":
    sys.exit(main())
