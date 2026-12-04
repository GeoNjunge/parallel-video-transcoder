"""Module handling FFmpeg video transcoding operations and execution monitoring."""

import hashlib
import os
import subprocess
import time
from typing import Tuple, Optional
from converter.detector import check_codec

# Codecs that require transcoding to H.264 for legacy compatibility.
# MP4 is a container, not a video codec, so it is intentionally absent.
TARGET_CODECS = {"av1", "mpeg1video", "mpeg2video"}


def _unique_mp4_path(directory: str, base_name: str, source_path: str) -> str:
    """Pick an MP4 path, adding a numeric suffix when another file already uses the name."""
    candidate = os.path.join(directory, f"{base_name}.mp4")
    if os.path.abspath(candidate) == os.path.abspath(source_path) or not os.path.exists(candidate):
        return candidate

    index = 2
    while True:
        candidate = os.path.join(directory, f"{base_name}_{index}.mp4")
        if not os.path.exists(candidate):
            return candidate
        index += 1


def _scoped_base_name(file_path: str, base_name: str, source_root: Optional[str]) -> str:
    """Prefix the file name with its folder so flattened outputs do not collide."""
    if not source_root:
        return base_name

    rel_dir = os.path.relpath(
        os.path.dirname(os.path.abspath(file_path)),
        os.path.abspath(source_root),
    )
    if rel_dir in (".", os.curdir) or rel_dir.startswith(".."):
        return base_name
    return f"{rel_dir.replace(os.sep, '_')}_{base_name}"


def transcode_to_h264(
    file_path: str,
    threads: int = 1,
    output_dir: Optional[str] = None,
    source_root: Optional[str] = None,
) -> Tuple[bool, str, float]:
    """Transcodes legacy or AV1 video files to H.264 MP4 containers using FFmpeg.

    Args:
        file_path (str): Path to the source video file.
        threads (int, optional): Thread cap for FFmpeg. Defaults to 1.
        output_dir (str, optional): Target directory for converted output.
                                    If None, an existing .mp4 is replaced in place.
                                    Other extensions are left unchanged and an MP4 is written beside them.
        source_root (str, optional): Directory the batch was scanned from.
                                    Subfolders are included in the output name so
                                    files that share a basename stay distinct.

    Returns:
        Tuple[bool, str, float]: (Success status, Result message, Execution time)
    """
    start_time = time.time()
    filename = os.path.basename(file_path)
    base_name, _ = os.path.splitext(filename)

    if not os.path.isfile(file_path):
        return False, f"File not found: {filename}", 0.0

    current_codec = check_codec(file_path)
    if not current_codec or current_codec == "unknown":
        return False, f"Failed to detect codec: {filename}", time.time() - start_time
    if current_codec not in TARGET_CODECS:
        return True, f"Skipped (Codec is '{current_codec}'): {filename}", 0.0

    # Non-MP4 inputs keep their original file. MP4 bytes are written to a sibling .mp4.
    extension = os.path.splitext(filename)[1].lower()
    scoped_name = _scoped_base_name(file_path, base_name, source_root)
    if output_dir:
        os.makedirs(output_dir, exist_ok=True)
        if source_root:
            final_output = os.path.join(output_dir, f"{scoped_name}.mp4")
        else:
            final_output = _unique_mp4_path(output_dir, scoped_name, file_path)
    elif extension == ".mp4":
        final_output = file_path
    else:
        parent = os.path.dirname(os.path.abspath(file_path)) or "."
        final_output = _unique_mp4_path(parent, scoped_name, file_path)

    token = hashlib.sha1(os.path.abspath(file_path).encode("utf-8")).hexdigest()[:8]
    temp_dir = os.path.dirname(os.path.abspath(final_output)) or "."
    temp_stem = os.path.splitext(os.path.basename(final_output))[0]
    temp_output = os.path.join(temp_dir, f".{temp_stem}.{token}.temp.mp4")

    cmd = [
        "ffmpeg", "-y", "-i", file_path,
        "-threads", str(threads),
        "-c:v", "libx264",
        "-preset", "ultrafast",
        "-profile:v", "main",
        "-level", "3.1",
        "-c:a", "aac",
        temp_output
    ]

    try:
        subprocess.run(cmd, capture_output=True, text=True, check=True)
    except subprocess.CalledProcessError as err:
        if os.path.exists(temp_output):
            os.remove(temp_output)
        error_msg = err.stderr.strip().split('\n')[-1] if err.stderr else "FFmpeg process error"
        return False, f"Failed converting {filename}: {error_msg}", time.time() - start_time
    except FileNotFoundError:
        if os.path.exists(temp_output):
            os.remove(temp_output)
        return False, "FFmpeg binary is missing from PATH.", 0.0

    try:
        os.replace(temp_output, final_output)
    except OSError as err:
        if os.path.exists(temp_output):
            os.remove(temp_output)
        return False, f"Failed replacing {filename}: {err}", time.time() - start_time

    elapsed = time.time() - start_time
    return True, f"Successfully converted {filename} -> {os.path.basename(final_output)}", elapsed