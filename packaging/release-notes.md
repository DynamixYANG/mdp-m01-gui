First release · 首个版本

- 六通道状态、输出设定、批量命令、波形、CSV/JSON 导出、浮窗、明暗主题
- 中文 / English 界面（默认中文）
- 设备通信使用原版 Zubax `mdp_control.py`，未作修改

Six-channel status, output control, batch commands, live plots, CSV/JSON export, mini view, dark/light theme,
Chinese/English UI. Device I/O uses the unmodified Zubax `mdp_control.py`.

| File | Platform |
|---|---|
| `*-linux-x64.tar.gz` | Linux x64 (glibc ≥ 2.35, e.g. Ubuntu 22.04+). Live monitoring verified on a real MDP-M01. |
| `*-windows-x64.zip` | Windows 10/11 x64 |
| `*-macos-arm64.zip` | macOS on Apple Silicon (unsigned: right-click → Open) |

Thanks to [Zubax/miniware_mdp_control](https://github.com/Zubax/miniware_mdp_control) and
[ElluIFX/MDP-P906-Controller](https://github.com/ElluIFX/MDP-P906-Controller).
