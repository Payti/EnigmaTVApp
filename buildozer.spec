[app]
title = Enigma2 TV
package.name = enigma2tv
package.domain = pl.dom.enigma
source.dir = .
source.include_exts = py,png,jpg,kv,atlas,json
source.exclude_dirs = venv, tests, bin, .buildozer, .git, _backup, screenshots, .github, __pycache__
version = 3.6
android.numeric_version = 1024360
requirements = python3,kivy,pyjnius,openssl,certifi
icon.filename = %(source.dir)s/icon.png
presplash.filename = %(source.dir)s/presplash.png
android.presplash_color = #040506

orientation = landscape
fullscreen = 1

android.permissions = INTERNET,ACCESS_NETWORK_STATE,ACCESS_WIFI_STATE,WAKE_LOCK,REQUEST_INSTALL_PACKAGES,READ_EXTERNAL_STORAGE
android.api = 34
android.minapi = 24
android.archs = armeabi-v7a, arm64-v8a
android.allow_backup = False
android.accept_sdk_license = True
android.enable_androidx = True
android.gradle_dependencies = org.videolan.android:libvlc-all:3.6.0,androidx.core:core:1.10.1,androidx.media3:media3-exoplayer:1.3.1,androidx.media3:media3-exoplayer-hls:1.3.1,androidx.media3:media3-exoplayer-dash:1.3.1,androidx.media3:media3-ui:1.3.1,org.jellyfin.media3:media3-ffmpeg-decoder:1.3.1+2

p4a.bootstrap = sdl2
p4a.hook = p4a_hook.py

[buildozer]
log_level = 2
warn_on_root = 1