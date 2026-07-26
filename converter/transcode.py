"""Module handling FFmpeg video transcoding operations and execution monitoring."""

import os
import subprocess
import time
from typing import Tuple
from converter.detector import check_codec


def transcode_to_h264(file_path: str, threads: int = 1) -> Tuple[bool, str, float]:
    """Transcodes an AV1 video file to H.264 profile using FFmpeg.

    Args:
        file_path (str): Path to the source video file.
        threads (int, optional): Thread cap for the FFmpeg process. Defaults to 1.

    Returns:
        Tuple[bool, str, float]:
            - Success status (bool)
            - Result description / error log (str)
            - Execution time in seconds (float)
    """
    start_time = time.time()
    filename = os.path.basename(file_path)
    temp_output = f"{file_path}.temp.mp4"

    if not os.path.isfile(file_path):
        return False, f"File not found: {filename}", 0.0

    current_codec = check_codec(file_path)
    if current_codec != "av1":
        return True, f"Skipped (Codec is '{current_codec}'): {filename}", 0.0

    cmd = [
        "ffmpeg", "-y", "-i", file_path,
        "-threads", str(threads),
        "-c:v", "libx264",
        "-preset", "ultrafast",
        "-profile:v", "main",
        "-level", "3.1",
        "-c:a", "copy",
        temp_output
    ]

    try:
        process = subprocess.run(cmd, capture_output=True, text=True, check=True)
        os.remove(file_path)
        os.rename(temp_output, file_path)
        elapsed = time.time() - start_time
        return True, f"Successfully converted {filename}", elapsed

    except subprocess.CalledProcessError as err:
        if os.path.exists(temp_output):
            os.remove(temp_output)
        error_msg = err.stderr.strip().split('\n')[-1] if err.stderr else "FFmpeg process error"
        return False, f"Failed converting {filename}: {error_msg}", time.time() - start_time
    except FileNotFoundError:
        return False, "FFmpeg binary is not installed or missing from PATH.", 0.0