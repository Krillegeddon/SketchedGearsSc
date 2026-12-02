#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
export PATH="$HOME/.cargo/bin:$PATH"
python3 tools/generate_models.py
python3 tools/make_manifest.py
cargo build --locked --release --target wasm32-unknown-unknown
wasm-tools component new target/wasm32-unknown-unknown/release/sketched_gears_sc.wasm -o sketched-gears-sc/sketched-gears-sc.wasm
solidcraft-cli plugin check sketched-gears-sc > /dev/null
printf 'Built and checked sketched-gears-sc/sketched-gears-sc.wasm\n'
