# Windows x64 build on Linux

Run these commands from the engine checkout. Build files, toolchains, the Wine prefix, and Podman’s local build storage go under `.build/`.

```sh
git submodule update --init --recursive
podman build -t localhost/gamma-crossbuild-mingw:44 -f cross-build/Containerfile cross-build
```

Use the cached image if it is already installed. Set `XRCORE_BUILD_IMAGE` to use an equivalent local image. The build runs without network access in the container.

Prepare the following local dependencies before building. You can copy these directories from a working build environment.

| Path | Contents |
| --- | --- |
| `.build/xwin/sdk` | A complete x64 output from `xwin splat`, including the `crt/` and `sdk/` directories |
| `.build/msvc/toolchain` | The Visual Studio 2022 C++ tools from `msvc-wine` with `VC/Tools/MSVC/<version>/bin/Hostx64/x64/cl.exe` |
| `.build/msvc-wine/wrappers/wine-msvc.sh` | The compiler wrapper from `msvc-wine` revision `5dd115047b7ddcbb53cbc8b5b14163a20f4334fe` |
| `.build/compiler-wine` | A Wine WoW64 installation that runs on Fedora 44, with `bin/wine` and `bin/wineserver` |

The compiler and Windows SDK are installed separately under Microsoft’s license terms. The checkout contains the build scripts and leaves toolchain installation to the developer.

```sh
bash cross-build/build-dx11.sh
```

The Windows executable and its debug symbols are `.build/dx11-msvc/AnomalyDX11.exe` and `.build/dx11-msvc/AnomalyDX11.pdb`. Set `XRAY_BUILD_NAME` to use a separate output directory for another build. For the standalone `xrCore` library build with Clang, run `bash cross-build/build-xrcore.sh` using the same image and xwin SDK.

## Try a build in GAMMA

With GAMMA already installed and `stalker-gamma-linux` on `PATH`, run a dry run first. Pass `--root` if your GAMMA installation is somewhere other than `~/Games/stalker-gamma`.

```sh
python3 try-engine-b.py --variant my-build \
  --engine .build/dx11-msvc/AnomalyDX11.exe --dry-run
```

Replace `--dry-run` with `--play` to set up and launch the variant. Setup backs up the normal appdata and Mod Organizer settings, copies the executable, and gives the variant separate saves. Reusing the same name preserves the variant’s saves. Use a new variant name when testing a different executable. Your usual `stalker-gamma-linux play` command still opens the stock entry.

For regular play with all patches, bring the build tools into your `patched` branch and build it there. A successful build on `patched` publishes `.build/AnomalyDX11-patched.exe`. Use the same command after each build to update the installed executable and keep the saves in `appdata-engine-patched`.

```sh
python3 try-engine-b.py --variant patched --play
```
