"""Transcoder Microbenchmark Suite.

Measures multi-core execution throughput (FPS) and speedup factors across
sequential and process-pool execution strategies.
"""

import argparse
import os
import subprocess
import time
from concurrent.futures import ProcessPoolExecutor
from typing import Optional

VIDEO_EXTENSIONS = ('.mp4', '.mkv', '.avi', '.mov', '.m4v')
# Scratch directory for the timing files. They are deleted at the end of the run.
TEMP_OUT_DIR = "/tmp/transcode_bench"


def find_first_av1_file(root_dir: str) -> Optional[str]:
    """Scans directory tree to locate an AV1 encoded video for benchmarking.

    Args:
        root_dir (str): Root directory path to initiate recursive scan.

    Returns:
        Optional[str]: Absolute path to the first AV1 video found, or None.
    """
    for root, _, files in os.walk(root_dir):
        for file in files:
            if file.lower().endswith(VIDEO_EXTENSIONS):
                file_path = os.path.join(root, file)
                cmd = [
                    "ffprobe", "-v", "error", "-select_streams", "v:0", 
                    "-show_entries", "stream=codec_name", "-of", "default=noprint_wrappers=1:nokey=1", 
                    file_path
                ]
                try:
                    res = subprocess.run(cmd, capture_output=True, text=True, check=True)
                    if res.stdout.strip() == "av1":
                        return file_path
                except (subprocess.CalledProcessError, FileNotFoundError):
                    continue
    return None


def get_frame_count(file_path: str) -> Optional[int]:
    """Extracts total frame count from a video stream via ffprobe.

    Args:
        file_path (str): Target video file path.

    Returns:
        Optional[int]: Total number of frames detected, or None when unavailable.
    """
    cmd = [
        "ffprobe", "-v", "error", "-select_streams", "v:0", 
        "-show_entries", "stream=nb_frames", "-of", "default=noprint_wrappers=1:nokey=1", 
        file_path
    ]
    try:
        res = subprocess.run(cmd, capture_output=True, text=True, check=True)
        count = int(res.stdout.strip())
        if count < 0:
            return None
        return count
    except (subprocess.CalledProcessError, ValueError, FileNotFoundError):
        return None


def run_ffmpeg(file_path: str, output_path: str, threads: int = 1) -> None:
    """Executes FFmpeg H.264 transcoding with worker thread constraints.

    Args:
        file_path (str): Source input video file.
        output_path (str): Target output file destination.
        threads (int, optional): Thread cap for FFmpeg execution. Defaults to 1.

    Raises:
        subprocess.CalledProcessError: If FFmpeg execution fails.
    """
    cmd = [
        "ffmpeg", "-y", "-i", file_path,
        "-threads", str(threads),
        "-c:v", "libx264", "-preset", "ultrafast", "-profile:v", "main", "-level", "3.1",
        "-c:a", "copy", output_path
    ]
    subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True)


def _format_run(duration: float, total_frames: Optional[int]) -> str:
    """Format a benchmark run. FPS is omitted when the frame count is unknown."""
    if not total_frames or duration <= 0:
        return f"{duration:.2f}s"
    fps = (total_frames * 2) / duration
    return f"{duration:.2f}s ({fps:.1f} FPS)"


def main():
    parser = argparse.ArgumentParser(description="Transcoder Microbenchmark Suite")
    parser.add_argument("path", nargs="?", default=".", help="Directory to scan for AV1 test sample")
    args = parser.parse_args()

    os.makedirs(TEMP_OUT_DIR, exist_ok=True)
    test_file = find_first_av1_file(os.path.abspath(args.path))
    
    if not test_file:
        print("Error: No AV1 sample video found to execute benchmarks.")
        return

    print(f"Target Test File: {os.path.basename(test_file)}")
    total_frames = get_frame_count(test_file)
    if total_frames is None:
        print("Frame count unavailable; reporting execution time and speedup without FPS.")
    
    out1 = os.path.join(TEMP_OUT_DIR, "bench_seq1.mp4")
    out2 = os.path.join(TEMP_OUT_DIR, "bench_seq2.mp4")
    
    # Run 1: Sequential Execution (1 Core)
    print("\n[1/2] Running Benchmark: Sequential Baseline (1 Worker Thread)...")
    start_seq = time.time()
    run_ffmpeg(test_file, out1, threads=1)
    run_ffmpeg(test_file, out2, threads=1)
    seq_duration = time.time() - start_seq
    print(f"Sequential Execution Time: {_format_run(seq_duration, total_frames)}")

    for path in (out1, out2):
        if os.path.exists(path):
            os.remove(path)

    # Run 2: Core-Bounded Parallel Pipeline (2 Workers)
    print("\n[2/2] Running Benchmark: Parallel Pipeline (2 Worker Processes)...")
    start_para = time.time()
    
    with ProcessPoolExecutor(max_workers=2) as executor:
        f1 = executor.submit(run_ffmpeg, test_file, out1, 1)
        f2 = executor.submit(run_ffmpeg, test_file, out2, 1)
        f1.result()
        f2.result()
            
    para_duration = time.time() - start_para
    print(f"Parallel Execution Time:   {_format_run(para_duration, total_frames)}")

    for path in (out1, out2):
        if os.path.exists(path):
            os.remove(path)

    # Performance Metrics
    speedup = seq_duration / para_duration if para_duration else 0.0
    efficiency = (speedup / 2) * 100
    
    print("\n" + "=" * 50)
    print("PERFORMANCE ANALYSIS SUMMARY")
    print("=" * 50)
    print(f"• Total Speedup Factor  : {speedup:.2f}x faster")
    print(f"• Parallel Efficiency   : {efficiency:.1f}%")
    if total_frames and seq_duration > 0 and para_duration > 0:
        seq_fps = (total_frames * 2) / seq_duration
        para_fps = (total_frames * 2) / para_duration
        print(f"• Throughput Delta      : +{para_fps - seq_fps:.1f} FPS")
    print("=" * 50)

if __name__ == "__main__":
    main()
