# v1.0 Release Notes

x360 Controller v1.0 is the first public release for Android, Windows, the
Windows command-line host, and the Xbox 360 plugin.

## Release Downloads

The GitHub Releases page should attach these five files:

| File | Description |
| --- | --- |
| `360controller.apk` | Android app for standalone phone-host mode |
| `x360-controller-windows.exe` | Windows app for keyboard and PC controller host mode |
| `360cli.exe` | Windows command-line host for keyboard and PC controller mode |
| `controlleremu.xex` | Xbox 360 DashLaunch plugin |
| `controlleremu.ini` | Default Xbox plugin network config |

`controlleremu.ini` is included as a default release artifact. Users must edit
it before copying it to the console, replacing Android `192.0.2.2` or Windows
`192.0.2.1` with the actual host device IP.

## What's Included

- Android standalone host mode
- Windows host app
- Windows command-line host
- Xbox 360 DashLaunch plugin
- Default `controlleremu.ini` for Android and Windows host modes
- Default port `3000`
- Support for RGH/JTAG Xbox 360 consoles on dashboard `2.0.17559.0`
- User-edited `controlleremu.ini` configuration for Android, Windows app, or
  Windows CLI host mode

## Known Issue

Button holds do not behave correctly in v1.0. Holding a button may be sent as
repeated press and release events instead of one continuous hold. For example,
holding Guide may open and close the Xbox Guide repeatedly instead of opening
the power menu.

Use quick button presses where possible. Correct button-hold behavior is planned
for v2.0 or a later update.

## Install Summary

1. Put `controlleremu.xex` and `controlleremu.ini` in `Hdd:\Plugins\`.
2. Add `Hdd:\Plugins\controlleremu.xex` to DashLaunch.
3. Reboot the console.
4. Start the Android app, Windows app, or Windows command-line host.
5. Make sure `controlleremu.ini` points to the active host device and port.

Full steps: [Install Guide](INSTALL.md).

## Source Availability

Android app source is in `android/`. Windows GUI and CLI source is in
`windows/`, including build scripts for `x360-controller-windows.exe` and
`360cli.exe`.

The Xbox 360 plugin is released to users as the compiled `controlleremu.xex`
binary. Xbox plugin/XEX source is not included in this public repository.

## Support

For setup help, read:

- [Install Guide](INSTALL.md)
- [Troubleshooting](TROUBLESHOOTING.md)
- [FAQ](FAQ.md)

Optional donation link. All donations go towards development:
[Support XeCLI on Ko-Fi](https://ko-fi.com/xecli).
