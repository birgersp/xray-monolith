#!/usr/bin/env bash
set -euo pipefail

source_dir="$(realpath "$1")"
mkdir -p "$2"
output_dir="$(realpath "$2")"
cd "$source_dir"

# The generators run on Fedora but emit Windows x64 VM code.
cc -O2 host/minilua.c -lm -o "$output_dir/minilua"
"$output_dir/minilua" ../dynasm/dynasm.lua -LN -D WIN -D JIT -D FFI -D P64 \
    -o "$output_dir/buildvm_arch.h" vm_x86.dasc
cc -O2 -DLUAJIT_OS=LUAJIT_OS_WINDOWS -I. -I../dynasm -I"$output_dir" \
    host/buildvm{,_peobj,_lib,_asm,_fold}.c -lm -o "$output_dir/buildvm"
"$output_dir/buildvm" -m peobj -o "$output_dir/lj_vm.obj"
modules=(lib_{base,math,bit,string,table,io,os,package,debug,jit,ffi}.c)
for mode in bcdef ffdef libdef recdef; do
    "$output_dir/buildvm" -m "$mode" -o "$output_dir/lj_$mode.h" "${modules[@]}"
done
"$output_dir/buildvm" -m folddef -o "$output_dir/lj_folddef.h" lj_opt_fold.c
