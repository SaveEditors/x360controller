# Windows CLI Guide

Use `360cli.exe` when you want the Windows host without the GUI.
It sends keyboard and supported PC controller input to the Xbox 360 plugin over
your local network.

## Before You Run It

1. Copy `360cli.exe` to a folder on your Windows PC.
2. Edit `controlleremu.ini` before copying it to the Xbox 360.
3. Use the PC's local IPv4 address in `controlleremu.ini`.
4. Keep the default port `3000` unless you change it in both places.
5. Copy the edited `controlleremu.ini` and `controlleremu.xex` to:

   ```text
   Hdd:\Plugins\
   ```

The release INI includes documentation addresses, Android `192.0.2.2` and
Windows `192.0.2.1`, as defaults. Replace them with your real device IPs.

## Start The CLI

Open Command Prompt or PowerShell in the folder with the EXE:

```text
.\360cli.exe
```

Allow Windows Firewall access for private networks when Windows asks. Leave the
window open while you use the controller.

Useful commands:

```text
.\360cli.exe --help
.\360cli.exe --show-keys
.\360cli.exe --port 3000
.\360cli.exe --no-xinput
.\360cli.exe --no-keyboard
```

## Default Keyboard Controls

| Key | Xbox input |
| --- | --- |
| `A`, `B`, `X`, `Y` | Face buttons |
| `G` | Guide |
| `Enter` | Start |
| `Backspace` | Back |
| `1`, `2`, `3`, `4` | LT, LB, RB, RT |
| `[`, `]` | Left stick click, right stick click |
| Arrow keys | D-pad |
| Numpad `8`, `5`, `4`, `6` | Left stick |
| `I`, `K`, `J`, `L` | Right stick |
| `Esc` | Quit |

Run `.\360cli.exe --show-keys` to print the active bindings.

## PC Controllers

The CLI also reads supported XInput controllers. By default, keyboard and
XInput are both enabled. Use `--no-keyboard` or `--no-xinput` if you want only
one input source.

The default controller chord `LB + RB + Start` sends Guide.

## Build From Source

Windows source is in `windows/`. From the repository root, run:

```text
scripts\build-cli-exe.bat
```

The script builds `dist\360cli.exe`. It requires Python, PyInstaller, and the
standard Windows Python runtime support used by the source.

## Connection Checks

- The Xbox 360 and Windows PC must be on the same local network.
- `controlleremu.ini` must use the PC IPv4 address and the same port as the CLI.
- Reboot the console after changing `controlleremu.ini`.
- Keep the CLI window open while playing.
- Close other apps using port `3000`.
