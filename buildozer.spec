[app]

# (str) Title of your application
title = 骑手决策助手

# (str) Package name
package.name = riderlabel

# (str) Package domain (needed for android/ios packaging)
package.domain = org.rider

# (str) Source code where the main.py live
source.dir = .

# (list) Source files to include (let empty to include all the files)
source.include_exts = py,png,jpg,kv,atlas

# (str) Application versioning
version = 0.1

# (list) Application requirements（关键：降级Kivy到2.1.0）
requirements = python3,kivy==2.1.0,cython==0.29.36

# (str) Supported orientation
orientation = portrait

#
# Android specific
#

# (bool) Indicate if the application should be fullscreen or not
fullscreen = 0

# (list) Permissions（关键：添加悬浮窗+辅助功能权限）
android.permissions = SYSTEM_ALERT_WINDOW,BIND_ACCESSIBILITY_SERVICE,INTERNET

# (int) Target Android API（关键：启用+改27，兼容Buildozer）
android.api = 27

# (int) Minimum API your APK will support（适配鸿蒙4.2）
android.minapi = 17

# (int) Android SDK version to use
android.sdk = 27

# (str) Android NDK version to use（关键：改21b，兼容Buildozer）
android.ndk = 21b

# (int) Android NDK API to use
android.ndk_api = 17

# (bool) Automatically accept SDK license（避免手动确认）
android.accept_sdk_license = True

# (str) Android entry point
android.entrypoint = org.kivy.android.PythonActivity

# (list) The Android archs to build for（仅保留鸿蒙兼容的架构）
android.archs = armeabi-v7a

# (bool) enables Android auto backup feature
android.allow_backup = True

# (str) The format used to package the app for debug mode
android.debug_artifact = apk

#
# Python for android (p4a) specific
#

# (str) Bootstrap to use for android builds
p4a.bootstrap = sdl2

# (bool) Use setup.py（关键：启用）
p4a.setup_py = true

#
# iOS specific
#

# (str) Path to a custom kivy-ios folder
ios.kivy_ios_url = https://github.com/kivy/kivy-ios
ios.kivy_ios_branch = master

# (str) iOS deploy URL
ios.ios_deploy_url = https://github.com/phonegap/ios-deploy
ios.ios_deploy_branch = 1.10.0

# (bool) Whether or not to sign the code
ios.codesign.allowed = false

[buildozer]

# (int) Log level
log_level = 2

# (int) Display warning if buildozer is run as root
warn_on_root = 1

# (str) Path to build artifact storage
build_dir = ./.buildozer

# (str) Path to build output storage
bin_dir = ./bin