#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
mkdir -p obj bin
printf '%s\n' src/*.cpp | xargs -n1 -P"${COMPILE_JOBS:-4}" bash -c 'g++ -std=c++17 -pthread -O2 -Wno-comment -I./src/OpenCL/include -c "$0" -o "obj/$(basename "$0" .cpp).o"'
g++ -pthread obj/*.o -l:libOpenCL.so.1 -o bin/wind
