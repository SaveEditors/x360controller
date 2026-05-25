# Troubleshooting

Start with the host app open and the console freshly rebooted after any plugin
or INI change.

## Console Does Not Connect

Check:

- Xbox 360 is RGH/JTAG and running dashboard `2.0.17559.0`
- DashLaunch is loading `Hdd:\Plugins\controlleremu.xex`
- `controlleremu.ini` is beside the XEX at `Hdd:\Plugins\controlleremu.ini`
- `controlleremu.ini` contains the current host IP address
- host app is listening on the same port, normally `3000`
- console and host device are on the same local network

If you use Android, use the phone IP shown in the app. If you use Windows, use
the PC IP shown in the Windows app `PC` status chip.

## Android Host Issues

Try:

- start the host in the Android app before testing the console
- keep the phone unlocked during setup
- disable VPN or private DNS apps that may block local traffic
- avoid guest Wi-Fi networks
- confirm the port in the app matches `controlleremu.ini`

Android mode does not need the Windows app.

## Windows Host Issues

Try:

- allow `x360-controller-windows.exe` through Windows Firewall
- allow `360cli.exe` through Windows Firewall if you use the CLI
- use the PC IP shown in the Windows app `PC` status chip, not a public IP
  address
- keep the app running while the console plugin connects
- close other apps using port `3000`
- confirm the Windows PC and console are on the same network

If Windows asks for network access, allow access for private networks.

## Input Does Not Respond

Check:

- host app shows it is running
- the console plugin is loaded after reboot
- the INI points to the active host device
- only one host is being used for the current INI
- controller or keyboard input is active in the Windows app, if using Windows

After changing the INI, reboot the console.

## Button Holds Repeat Instead Of Holding

This is a known v1.0 limitation. Holding a button may be sent as repeated press
and release events instead of one continuous hold. For example, holding Guide
may open and close the Xbox Guide repeatedly instead of opening the power menu.

Use quick button presses where possible. Correct button-hold behavior is planned
for v2.0 or a later update.

## Console Boots Poorly After Plugin Setup

Hold `RB` during power-on to bypass DashLaunch plugins. Then remove or fix the
`controlleremu.xex` plugin entry in `launch.ini`.

Common fixes:

- confirm the plugin path is exactly `Hdd:\Plugins\controlleremu.xex`
- confirm both plugin and INI files are present
- place the plugin in an open DashLaunch plugin slot
- restore the previous `launch.ini` if needed

## Port Or Firewall Problems

Default port is `3000`. If a connection fails:

- keep port `3000` in both the host app and `controlleremu.ini`
- allow the Windows app through Firewall
- avoid guest Wi-Fi isolation
- restart the host app after changing the port
- reboot the console after changing the INI

## Still Stuck

When asking for help, include:

- whether you use Android or Windows host mode
- dashboard version
- whether DashLaunch loads other plugins correctly
- the port number in use
- whether the host app shows a listening/running state

Do not share private network details publicly. Redact personal IPs and account
information before posting logs or screenshots.
