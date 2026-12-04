#!/usr/bin/env bash
# Check a conversion of the fixture from smoke_samples.sh.
# Usage: smoke_assert.sh INPUT_DIR OUTPUT_DIR LOG_FILE
set -euo pipefail

input=${1:?usage: smoke_assert.sh INPUT_DIR OUTPUT_DIR LOG_FILE}
output=${2:?}
log=${3:?}

video_codec() {
  ffprobe -v error -select_streams v:0 -show_entries stream=codec_name \
    -of default=noprint_wrappers=1:nokey=1 "$1" | head -n 1
}

audio_codec() {
  ffprobe -v error -select_streams a:0 -show_entries stream=codec_name \
    -of default=noprint_wrappers=1:nokey=1 "$1" | head -n 1
}

expect_h264() {
  local file=$1
  test -s "$file"
  test "$(video_codec "$file")" = "h264"
  test "$(audio_codec "$file")" = "aac"
}

expect_h264 "$output/sample_av1.mp4"
expect_h264 "$output/sample_mpeg1.mp4"
expect_h264 "$output/sample_mpeg2.mp4"
expect_h264 "$output/album_track.mp4"
expect_h264 "$output/sample_vcd.mp4"

test ! -e "$output/sample_h264.mp4"
if [[ -f "$input/sample_vp9.mkv" ]]; then
  test ! -e "$output/sample_vp9.mp4"
fi

# Sources stay in place and keep their original codecs.
test "$(video_codec "$input/sample_av1.mp4")" = "av1"
test "$(video_codec "$input/sample_h264.mp4")" = "h264"
test "$(video_codec "$input/sample_mpeg1.avi")" = "mpeg1video"
test "$(video_codec "$input/sample_mpeg2.mkv")" = "mpeg2video"
test "$(video_codec "$input/album/track.mkv")" = "mpeg2video"
test "$(video_codec "$input/sample_vcd.dat")" = "mpeg2video"
(cd "$input" && sha256sum -c SHA256SUMS)

grep -q "Successfully converted sample_av1.mp4" "$log"
grep -q "Successfully converted sample_mpeg1.avi" "$log"
grep -q "Successfully converted sample_mpeg2.mkv" "$log"
grep -q "Successfully converted track.mkv" "$log"
grep -q "Successfully converted sample_vcd.dat" "$log"
grep -q "Skipped (Codec is 'h264'): sample_h264.mp4" "$log"
if [[ -f "$input/sample_vp9.mkv" ]]; then
  grep -q "Skipped (Codec is 'vp9'): sample_vp9.mkv" "$log"
fi
grep -q "Pipeline finished" "$log"
if grep -E "\[ERROR\]" "$log"; then
  echo "Transcoder log contains errors." >&2
  exit 1
fi
