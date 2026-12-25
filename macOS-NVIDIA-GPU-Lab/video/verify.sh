#!/bin/bash
# Exercise a trusted, locally built mickys/nvenc library without changing the system.
set -euo pipefail
umask 077
lib=${1:-}
mode=${2:-all}
rounds=${3:-8}
[[ "$lib" == /*/libnvencvt.dylib && -f "$lib" ]] || {
    echo "usage: bash verify.sh /absolute/path/libnvencvt.dylib [all|pair|cleanup] [1..32]" >&2
    exit 2
}
case "$mode" in all|pair|cleanup) ;; *) exit 2 ;; esac
[[ "$rounds" =~ ^([1-9]|[12][0-9]|3[0-2])$ ]] || exit 2
src=$(cd "$(dirname "$0")" && pwd)
ffmpeg=${FFMPEG:-ffmpeg}
command -v "$ffmpeg" >/dev/null
tmp=$(mktemp -d "${TMPDIR:-/tmp}/nvdec-check.XXXXXXXX")
trap 'rm -rf -- "$tmp"' EXIT
cd "$tmp"
xcrun clang -arch x86_64 -mmacosx-version-min=15.0 -O2 -Wall -fobjc-arc \
    "$src/decode-check.m" -framework Foundation -framework VideoToolbox -framework CoreFoundation \
    -framework CoreMedia -framework CoreVideo -o probe
fixture() {
    local codec=$1 depth=$2 index=$3 size=$4
    local clip="$codec-$depth-$index" fmt=yuv420p
    local opts=(-c:v libaom-av1 -cpu-used 8 -row-mt 1 -lag-in-frames 0)
    if [[ $codec == vp9 ]]; then
        opts=(-c:v libvpx-vp9 -row-mt 1 -cpu-used 6 -deadline realtime -lag-in-frames 0 -auto-alt-ref 0)
    fi
    if [[ $depth == 10 ]]; then fmt=yuv420p10le; fi
    "$ffmpeg" -nostdin -loglevel error -f lavfi -i "testsrc2=size=$size:rate=30" \
        -frames:v 8 -pix_fmt "$fmt" "${opts[@]}" -threads 4 -g 4 -crf 29 -b:v 0 -f ivf "$clip.ivf"
    "$ffmpeg" -nostdin -loglevel error -threads 4 -i "$clip.ivf" -pix_fmt "$fmt" -f rawvideo "$clip.yuv"
}
fixture av1 8 0 384x256
if [[ $mode != cleanup ]]; then
    fixture av1 8 1 1920x1080
    fixture av1 10 0 640x360
    fixture av1 10 1 1920x1080
fi
if [[ $mode != pair ]]; then
    fixture vp9 8 0 384x256
    fixture vp9 8 1 1920x1080
fi
# Register the requested codec in these child processes only.
export NVMTL_PROCESS_ENV=1 NVMTL_NVENCVT=0
failed=0
checked=0
run() {
    checked=$((checked + 1))
    echo "case $checked $1 $2"
    if ! ./probe "$lib" "$1" "$2"; then failed=$((failed + 1)); fi
}
if [[ $mode != cleanup ]]; then
    for depth in 8 10; do
        for ((i=0;i<rounds;i++)); do run pair "$depth"; done
    done
fi
if [[ $mode != pair ]]; then
    for codec in av1 vp9; do
        for cap in 7 29; do run "$codec" "$cap"; done
    done
    run grow 17
fi
echo "cases=$checked failed=$failed"
[[ $failed == 0 ]]
