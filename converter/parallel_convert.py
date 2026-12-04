"""CLI entry point for running concurrent video transcoding pipelines with file logging."""

import argparse
import logging
import os
import shutil
import sys
import time
from concurrent.futures import ProcessPoolExecutor, as_completed
from typing import List

from converter.detector import VIDEO_EXTENSIONS
from converter.transcode import transcode_to_h264
from dotenv import load_dotenv

load_dotenv(".env")

DRIVE_PATH = os.environ.get("DRIVE_PATH")


def app_root() -> str:
    """Return the repository root that contains this package."""
    return os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def is_inside(path: str, parent: str) -> bool:
    """Return True when path is parent or a file under parent."""
    path = os.path.abspath(path)
    parent = os.path.abspath(parent)
    try:
        return os.path.commonpath([path, parent]) == parent
    except ValueError:
        return False


def stage_to_local(video_files: List[str], source_root: str, stage_dir: str) -> List[str]:
    """Copy inputs one at a time so a CD or DVD is read sequentially.

    Args:
        video_files (List[str]): Source files discovered on the slow medium.
        source_root (str): Directory those paths were scanned from.
        stage_dir (str): Local folder that receives the copies.

    Returns:
        List[str]: Paths of the local copies, in the same order as video_files.
    """
    staged = []
    os.makedirs(stage_dir, exist_ok=True)
    for src in video_files:
        rel = os.path.relpath(src, source_root)
        dest = os.path.join(stage_dir, rel)
        if os.path.abspath(src) == os.path.abspath(dest):
            logging.info(f"Already staged: {rel}")
            staged.append(dest)
            continue

        os.makedirs(os.path.dirname(dest) or ".", exist_ok=True)
        if os.path.exists(dest) and os.path.getsize(dest) == os.path.getsize(src):
            logging.info(f"Already staged: {rel}")
        else:
            logging.info(f"Copying {rel} to {stage_dir}")
            try:
                shutil.copy2(src, dest)
            except OSError:
                if os.path.exists(dest):
                    os.remove(dest)
                raise
        staged.append(dest)
    return staged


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
    parser.add_argument(
        "--stage",
        action="store_true",
        help="Copy inputs into media_input one file at a time, then transcode the copies. Use for CD/DVD.",
    )
    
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

    logging.info(f"Discovered {total_files} candidate files.")

    if args.stage:
        stage_dir = os.path.join(app_root(), "media_input")
        if is_inside(target_path, stage_dir):
            logging.info("Input is already under media_input; skipping the local copy.")
        else:
            try:
                video_files = stage_to_local(video_files, target_path, stage_dir)
            except OSError as err:
                logging.error(f"Failed to stage input: {err}")
                sys.exit(1)
            target_path = stage_dir
        if args.output is None:
            args.output = os.path.join(app_root(), "media_output")
            logging.info(f"Writing transcoded files to {args.output}")

    logging.info(f"Spawning {args.workers} worker processes...")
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