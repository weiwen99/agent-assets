#!/usr/bin/env bash
# 渲染 Typst 长图：先核对 Typst 版本与字体，缺依赖直接失败，不静默回退到错误字形。
# 用法：scripts/render-typst.sh <input.typ> <output.png>
# 字体：Noto Serif CJK SC（标题/数字）与 Noto Sans CJK SC（正文/注释）。
#   - 0x1 运行时由服务环境提供 typst 与 TYPST_FONT_PATHS；
#   - 其它环境用 TYPST_FONT_PATHS=<字体目录>，或安装到系统字体目录。

set -euo pipefail

usage() {
  echo "usage: render-typst.sh <input.typ> <output.png>" >&2
  exit 2
}

[[ $# -eq 2 ]] || usage
input=$1
output=$2

[[ -f $input ]] || { echo "render-typst: missing input: $input" >&2; exit 2; }

command -v typst >/dev/null 2>&1 || {
  echo "render-typst: typst not found in PATH; install Typst 0.15+ or use the HTML fallback" >&2
  exit 2
}

# 粗体走变量字体的 wght 轴，0.15 以下会静默落回常规字重。
version=$(typst --version 2>/dev/null | awk '{print $2}')
major=${version%%.*}
rest=${version#*.}
minor=${rest%%.*}
if [[ -z $major || -z $minor ]] || (( major < 0 || (major == 0 && minor < 15) )); then
  echo "render-typst: Typst 0.15+ required (found: ${version:-unknown})" >&2
  exit 2
fi

fonts=$(typst fonts 2>/dev/null) || {
  echo "render-typst: 'typst fonts' failed; check the Typst installation" >&2
  exit 2
}

missing=()
for family in "Noto Serif CJK SC" "Noto Sans CJK SC"; do
  if ! grep -qxF "$family" <<<"$fonts"; then
    missing+=("$family")
  fi
done

if [[ ${#missing[@]} -gt 0 ]]; then
  echo "render-typst: missing fonts: ${missing[*]}" >&2
  echo "render-typst: set TYPST_FONT_PATHS to the Noto CJK font directory (or install the fonts)" >&2
  echo "render-typst: without them Typst only warns and produces a poster with wrong glyphs" >&2
  exit 2
fi

# 页面宽 1080pt；72 ppi 时输出正好 1080 px。高度由内容决定。
typst compile --format png --ppi 72 "$input" "$output"

[[ -s $output ]] || {
  echo "render-typst: compile reported success but produced no output: $output" >&2
  exit 1
}

# Typst 不对超宽内容报警，会在 1080 px 画布上静默裁切；这里补一道宽度断言。
read -r b1 b2 b3 b4 h1 h2 h3 h4 < <(od -An -tu1 -j16 -N8 "$output")
width=$(( b1 * 16777216 + b2 * 65536 + b3 * 256 + b4 ))
height=$(( h1 * 16777216 + h2 * 65536 + h3 * 256 + h4 ))
if [[ $width -ne 1080 || $height -le 0 ]]; then
  echo "render-typst: output is ${width}x${height}, expected 1080 px wide" >&2
  exit 1
fi
echo "render-typst: wrote $output (${width}x${height})"
