set -eu
# xdg-desktop-portal-termfilechooser 1.5 wrapper ABI
multiple=$1 directory=$2 save=$3 suggested=$4 output=$5
unset PT_PICK_MULTIPLE PT_PICK_DIRECTORY PT_SAVE_NAME
umask 077
PT_PICKER_DIR=$(mktemp -d "$XDG_RUNTIME_DIR/fold-picker.XXXXXXXX")
export PT_PICKER_DIR PT_PICKER_OUTPUT="$PT_PICKER_DIR/selection"
trap 'rm -rf -- "$PT_PICKER_DIR"' EXIT
if [[ $save == 1 ]]; then
  filename=${suggested##*/}
  [[ -n $filename && $filename != . && $filename != .. ]] || exit 1
  export PT_SAVE_NAME="$filename"
elif [[ $directory == 1 ]]; then
  export PT_PICK_DIRECTORY=1
elif [[ $multiple == 1 ]]; then
  export PT_PICK_MULTIPLE=1
fi
folder=$suggested
if [[ ! -d $folder ]]; then folder=${folder%/*}; fi
if [[ $folder != /* || ! -d $folder ]]; then folder=$HOME; fi
starport fold --standalone "$folder" &
viewer=$!
trap 'kill "$viewer" 2>/dev/null || true' HUP INT TERM
while kill -0 "$viewer" 2>/dev/null; do
  if [[ -s $PT_PICKER_DIR/relay ]] && read -r relay < "$PT_PICKER_DIR/relay" &&
     [[ $relay =~ ^[0-9]+$ ]] && ! kill -0 "$relay" 2>/dev/null; then
    kill "$viewer" 2>/dev/null || true
    break
  fi
  sleep .1
done
wait "$viewer" || true
: > "$output"
if [[ -s $PT_PICKER_OUTPUT ]]; then
  cat "$PT_PICKER_OUTPUT" > "$output"
fi
