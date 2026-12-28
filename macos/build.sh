#!/bin/zsh
# Собирает dist/CleanKeys.app для Apple Silicon и Intel. С параметром --dmg ещё и образ для скачивания.
# Снимки окна складываются в папку из переменной SNAPSHOT.
set -euo pipefail
cd "${0:A:h}"
version=$(<../VERSION)
dist=../dist
app="$dist/CleanKeys.app"
tmp=$(mktemp -d); trap 'rm -rf "$tmp"' EXIT
flags=(-swift-version 5 -O)
target=apple-macosx14.0

# Обе архитектуры и проверка не зависят друг от друга, собираем одновременно.
swiftc $flags -target arm64-$target -parse-as-library src/*.swift -o "$tmp/arm64" & arm=$!
swiftc $flags -target x86_64-$target -parse-as-library src/*.swift -o "$tmp/x86_64" & intel=$!
swiftc $flags src/KeyboardLock.swift src/Strings.swift src/ContentView.swift tools/main.swift -o "$tmp/check"
"$tmp/check" "$tmp"
wait $arm; wait $intel
if [[ -n "${SNAPSHOT:-}" ]]; then
  mkdir -p "$SNAPSHOT"
  cp "$tmp"/macos-*.png "$tmp/icon.png" "$SNAPSHOT"
fi

rm -rf "$app"
mkdir -p "$app/Contents/MacOS" "$app/Contents/Resources" "$tmp/i.iconset"
for s in 16 32 128 256 512; do
  sips -z $s $s "$tmp/icon.png" --out "$tmp/i.iconset/icon_${s}x${s}.png" >/dev/null
  sips -z $((s*2)) $((s*2)) "$tmp/icon.png" --out "$tmp/i.iconset/icon_${s}x${s}@2x.png" >/dev/null
done
iconutil -c icns "$tmp/i.iconset" -o "$app/Contents/Resources/AppIcon.icns"
lipo -create "$tmp/arm64" "$tmp/x86_64" -output "$app/Contents/MacOS/CleanKeys"
cat > "$app/Contents/Info.plist" <<P
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0"><dict>
<key>CFBundleIdentifier</key><string>dev.qqwm1ka.cleankeys</string>
<key>CFBundleName</key><string>CleanKeys</string>
<key>CFBundleDisplayName</key><string>CleanKeys</string>
<key>CFBundleExecutable</key><string>CleanKeys</string>
<key>CFBundleIconFile</key><string>AppIcon</string>
<key>CFBundlePackageType</key><string>APPL</string>
<key>CFBundleShortVersionString</key><string>$version</string>
<key>CFBundleVersion</key><string>$version</string>
<key>CFBundleDevelopmentRegion</key><string>en</string>
<key>CFBundleLocalizations</key><array><string>en</string><string>ru</string></array>
<key>LSApplicationCategoryType</key><string>public.app-category.utilities</string>
<key>LSMinimumSystemVersion</key><string>14.0</string>
<key>NSHighResolutionCapable</key><true/>
<key>NSHumanReadableCopyright</key><string>© 2026 qqwm1ka</string>
</dict></plist>
P
codesign --force --sign - "$app"
codesign --verify --strict "$app" && echo "built: ${app:A}"

if [[ "${1:-}" == --dmg ]]; then
  mkdir "$tmp/dmg"
  cp -R "$app" "$tmp/dmg/"
  ln -s /Applications "$tmp/dmg/Applications"
  hdiutil create -quiet -volname CleanKeys -srcfolder "$tmp/dmg" -format UDZO -ov "$dist/CleanKeys-macos.dmg"
  echo "built: ${dist:A}/CleanKeys-macos.dmg"
fi
