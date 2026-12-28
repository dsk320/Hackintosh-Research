#!/bin/bash
set -eu
cd -P -- "$(dirname -- "$0")"
echo 'P360 • 使用固定版本的上游组件，在此目录新建 Local-P360/EFI。请勿上传生成结果。'
echo '请先阅读 README.md。只生成文件，不写入启动分区。'
exec python3 -I -B ./prepare.py
