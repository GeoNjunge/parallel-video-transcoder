"""Module for media inspection and codec detection using ffprobe."""

import os
import subprocess
from typing import Tuple

VIDEO_EXTENSIONS: Tuple[str, ...] = ('.mp4', '.mkv', '.avi', '.mov', '.m4v', '.dat')


def check_codec(file_path: str) -> str:
    """Inspects a video file's primary video stream using ffprobe.

    Args:
        file_path (str): Absolute or relative path to the target video file.

    Returns:
        str: Detected video codec name (e.g., 'av1', 'h264'), or 'unknown' if detection fails.

    Raises:
        FileNotFoundError: If the target file does not exist.
    """
    if not os.path.isfile(file_path):
        raise FileNotFoundError(f"Media file not found: {file_path}")

    cmd = [
        "ffprobe", "-v", "error",
        "-select_streams", "v:0",
        "-show_entries", "stream=codec_name",
        "-of", "default=noprint_wrappers=1:nokey=1",
        file_path
    ]
    try:
        result = subprocess.run(cmd, capture_output=True, text=True, check=True, timeout=15)
        codec = result.stdout.strip().lower()
        return codec if codec else "unknown"
    except (subprocess.CalledProcessError, subprocess.TimeoutExpired, FileNotFoundError):
        return "unknown"


def get_video_metadata(file_path: str) -> Tuple[str, str]:
    """Extracts codec name and resolution from a video container.

    Args:
        file_path (str): Path to the video file.

    Returns:
        Tuple[str, str]: A tuple containing (codec_name, resolution_str).
                         Returns ('unknown', 'unknown') on failure.
    """
    if not os.path.isfile(file_path):
        return ("unknown", "unknown")

    cmd = [
        "ffprobe", "-v", "error",
        "-select_streams", "v:0",
        "-show_entries", "stream=codec_name,width,height",
        "-of", "default=noprint_wrappers=1:nokey=1",
        file_path
    ]
    try:
        result = subprocess.run(cmd, capture_output=True, text=True, check=True, timeout=15)
        lines = result.stdout.strip().split('\n')
        if len(lines) >= 3:
            return (lines[0], f"{lines[1]}x{lines[2]}")
        return (lines[0] if lines else "unknown", "unknown")
    except (subprocess.CalledProcessError, subprocess.TimeoutExpired, FileNotFoundError):
        return ("unknown", "unknown")