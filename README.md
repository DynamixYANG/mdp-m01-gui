# MDP-M01 GUI · 数控电源上位机

**中文** | [English](README_EN.md)

通过 USB 连接的 **Miniware MDP-M01** 显控模块，控制与之配对的 **MDP-P906** 数控电源的桌面图形界面。

![主界面](docs/images/screenshot_zh.png)

## 特点

- **协议与控制逻辑不变**：所有设备通信都通过 Zubax 的 [`mdp_control.py`](mdp_control.py)（原样收录，未做任何修改）。
  参数校验、批量命令的"先关输出 → 再写设定 → 最后开输出"顺序、结果回读确认，都与 `mdp-control` 命令行完全一致。
- **界面风格**参考 MDP-P906-Controller：暗色/亮色 Material 主题、LCD 大字读数、双通道实时波形。
- **中文 / English** 界面，默认中文，右下角下拉框切换。
- 提供 Linux x64、Windows x64、macOS arm64 免安装可执行文件。

## 功能

| 功能 | 说明 |
|---|---|
| 六通道状态 | 自动轮询（约 2–3 Hz），通道按钮显示型号、电压、CV/CC/OFF，离线通道变灰 |
| LCD 读数 | 电压、电流、功率，以及本机计算的能量、平均功率、负载阻值 |
| 输出设定 | 输出开关、设定电压、设定电流、设定功率条（P906 上限 30 V / 10 A / 300 W） |
| 批量命令 | 与命令行语法相同，例如 `ch1 9V 750mA on ch2 off`，也可输入 `status` |
| 安全 | 打开输出前弹窗确认；M01 上被锁定的通道只允许关闭输出 |
| 波形 | 电压/电流/功率任选两路，时间窗、保持、适应、清空，均值/最大/最小/峰峰值 |
| 导出 | CSV 导出当前通道数据，连续录制所有通道到 CSV，JSON 导出（与 `mdp-control --json status` 格式相同） |
| 其它 | 置顶浮窗、主题切换、串口自动检测（Miniware / `0416:DC01`）、响应超时设置 |

命令行与界面对照：

| `mdp-control` | GUI |
|---|---|
| `status` / `--json status` | 自动刷新 / "JSON" 按钮 |
| `ch1 9V 750mA on` | 输出设定区，或批量命令框 |
| `ch1 9V 750mA on ch2 5V 1A on ch3 off` | 批量命令框 |
| `--port` / `--timeout` | 连接设置区 |

## 下载使用

到 [Releases](../../releases) 下载对应平台的压缩包：

- **Linux x64**：解压后运行 `./MDP-M01-GUI`。若提示无法打开串口，执行一次
  `sudo cp 99-mdp-m01.rules /etc/udev/rules.d/ && sudo udevadm control --reload`，然后重新插拔 M01
  （或 `sudo usermod -aG dialout $USER` 后重新登录）。
- **Windows x64**：解压后双击 `MDP-M01-GUI.exe`。Windows 10/11 自带 USB 串口驱动。
- **macOS arm64**：解压后右键 `MDP-M01-GUI.app` → 打开（应用未签名）。

## 从源码运行

需要 Python 3.10 及以上。

```bash
git clone https://github.com/DynamixYANG/mdp-m01-gui.git
cd mdp-m01-gui
./run.sh          # Windows: run.bat
```

脚本会在首次运行时创建 `.venv` 并安装依赖。自行打包：`pip install -r requirements-build.txt` 后运行 `./build.sh`。

## 致谢

本项目建立在以下两个项目之上，衷心感谢：

- **[Zubax/miniware_mdp_control](https://github.com/Zubax/miniware_mdp_control)**（Apache-2.0）：
  MDP-M01 的 Python 控制库与命令行工具。本项目的 `mdp_control.py` 原样来自该仓库，
  设备通信、协议解析和批量控制逻辑全部由它完成。
- **[ElluIFX/MDP-P906-Controller](https://github.com/ElluIFX/MDP-P906-Controller)**（Unlicense）：
  MDP-P906 上位机。本项目的界面布局与视觉风格参考了它（未复用其代码）。

另外使用了 [Sarasa Gothic（更纱黑体）](https://github.com/be5invis/Sarasa-Gothic) 字体（SIL OFL 1.1），
以及 PyQt5、pyqtgraph、PyQtDarkTheme、pyserial。

## 许可证

本项目以 [GPL-3.0-or-later](LICENSE) 发布（因发布的可执行文件包含 GPL 许可的 PyQt5）。

- `mdp_control.py` 仍遵循其原始的 Apache-2.0 许可，见 [LICENSES/Apache-2.0-mdp_control.txt](LICENSES/Apache-2.0-mdp_control.txt)。
- `fonts/` 中的字体遵循 SIL Open Font License 1.1，见 [fonts/OFL.txt](fonts/OFL.txt)。

## 安全提示

打开输出会给所连接的负载上电。操作前请确认设定值、极性、接线和负载无误。
M01 的无线协议不是事务性的，连接中断时批量命令可能只执行了一部分。
