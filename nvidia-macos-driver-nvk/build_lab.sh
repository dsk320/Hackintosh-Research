#!/bin/bash
# Isolated Intel macOS build. Use a reviewed source tree and a fresh destination.
set -euo pipefail
umask 077
if [[ $# != 3 ]]; then
    echo 'usage: bash build_lab.sh SOURCE VULKAN_INCLUDE NEW_BUILD_DIRECTORY' >&2
    exit 2
fi
src=$(cd "$1" && pwd -P)
headers=$(cd "$2" && pwd -P)
[[ $(uname -s) == Darwin && $(uname -m) == x86_64 && $(sysctl -n hw.optional.arm64 2>/dev/null || echo 0) != 1 ]] || {
    echo 'Requires native Intel macOS' >&2
    exit 2
}
[[ $EUID != 0 && -f "$src/plugin/NVMTLDevice.m" && -f "$src/translator/wrapper/Cargo.lock" &&
   -f "$headers/vulkan/vulkan.h" ]] || {
    echo 'Run as a regular user and check the source, lockfile and include paths' >&2
    exit 2
}
export SDKROOT="$(xcrun --sdk macosx --show-sdk-path)"
sdk=$(xcrun --sdk macosx --show-sdk-version)
[[ "$sdk" == 26.2 ]] || {
    echo "This reproduction targets macOS SDK 26.2 only. Found $sdk" >&2
    exit 2
}
rustc -V
cargo -V
xcrun clang --version
mkdir "$3"
out=$(cd "$3" && pwd -P)
dst="$out/NVMTLDriver.bundle/Contents/MacOS"
mkdir -p "$dst" "$out/tmp"
export TMPDIR="$out/tmp/" CLANG_MODULE_CACHE_PATH="$out/modules"
cd "$src/plugin"
# Only remove the undeclared @dynamic property in the test copy on SDK 26.2.
[[ $(grep -c '^@dynamic .*, supportsPlacementSparse;$' NVMTLDevice.m) == 1 ]] || {
    echo 'Unexpected @dynamic declaration. Check the source revision.' >&2
    exit 1
}
sed '/^@dynamic /s/, supportsPlacementSparse;$/;/' NVMTLDevice.m > "$out/compat.m"
diff -u NVMTLDevice.m "$out/compat.m" > "$out/compat.diff" || [[ $? == 1 ]]
[[ $(grep -c '^-[^-]' "$out/compat.diff") == 1 ]]
xcrun clang -arch x86_64 -mmacosx-version-min=15.0 -bundle -fobjc-arc -O2 \
    -DNVMTL_RELEASE=1 -Wno-protocol -Wno-incomplete-implementation \
    -Werror=unguarded-availability-new -I"$headers" -I"$src/plugin" \
    "$out/compat.m" nvmtl_dlss.c dlss/elfhost.c dlss/lnxlibc.c \
    -framework Foundation -framework Metal -framework IOSurface -framework IOKit \
    -framework CoreFoundation -framework MetalFX -liconv -o "$dst/NVMTLDriver"

cd "$src/translator/wrapper"
cargo build --locked --release --offline --target-dir "$out/target"
cp "$out/target/release/libnvmtl_translate.dylib" "$dst/"
file "$dst/NVMTLDriver" "$dst/libnvmtl_translate.dylib"
shasum -a 256 "$dst/NVMTLDriver" "$dst/libnvmtl_translate.dylib"
