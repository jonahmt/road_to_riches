#!/usr/bin/env bash
set -euo pipefail

if [[ $# -lt 1 ]]; then
  printf 'Usage: %s VANILLA-FILES [--output DIR] [--node EXECUTABLE]\n' "$0" >&2
  exit 2
fi

dump_root="$1"
shift
output_dir='.runtime/fortune-street-characters'
explicit_output=0
node_bin="${NODE:-node}"
python_bin="${PYTHON:-python3}"
while [[ $# -gt 0 ]]; do
  case "$1" in
    --output)
      [[ $# -ge 2 ]] || { printf 'Missing value for --output\n' >&2; exit 2; }
      output_dir="$2"
      explicit_output=1
      shift 2
      ;;
    --node)
      [[ $# -ge 2 ]] || { printf 'Missing value for --node\n' >&2; exit 2; }
      node_bin="$2"
      shift 2
      ;;
    *)
      printf 'Unknown option: %s\n' "$1" >&2
      exit 2
      ;;
  esac
done

if [[ "$explicit_output" == 1 && -d "$output_dir" && -n "$(ls -A "$output_dir")" ]]; then
  printf 'Output directory must be fresh or empty: %s\n' "$output_dir" >&2
  exit 2
fi
mkdir -p "$output_dir"
files="$dump_root/files"
"$node_bin" tools/export_fortune_street_characters.mjs \
  --archive "$files/custom/ch_mii_01.cmpres" \
  --model ch_mii_01 \
  --scene-model \
  --animation-archive "$files/chara/ch_mii_mot.cmpres" \
  --clip 100 --clip 101 --clip 300_02 --clip 300_01 \
  --clip 400_s --clip 400_m --clip 400_e \
  --replace-texture ch_mii_men01=ch_mii_men02 \
  --material-color 'Mii_skin=#f0d8c4' \
  --out "$output_dir/ch_mii_01.glb"

for code in ddk ctr dkk; do
  "$node_bin" tools/export_fortune_street_characters.mjs \
    --archive "$files/chara/ch_nt_${code}.brres" \
    --clip "ch_nt_${code}_stand_02" \
    --clip "ch_nt_${code}_dice_s" \
    --clip "ch_nt_${code}_dice_m" \
    --clip "ch_nt_${code}_dice_e" \
    --clip "ch_nt_${code}_goal" \
    --out "$output_dir/ch_nt_${code}.glb"
done

"$python_bin" tools/fortune_street_mii.py \
  "$files/chara/RFLRes01.arc" \
  "$dump_root/sys/main.dol" \
  --profile-offset 0x44a66a \
  --output "$output_dir/guest-b-head.glb"

printf 'Castle Trodain character GLBs are in %s/\n' "$output_dir"
