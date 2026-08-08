"""Module handling FFmpeg video transcoding operations and execution monitoring."""

import os
import subprocess
import time
from typing import Tuple, Optional
from converter.detector import check_codec

# Codecs that require transcoding to H.264 for legacy compatibility
TARGET_CODECS = {"av1", "mpeg1video", "mpeg2video", "mp4"}


def transcode_to_h264(file_path: str, threads: int = 1, output_dir: Optional[str] = None) -> Tuple[bool, str, float]:
    """Transcodes legacy or AV1 video files to H.264 MP4 containers using FFmpeg.

    Args:
        file_path (str): Path to the source video file.
        threads (int, optional): Thread cap for FFmpeg. Defaults to 1.
        output_dir (str, optional): Target directory for converted output. 
                                    If None, replaces source file in-place.

    Returns:
        Tuple[bool, str, float]: (Success status, Result message, Execution time)
    """
    start_time = time.time()
    filename = os.path.basename(file_path)
    base_name, _ = os.path.splitext(filename)

    if not os.path.isfile(file_path):
        return False, f"File not found: {filename}", 0.0

    current_codec = check_codec(file_path)
    if current_codec not in TARGET_CODECS:
        return True, f"Skipped (Codec is '{current_codec}'): {filename}", 0.0

    # Determine output target path
    if output_dir:
        os.makedirs(output_dir, exist_ok=True)
        final_output = os.path.join(output_dir, f"{base_name}.mp4")
        temp_output = os.path.join(output_dir, f"{base_name}.temp.mp4")
    else:
        final_output = file_path
        temp_output = f"{file_path}.temp.mp4"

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

        if output_dir:
            os.rename(temp_output, final_output)
        else:
            os.remove(file_path)
            os.rename(temp_output, final_output)

        elapsed = time.time() - start_time
        return True, f"Successfully converted {filename} -> {os.path.basename(final_output)}", elapsed

    except subprocess.CalledProcessError as err:
        if os.path.exists(temp_output):
            os.remove(temp_output)
        error_msg = err.stderr.strip().split('\n')[-1] if err.stderr else "FFmpeg process error"
        return False, f"Failed converting {filename}: {error_msg}", time.time() - start_time
    except FileNotFoundError:
        return False, "FFmpeg binary is missing from PATH.", 0.0