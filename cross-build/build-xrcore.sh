#!/usr/bin/env bash
set -euo pipefail

project_dir="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
build_dir="$project_dir/.build"
podman_dir="$build_dir/podman"
image_store="${XDG_DATA_HOME:-$HOME/.local/share}/containers/storage"

mkdir -p "$build_dir/tmp" "$podman_dir"/{runroot,storage,tmp}
python3 "$project_dir/cross-build/windows-headers.py" "$project_dir"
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
    run --rm --pull=never --network=none --security-opt label=disable \
    --volume "$project_dir:/work" --workdir /work --env TMPDIR=/work/.build/tmp \
    "${XRCORE_BUILD_IMAGE:-localhost/gamma-crossbuild-mingw:44}" bash -euc '
        cmake -G Ninja -S cross-build -B .build/xrcore \
            -DCMAKE_TOOLCHAIN_FILE=windows-x64-clang.cmake \
            -DCMAKE_BUILD_TYPE=Release -DXWIN_ROOT=/work/.build/xwin/sdk
        cmake --build .build/xrcore --target xrCore --parallel "$1"
    ' _ "${XRCORE_BUILD_JOBS:-4}" 2>&1 | tee "$build_dir/xrcore-build.log"
