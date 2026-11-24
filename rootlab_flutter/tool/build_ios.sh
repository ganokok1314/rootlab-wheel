#!/usr/bin/env bash
# 词根实验室 · macOS 上一键打 IPA
#
# 用法：
#   bash tool/build_ios.sh <TEAM_ID> [app-store|ad-hoc|development]
#   APPLE_TEAM_ID=XXXXXXXXXX bash tool/build_ios.sh
#
# TEAM_ID 是 Apple Developer 账号的 10 位 Team ID：
#   developer.apple.com/account → Membership → Team ID
#   或 Xcode → Settings → Accounts → 选中 Team → Team ID
#
# 注意：iOS 只能在 macOS 上构建（Xcode / codesign / xcodebuild 是 Apple 专有工具链）。
# Windows / Linux 上本脚本会直接退出，请用云 Mac 或 CI 的 macOS runner。

set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

usage() {
  cat <<'EOF'
用法: bash tool/build_ios.sh <TEAM_ID> [app-store|ad-hoc|development]

  app-store   默认。导出可上传 App Store Connect 的 IPA（TestFlight / 正式上架）
  ad-hoc      导出给已注册 UDID 的设备安装（需付费开发者账号）
  development 导出给开发调试设备安装（免费 Apple ID 可用，签名 7 天过期）

环境变量:
  APPLE_TEAM_ID  也可用来传 Team ID，避免写在命令行历史里
  FLUTTER_BIN    flutter 可执行文件路径（默认从 PATH 查找）
  ALLOW_OLD_XCODE=1  跳过 Xcode 26 版本检查（仅用于本地调试，上架会被拒）
EOF
}

case "${1:-}" in
  -h|--help) usage; exit 0 ;;
esac

TEAM_ID="${1:-${APPLE_TEAM_ID:-}}"
METHOD="${2:-app-store}"

case "$METHOD" in
  app-store|ad-hoc|development) ;;
  *) echo "✗ 未知的 method: $METHOD" >&2; usage >&2; exit 2 ;;
esac

# ---- 1. 平台硬门槛 ----
if [[ "$(uname -s)" != "Darwin" ]]; then
  echo "✗ iOS 只能在 macOS 上构建（当前系统：$(uname -s)）。" >&2
  echo "  需要 Xcode / codesign / xcodebuild，Apple 不提供 Windows 或 Linux 版本。" >&2
  echo "  可选方案：租云 Mac、用 Codemagic / GitHub Actions macOS runner，或找一台 Mac。" >&2
  exit 1
fi

if ! command -v xcodebuild >/dev/null 2>&1; then
  echo "✗ 没找到 xcodebuild，请先从 Mac App Store 安装 Xcode 并执行：" >&2
  echo "    sudo xcode-select -s /Applications/Xcode.app/Contents/Developer" >&2
  echo "    sudo xcodebuild -license accept" >&2
  exit 1
fi

FLUTTER="${FLUTTER_BIN:-flutter}"
if ! command -v "$FLUTTER" >/dev/null 2>&1; then
  echo "✗ 没找到 flutter，请安装 Flutter SDK 或设置 FLUTTER_BIN=/path/to/flutter/bin/flutter" >&2
  exit 1
fi

XCODE_MAJOR="$(xcodebuild -version 2>/dev/null | head -1 | sed -E 's/[^0-9]*([0-9]+).*/\1/')"
echo "· Xcode 主版本: ${XCODE_MAJOR:-unknown}"
if [[ -n "$XCODE_MAJOR" && "$XCODE_MAJOR" -lt 26 && "${ALLOW_OLD_XCODE:-0}" != "1" ]]; then
  echo "✗ Apple 自 2026-04-28 起要求用 Xcode 26 + iOS 26 SDK 构建的 App 才能上传 App Store Connect。" >&2
  echo "  仅做本地调试可加 ALLOW_OLD_XCODE=1 跳过本检查。" >&2
  exit 1
fi

if [[ ! "$TEAM_ID" =~ ^[A-Z0-9]{10}$ ]]; then
  echo "✗ TEAM_ID 必须是 10 位大写字母/数字（当前传入：'${TEAM_ID:-空}'）。" >&2
  echo "  在 developer.apple.com/account → Membership 里查看 Team ID。" >&2
  exit 2
fi

# ---- 2. 注入签名团队 ----
# Debug.xcconfig / Release.xcconfig 里已用 #include? 引用这个可选文件，
# 不修改 project.pbxproj，工程文件保持干净，也无需在 Xcode 里手选 Team。
LOCAL_TEAM="$ROOT/ios/Flutter/LocalTeam.xcconfig"
printf 'DEVELOPMENT_TEAM = %s;\n' "$TEAM_ID" > "$LOCAL_TEAM"
echo "· 已写入 $LOCAL_TEAM（已在 .gitignore 中，不会提交）"

EXPORT_DIR="$ROOT/build/ios_export"
mkdir -p "$EXPORT_DIR"
EXPORT_PLIST="$EXPORT_DIR/ExportOptions.plist"
sed -e "s/__TEAM_ID__/$TEAM_ID/g" -e "s/__METHOD__/$METHOD/g" \
  "$ROOT/ios/ExportOptions.plist.template" > "$EXPORT_PLIST"
echo "· 导出方式: $METHOD（$EXPORT_PLIST）"

# ---- 3. 构建 ----
echo "· flutter pub get"
"$FLUTTER" pub get

echo "· flutter build ipa --release（首次会解析 Swift Package 并编译，约几分钟）"
"$FLUTTER" build ipa --release --export-options-plist "$EXPORT_PLIST"

echo
echo "✓ 构建完成，IPA："
find "$ROOT/build/ios/ipa" -name '*.ipa' -maxdepth 2 -print 2>/dev/null | while read -r ipa; do
  ls -lh "$ipa"
done

cat <<'EOF'

下一步：
  · TestFlight / 上架：用 Xcode → Window → Organizer 的 Distribute App，
    或 Apple 的 Transporter App 上传 IPA 到 App Store Connect。
  · Ad Hoc / development：把 IPA 拖进 Apple Configurator 或 Xcode Devices 窗口安装。
  · 中国大陆区上架还需在 App Store Connect 填 ICP/APP 备案号（见 README 第 6 节）。
EOF
