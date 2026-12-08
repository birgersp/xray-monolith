#!/usr/bin/env bash
set -euo pipefail

project_dir="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
build_dir="$project_dir/.build"
output_name="${XRAY_BUILD_NAME:-dx11-msvc}"
if [[ ! "$output_name" =~ ^[a-zA-Z0-9][a-zA-Z0-9_-]*$ ]]; then
    echo 'XRAY_BUILD_NAME must be a directory name using letters, digits, underscores or hyphens.' >&2
    exit 2
fi
podman_dir="$build_dir/podman"
image_store="${XDG_DATA_HOME:-$HOME/.local/share}/containers/storage"
patched_revision=""
if [[ "$(git -C "$project_dir" symbolic-ref --quiet --short HEAD)" == patched ]]; then
    patched_revision="$(git -C "$project_dir" rev-parse HEAD)"
fi

mkdir -p "$build_dir/tmp" "$podman_dir"/{runroot,storage,tmp}
mkdir -p "$build_dir/msvc/wrappers" "$build_dir/compiler-runtime" "$build_dir/compiler-prefix"
chmod 700 "$build_dir/compiler-runtime"
install -m 755 "$project_dir/cross-build/msvc-cl.sh" "$build_dir/msvc/wrappers/cl"
python3 "$project_dir/cross-build/vcxproj-dx11.py" "$project_dir" "$build_dir/dx11-metadata"
cat > "$podman_dir/storage.conf" <<EOF
[storage]
driver = "overlay"
runroot = "$podman_dir/runroot"
graphroot = "$podman_dir/storage"
[storage.options]
additionalimagestores = ["$image_store"]
EOF

export CONTAINERS_STORAGE_CONF="$podman_dir/storage.conf"
export TMPDIR="$build_dir/tmp"
podman --tmpdir "$podman_dir/tmp" --events-backend=file --cgroup-manager=cgroupfs \
    run --rm --name gamma-anomaly-dx11-build --pull=never --network=none --security-opt label=disable \
    --volume "$project_dir:/work" --workdir /work --env TMPDIR=/work/.build/tmp \
    "${XRCORE_BUILD_IMAGE:-localhost/gamma-crossbuild-mingw:44}" bash -euc '
        export PATH="/work/.build/compiler-wine/bin:$PATH"
        export WINEPREFIX=/work/.build/compiler-prefix WINEARCH=wow64 WINEDEBUG=-all
        export XDG_RUNTIME_DIR=/work/.build/compiler-runtime
        export WINEDLLOVERRIDES="mscoree,mshtml="
        if ! { wineserver -p && timeout 60 wine wineboot.exe -u </dev/null; } >.build/compiler-wine.log 2>&1; then
            cat .build/compiler-wine.log >&2
            exit 1
        fi
        cmake -G Ninja -S cross-build -B ".build/$2" \
            -DCMAKE_TOOLCHAIN_FILE=windows-x64-msvc.cmake \
            -DMONOLITH_DX11=ON -DCMAKE_BUILD_TYPE=Release -DXWIN_ROOT=/work/.build/xwin/sdk \
            "-DCMAKE_C_FLAGS_RELEASE=/O2 /Ob3 /DNDEBUG" \
            "-DCMAKE_CXX_FLAGS_RELEASE=/O2 /Ob3 /DNDEBUG"
        cmake --build ".build/$2" --target AnomalyDX11 --parallel "$1" -- -k 20
    ' _ "${XRCORE_BUILD_JOBS:-12}" "$output_name" 2>&1 | tee "$build_dir/$output_name-build.log"

if [[ -n "$patched_revision" && "$(git -C "$project_dir" symbolic-ref --quiet --short HEAD)" == patched &&
      "$(git -C "$project_dir" rev-parse HEAD)" == "$patched_revision" ]]; then
    published="$build_dir/AnomalyDX11-patched.exe"
    staged="$(mktemp "$build_dir/.AnomalyDX11-patched.XXXXXXXX")"
    trap 'rm -f -- "$staged"' EXIT
    install -m 755 "$build_dir/$output_name/AnomalyDX11.exe" "$staged"
    mv -fT -- "$staged" "$published"
    printf 'Latest patched build: %s (%s)\n' "$published" "$patched_revision"
fi
