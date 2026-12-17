# MDP-M01 GUI

[中文](README.md) | **English**

A desktop GUI for **Miniware MDP-P906** power supplies paired with a USB-connected **MDP-M01** display/control module.

![Main window](docs/images/screenshot_en.png)

## Highlights

- **Same protocol and control logic**: all device I/O goes through Zubax's [`mdp_control.py`](mdp_control.py), included
  verbatim. Validation, the batch ordering (outputs off → setpoints → outputs on) and read-back confirmation behave exactly
  like the `mdp-control` CLI.
- **Look and feel** after MDP-P906-Controller: dark/light Material theme, LCD readouts, dual live plots.
- **Chinese / English** UI. Chinese is the default; switch with the drop-down in the bottom-left panel.
- Portable executables for Linux x64, Windows x64 and macOS arm64.

## Features

| Feature | Details |
|---|---|
| Six-channel status | Polled continuously (about 2–3 Hz). Channel buttons show model, voltage and CV/CC/OFF; offline channels are greyed out |
| LCD readouts | Voltage, current, power, plus energy, average power and load resistance computed on the host |
| Output | Output switch, set voltage, set current, set-power bar (P906 limits 30 V / 10 A / 300 W) |
| Batch command | Same syntax as the CLI, e.g. `ch1 9V 750mA on ch2 off`; `status` also works |
| Safety | Confirmation before any output is turned on; channels locked on the M01 can only be switched off |
| Plots | Any two of voltage/current/power, time window, hold, fit, clear, avg/max/min/p-p statistics |
| Export | CSV of the current channel, continuous CSV recording of all channels, JSON status (same format as `mdp-control --json status`) |
| Other | Always-on-top mini view, theme switch, serial auto-detect (Miniware / `0416:DC01`), response timeout |

CLI to GUI mapping:

| `mdp-control` | GUI |
|---|---|
| `status` / `--json status` | Live view / "JSON" button |
| `ch1 9V 750mA on` | OUTPUT panel or batch box |
| `ch1 9V 750mA on ch2 5V 1A on ch3 off` | Batch box |
| `--port` / `--timeout` | Connection panel |

## Download

Get the archive for your platform from [Releases](../../releases):

- **Linux x64**: extract and run `./MDP-M01-GUI`. If the port cannot be opened, run
  `sudo cp 99-mdp-m01.rules /etc/udev/rules.d/ && sudo udevadm control --reload` and replug the M01
  (or `sudo usermod -aG dialout $USER` and log in again).
- **Windows x64**: extract and double-click `MDP-M01-GUI.exe`. Windows 10/11 include the USB serial driver.
- **macOS arm64**: extract, then right-click `MDP-M01-GUI.app` → Open (the app is not signed).

## Run from source

Requires Python 3.10 or newer.

```bash
git clone https://github.com/DynamixYANG/mdp-m01-gui.git
cd mdp-m01-gui
./run.sh          # Windows: run.bat
```

The script creates `.venv` and installs the dependencies on first run. To build an executable yourself:
`pip install -r requirements-build.txt`, then `./build.sh`.

## Acknowledgements

This project stands on two others. Many thanks to:

- **[Zubax/miniware_mdp_control](https://github.com/Zubax/miniware_mdp_control)** (Apache-2.0): the Python library and
  CLI for the MDP-M01. `mdp_control.py` comes unchanged from that repository and does all device communication, protocol
  parsing and batch control.
- **[ElluIFX/MDP-P906-Controller](https://github.com/ElluIFX/MDP-P906-Controller)** (Unlicense): the MDP-P906 host
  application. The layout and visual style here are modelled on it (no code is reused).

Also used: the [Sarasa Gothic](https://github.com/be5invis/Sarasa-Gothic) font (SIL OFL 1.1), PyQt5, pyqtgraph,
PyQtDarkTheme and pyserial.

## License

Released under [GPL-3.0-or-later](LICENSE), because the distributed executables bundle GPL-licensed PyQt5.

- `mdp_control.py` keeps its original Apache-2.0 license, see [LICENSES/Apache-2.0-mdp_control.txt](LICENSES/Apache-2.0-mdp_control.txt).
- The font in `fonts/` is under the SIL Open Font License 1.1, see [fonts/OFL.txt](fonts/OFL.txt).

## Safety

Turning an output on energizes the connected load. Check setpoints, polarity, wiring and load first. The M01 wireless
protocol is not transactional, so a connection loss can leave a batch only partly applied.
