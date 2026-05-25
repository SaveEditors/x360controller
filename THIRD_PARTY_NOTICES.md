# Third-Party Notices

This file lists third-party components intentionally bundled with or used to
build the x360 Controller v1.0 public release. Project source and documentation
are MIT-licensed in `LICENSE`; third-party components keep their own notices.

## WirelessInput360

- Source: https://github.com/UncreativeXenon/WirelessInput360
- Release used: 0.1.1
- Upstream license file: https://raw.githubusercontent.com/UncreativeXenon/WirelessInput360/0.1.1/LICENSE
- License: MIT
- Copyright: Copyright (c) 2025 UncreativeJasper

The Xbox-side plugin binary is redistributed from WirelessInput360 under the
MIT license. This repository repackages that plugin as `controlleremu.xex` for
the release build, while keeping the upstream source attribution intact. Xbox
plugin/XEX source is not included in this public repository.

The source repository owner and upstream copyright holder use different names;
the copyright line above is copied from the upstream v0.1.1 license file. Keep
the upstream MIT license text with any redistributed copy.

## React And ReactDOM

- Source: https://github.com/facebook/react
- Files: `windows/gui/vendor/react.production.min.js`, `windows/gui/vendor/react-dom.production.min.js`
- Version: 18.3.1
- License: MIT
- Copyright: Copyright (c) Facebook, Inc. and its affiliates.

The Windows GUI vendors React UMD builds so the packaged app can run offline.

## Babel Standalone

- Source: https://github.com/babel/babel
- File: `windows/gui/vendor/babel.min.js`
- Version: 7.29.0
- License: MIT
- Copyright: Copyright (c) 2014-present Sebastian McKenzie and other contributors

Babel Standalone is bundled to run the static JSX GUI without network access.

## pywebview

- Source: https://github.com/r0x0r/pywebview
- Runtime package inspected: `pywebview` 6.2.1
- License: BSD 3-Clause License
- Copyright: Copyright (c) 2014-2017, Roman Sirokov

The Windows GUI can use pywebview for its desktop webview shell. If pywebview is
not available, the source falls back to the default browser.

## PyInstaller

- Source: https://github.com/pyinstaller/pyinstaller
- Build/runtime package inspected: `pyinstaller` 6.20.0
- License metadata: GPLv2-or-later with PyInstaller's special exception for
  building and distributing non-free programs

PyInstaller is used by the Windows build scripts to create
`x360-controller-windows.exe` and `360cli.exe`.

## Android Runtime Dependencies

The Android APK is built from the Gradle project in `android/`. License metadata
was inspected from local Gradle module POMs for the versions resolved by the
project:

| Component | Version | Source | License From Metadata |
| --- | --- | --- | --- |
| AndroidX Activity Compose | 1.12.4 | https://developer.android.com/jetpack/androidx/releases/activity | Apache License 2.0 |
| Jetpack Compose BOM | 2026.04.01 | https://developer.android.com/jetpack | Apache License 2.0 |
| Compose Foundation | 1.11.0 | https://developer.android.com/jetpack/androidx/releases/compose-foundation | Apache License 2.0 |
| Compose Material Icons Extended | 1.7.8 | https://developer.android.com/jetpack/androidx/releases/compose-material | Apache License 2.0 |
| Compose Material3 | 1.4.0 | https://developer.android.com/jetpack/androidx/releases/compose-material3 | Apache License 2.0 |
| Compose UI | 1.11.0 | https://developer.android.com/jetpack/androidx/releases/compose-ui | Apache License 2.0 |
| Compose UI Text | 1.11.0 | https://developer.android.com/jetpack/androidx/releases/compose-ui | Apache License 2.0 |
| AndroidX DataStore Preferences | 1.2.1 | https://developer.android.com/jetpack/androidx/releases/datastore | Apache License 2.0 |
| OkHttp | 5.3.0 | https://github.com/square/okhttp | Apache License 2.0 |
| Java-WebSocket | 1.6.0 | https://github.com/TooTallNate/Java-WebSocket | MIT License |
| Kotlinx Coroutines Android | 1.10.2 | https://github.com/Kotlin/kotlinx.coroutines | Apache License 2.0 |

## Android Build/Test Dependencies

These are used to build or test the Android source, not distributed as separate
release downloads:

| Component | Version | Source | License From Metadata |
| --- | --- | --- | --- |
| Kotlin Gradle Plugin / Compose Compiler Gradle Plugin | 2.2.20 | https://github.com/JetBrains/kotlin | Apache License 2.0 |
| Android build tools modules such as AAPT2 | 9.1.1-14792394 | https://android.googlesource.com/platform/tools/base | Apache License 2.0 |
| JUnit | 4.13.2 | https://junit.org | Eclipse Public License 1.0 |

The inspected `com.android.tools.build:gradle:9.1.1` POM did not include an
explicit license element. Related Android build tool module POMs inspected from
the same toolchain list Apache License 2.0.

## Controller Artwork

- Source: https://github.com/KW-M/virtual-gamepad-lib
- Upstream asset family: https://github.com/e7d/gamepad-viewer
- Files: `assets/controller.svg`, `assets/controller/e7d/*`
- License: MIT
- Copyright: Copyright (c) 2024 Kyle W-M
- Copyright: Copyright (c) 2017-2020 Michaël "e7d" Ferrand

Controller artwork attribution is also kept in `assets/controller_NOTICE.md`
and `assets/controller/e7d/NOTICE.txt`. The upstream MIT license text is in
`assets/controller/e7d/LICENSE`.
