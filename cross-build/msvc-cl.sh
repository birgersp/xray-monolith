#!/usr/bin/env bash
set -euo pipefail

source /work/cross-build/msvc-env.sh
output="$(mktemp)"
trap 'rm -f "$output"' EXIT

# Wine services can inherit the compiler's descriptors. Use a file so they
# cannot keep Ninja's or CMake's output pipe open after cl.exe exits.
status=0
WINE_MSVC_RAW_STDOUT=1 /work/.build/msvc-wine/wrappers/wine-msvc.sh \
    "$BINDIR/cl.exe" "$@" >"$output" 2>&1 || status=$?
sed -E 's/\r//; /^Note: including file: /{s/z:([\\/])/\1/i; s,\\,/,g;}; /^[zZ]:.*\([[:digit:]]+\):/{s/z:([\\/])/\1/i; s,\\,/,g;}' "$output" |
    awk -F '\t' '
        function collapse(path, parts, stack, count, depth, i, normalized) {
            if (path !~ /^\/work\// || path !~ /\/\.\.?\//) return path
            count = split(path, parts, "/")
            depth = 0
            for (i = 2; i <= count; i++) {
                if (parts[i] == "..") {
                    if (depth) depth--
                } else if (parts[i] != "." && parts[i] != "") {
                    stack[++depth] = parts[i]
                }
            }
            for (i = 1; i <= depth; i++) normalized = normalized "/" stack[i]
            return normalized
        }
        NR == FNR { spelling[$1] = $2; next }
        /^Note: including file: / {
            name = $0
            sub(/^Note: including file: +/, "", name)
            real = spelling[tolower(collapse(name))]
            if (real != "") $0 = substr($0, 1, length($0) - length(name)) real
        }
        { print }
    ' /work/.build/dx11-metadata/header-case.tsv -
exit "$status"
