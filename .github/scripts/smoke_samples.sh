#!/usr/bin/env bash
# Build a tiny fixture directory: AV1 (must convert), MPEG-1, MPEG-2,
# a nested MPEG-2 file, H.264 (must be skipped), and VP9 when the encoder exists.
set -euo pipefail

dest=${1:?usage: smoke_samples.sh DEST_DIR}
mkdir -p "$dest/album"

encoders=$(ffmpeg -hide_banner -encoders)

if grep -q libsvtav1 <<< "$encoders"; then
  av1_args=(-c:v libsvtav1 -preset 12 -crf 50)
elif grep -q libaom-av1 <<< "$encoders"; then
  av1_args=(-c:v libaom-av1 -cpu-used 8 -crf 50 -b:v 0)
else
  echo "No supported AV1 encoder found." >&2
  exit 1
fi
# Use a small 160x120 resolution and a supported
# MPEG-1/MPEG-2 frame rate of 25 fps.
# One second keeps the Docker Hub job short.
base=(
  -hide_banner
  -loglevel error
  -y
  -f lavfi -i "testsrc=size=160x120:rate=25"
  -f lavfi -i "anullsrc=channel_layout=stereo:sample_rate=44100"
  -t 1
  -pix_fmt yuv420p
)

ffmpeg "${base[@]}" "${av1_args[@]}" -c:a aac -b:a 64k "$dest/sample_av1.mp4"
ffmpeg "${base[@]}" -c:v libx264 -preset ultrafast -c:a aac -b:a 64k "$dest/sample_h264.mp4"
ffmpeg "${base[@]}" -c:v mpeg1video -c:a mp2 "$dest/sample_mpeg1.avi"
ffmpeg "${base[@]}" -c:v mpeg2video -c:a mp2 "$dest/sample_mpeg2.mkv"
ffmpeg "${base[@]}" -c:v mpeg2video -c:a mp2 "$dest/album/track.mkv"
ffmpeg "${base[@]}" -c:v mpeg2video -c:a mp2 -f mpeg "$dest/sample_vcd.dat"

if grep -q libvpx-vp9 <<< "$encoders"; then
  ffmpeg "${base[@]}" -c:v libvpx-vp9 \
    -deadline realtime -cpu-used 8 -b:v 200k \
    -c:a libopus "$dest/sample_vp9.mkv"
fi

video_codec() {
  ffprobe -v error -select_streams v:0 -show_entries stream=codec_name \
    -of default=noprint_wrappers=1:nokey=1 "$1" | head -n 1
}

test "$(video_codec "$dest/sample_av1.mp4")" = "av1"
test "$(video_codec "$dest/sample_h264.mp4")" = "h264"
test "$(video_codec "$dest/sample_mpeg1.avi")" = "mpeg1video"
test "$(video_codec "$dest/sample_mpeg2.mkv")" = "mpeg2video"
test "$(video_codec "$dest/album/track.mkv")" = "mpeg2video"
test "$(video_codec "$dest/sample_vcd.dat")" = "mpeg2video"
if [[ -f "$dest/sample_vp9.mkv" ]]; then
  test "$(video_codec "$dest/sample_vp9.mkv")" = "vp9"
fi

(
  cd "$dest"
  find . -type f ! -name SHA256SUMS -print0 | sort -z | xargs -0 sha256sum > SHA256SUMS
)
