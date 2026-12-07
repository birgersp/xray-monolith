# Sourced by the msvc-wine compiler wrapper, inside the build container.
msvc=(/work/.build/msvc/toolchain/VC/Tools/MSVC/*)
vc_dir="${msvc[0]}"
sdk=/work/.build/xwin/sdk/sdk
BINDIR="$vc_dir/bin/Hostx64/x64"

export INCLUDE="Z:$vc_dir/include;Z:$sdk/include/ucrt;Z:$sdk/include/shared;Z:$sdk/include/um;Z:$sdk/include/winrt"
export LIB="Z:$vc_dir/lib/x64;Z:$sdk/lib/ucrt/x86_64;Z:$sdk/lib/um/x86_64"
export WINEDLLOVERRIDES="mscoree,mshtml=;vcruntime140,vcruntime140_1=n"
export TEMP='Z:\work\.build\tmp'
export TMP="$TEMP"
