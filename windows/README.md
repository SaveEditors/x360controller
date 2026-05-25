# Windows Source

This folder contains the public Windows source for x360 Controller v1.0.

## Files

| File | Purpose |
| --- | --- |
| `server_gui.py` | Windows GUI host source for `x360-controller-windows.exe` |
| `wireless_controller_server.py` | Windows command-line host source for `360cli.exe` |
| `wirelessinput360_profiles.py` | Shared profile loading and preset persistence helpers |
| `icon.ico` | Windows executable icon bundled into the GUI build |
| `build-gui-exe.bat` | Builds `dist\x360-controller-windows.exe` |
| `build-cli-exe.bat` | Builds `dist\360cli.exe` |
| `run-server.bat` | Runs the GUI or CLI source directly, depending on arguments |
| `run-cli.bat` | Runs the CLI source directly |
| `profiles/` | Public sample `controlleremu.ini` profiles |

`controlleremu.xex` is distributed only as a compiled release artifact in
`dist/`. Xbox plugin/XEX source is not included.

## Build

Install Python and PyInstaller, then run from the repository root:

```text
scripts\build-gui-exe.bat
scripts\build-cli-exe.bat
```

The generated files are:

```text
dist\x360-controller-windows.exe
dist\360cli.exe
```

The root `scripts\*.bat` files are convenience wrappers around the scripts in
this folder.

## Run From Source

```text
windows\run-server.bat
windows\run-cli.bat --help
```

In the Windows GUI, open Settings > Display to choose Compact (90%),
Standard (100%), or Large (110%) UI scale. Compact is the default for new
or unscaled settings files, and the choice is saved in `controlleremu_settings.json`.

The CLI can also be run directly:

```text
python windows\wireless_controller_server.py --help
```
