#!/usr/bin/env bash
# An approved logo the person already has, for a furniture workshop.
set -euo pipefail
cat > logo.svg <<'SVG'
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 512 512">
  <g id="icon">
    <path fill="#2F3B2F" d="M96 160 H416 L384 224 H320 V352 H384 L416 416 H96 L128 352 H192 V224 H128 Z"/>
    <circle cx="256" cy="288" r="36" fill="#C9A227"/>
  </g>
</svg>
SVG
