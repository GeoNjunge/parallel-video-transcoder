"""CLI entry point for running concurrent video transcoding pipelines with file logging."""

import argparse
import logging
import os
import sys
import time
from concurrent.futures import ProcessPoolExecutor, as_completed

from converter.detector import VIDEO_EXTENSIONS
from converter.transcode import transcode_to_h264
from dotenv import load_dotenv

load_dotenv(".env")

DRIVE_PATH = os.environ.get("DRIVE_PATH")

def setup_logging(log_file: str = "transcoder.log") -> None:
    """Configures multi-destination logging to stdout and file.

    Args:
        log_file (str): Output file path for log entries. Defaults to 'transcoder.log'.
    """
    logger = logging.getLogger()
    logger.setLevel(logging.INFO)
    formatter = logging.Formatter("%(asctime)s [%(levelname)s] %(message)s", datefmt="%H:%M:%S")

    # Console Handler
    ch = logging.StreamHandler(sys.stdout)
    ch.setFormatter(formatter)
    logger.addHandler(ch)

    # File Handler
    fh = logging.FileHandler(log_file, mode="a", encoding="utf-8")
    fh.setFormatter(formatter)
    logger.addHandler(fh)


def main() -> None:
    parser = argparse.ArgumentParser(description="Parallel AV1 to H.264 Video Transcoder")

    parser.add_argument("path", nargs="?", default=DRIVE_PATH, help="Target directory containing video files")
    parser.add_argument("--output", type=str, default=None, help="Output directory for transcoded files (useful for read-only optical drives)")
    parser.add_argument("--workers", type=int, default=os.cpu_count() or 2, help="Number of concurrent process workers")
    parser.add_argument("--log", type=str, default="transcoder.log", help="Path to log output file")
    
    args = parser.parse_args()

    setup_logging(args.log)

    if not args.path:
        logging.error("No input path provided. Pass a directory or set DRIVE_PATH in the environment.")
        sys.exit(1)

    if args.workers < 1:
        logging.error(f"Worker count must be a positive integer, got {args.workers}.")
        sys.exit(1)

    target_path = os.path.abspath(args.path)

    if not os.path.isdir(target_path):
        logging.error(f"Target path is not a directory: {target_path}")
        sys.exit(1)

    logging.info(f"Pipeline started | Target: {target_path} | Workers: {args.workers}")

    video_files = []
    for root, _, files in os.walk(target_path):
        for file in files:
            if file.lower().endswith(VIDEO_EXTENSIONS):
                video_files.append(os.path.join(root, file))

    total_files = len(video_files)
    if total_files == 0:
        logging.info("No matching video files found.")
        return

    logging.info(f"Discovered {total_files} candidate files. Spawning worker processes...")
    global_start = time.time()

    with ProcessPoolExecutor(max_workers=args.workers) as executor:
        futures = {
            executor.submit(transcode_to_h264, f, 1, args.output, target_path): f 
            for f in video_files
        }

        for i, future in enumerate(as_completed(futures), 1):
            source = futures[future]
            try:
                success, message, elapsed = future.result()
            except Exception as err:
                logging.error(f"[{i}/{total_files}] Unexpected failure for {os.path.basename(source)}: {err}")
                continue

            if success:
                logging.info(f"[{i}/{total_files}] {message} ({elapsed:.2f}s)")
            else:
                logging.error(f"[{i}/{total_files}] {message}")

    total_elapsed = time.time() - global_start
    logging.info(f"Pipeline finished in {total_elapsed:.2f}s. Log saved to '{args.log}'.")


if __name__ == "__main__":
    main()