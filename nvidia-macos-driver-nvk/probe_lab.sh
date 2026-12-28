#!/bin/bash
# Run only with trusted sources, private binaries and a working Intel HighDelay
# installation. This exercises real GPU work. Logs can contain local paths.
set -euo pipefail
umask 077
ulimit -c 0
export PATH=/usr/bin:/bin:/usr/sbin:/sbin
unset CDPATH

fail() { printf 'STOP: %s\n' "$*" >&2; exit 1; }
[[ $# == 3 ]] || fail 'usage: bash probe_lab.sh SRC VULKAN_INCLUDE BUILD'
[[ $EUID != 0 ]] || fail 'Run as your normal user.'
[[ $(uname -s) == Darwin && $(uname -m) == x86_64 ]] || fail 'Intel macOS required.'
here=$(cd -P "$(dirname "$0")" && pwd)
src=$(cd -P "$1" && pwd)
headers=$(cd -P "$2" && pwd)
build=$(cd -P "$3" && pwd)
[[ -O $build && -w $build ]] || fail 'Use a private build directory you own.'
[[ -r $headers/vulkan/vulkan_core.h ]] || fail 'Missing Vulkan headers.'
bundle=NVMTLDriver.bundle/Contents/MacOS
installed=/Library/GPUBundles/$bundle
icd=/Library/GPUBundles/nvmtl/libvulkan_nouveau.dylib
[[ -r $icd && -x $installed/nvmtl-air-dis ]] || fail 'Missing HighDelay runtime.'

run=$(mktemp -d "$build/probes.XXXXXXXX")
printf 'Results under BUILD/%s (keep logs private)\n' "${run##*/}"
cd "$run"
dst=$run/$bundle
export TMPDIR="$run/tmp/" CLANG_MODULE_CACHE_PATH="$run/modules"
mkdir -p "$dst/air-runtime" "$TMPDIR" "$CLANG_MODULE_CACHE_PATH"
cp "$build/$bundle/NVMTLDriver" "$build/$bundle/libnvmtl_translate.dylib" "$dst/"
cp "$installed/nvmtl-air-dis" "$dst/"
cp "$installed/air-runtime/libLLVM.dylib" "$installed/air-runtime/libzstd.1.dylib" "$dst/air-runtime/"
for file in nvmtl-air-dis air-runtime/libLLVM.dylib air-runtime/libzstd.1.dylib; do
    codesign --verify --strict "$dst/$file"
done
(cd "$dst" && shasum -a 256 NVMTLDriver libnvmtl_translate.dylib nvmtl-air-dis air-runtime/*.dylib "$icd") > SHA256SUMS

# Compile everything before the first GPU submission.
tests=(test_compute_srgb_view test_surface_srgb_storage test_unknown_texture_usage_gpu surface-tail)
for test in "${tests[@]}"; do
    source_file=$src/tools/$test.m
    if [[ $test == surface-tail ]]; then source_file=$here/surface-tail.m; fi
    xcrun clang -arch x86_64 -O2 -fobjc-arc -Wall -Wextra -Werror -I"$headers" \
        "$source_file" -framework Foundation -framework IOKit -framework Metal -framework IOSurface \
        -o "$test" > "$test.build.log" 2>&1 || fail "See $test.build.log"
done

# A missing translator or an ignored ICD override can silently select another
# library. Require the release log to identify all three images for each run.
check_images() {
    LC_ALL=C awk -v dir="$dst" -v icd="$icd" '
        /NVMTLDevice [+]load in pid/ {
            plugin++
            if (!index($0, " " dir "/NVMTLDriver at ")) wrong++
        }
        /translate: opened / {
            translator++
            if (!index($0, " " dir "/libnvmtl_translate.dylib (cache tag ")) wrong++
        }
        /vk: driver opened directly: / {
            driver++
            if (!index($0, "directly: " icd " (image ") || !index($0, " " icd ")")) wrong++
        }
        END { exit !(plugin && translator && driver && !wrong) }
    ' "$1"
}

for test in "${tests[@]}"; do
    mkdir "$test.air" "$test.cache"
    opts=(NVMTL_PROCESS_ENV=1 NVMTL_ICD_LIB="$icd" NVMTL_LOG_PATH="$run/$test.driver.log"
          NVMTL_AIRCACHE="$run/$test.air" NVMTL_NO_FAILED_AIR=1 NVMTL_SPVCACHE_KEEP_STALE=1
          NVMTL_SPVCACHE_OFF=1 NVMTL_REFLCACHE_OFF=1 MESA_SHADER_CACHE_DISABLE=true
          XDG_CACHE_HOME="$run/$test.cache")
    # The upstream IOSurface bridge test requires sharing. Only the combined
    # probe selects the CPU-backed upload path.
    if [[ $test == surface-tail ]]; then opts+=(NVMTL_NO_SURFACE_SHARE=1); fi
    printf 'Running %s\n' "$test"
    status=0
    env -i PATH="$PATH" HOME="$HOME" TMPDIR="$TMPDIR" "${opts[@]}" \
        "./$test" "$dst/NVMTLDriver" > "$test.out" 2> "$test.err" || status=$?
    printf '%s\n' "$status" > "$test.exit"
    [[ $status == 0 ]] || fail "$test exited $status. See $test.err, $test.out and $test.driver.log"
    check_images "$test.driver.log" || fail "$test loaded unexpected images or did not log them."
    cat "$test.out"
    printf 'PASS %s\n' "$test" | tee -a summary.txt
done
