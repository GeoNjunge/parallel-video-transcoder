"""VCD Extractor & Converter Tool.

Sequentially reads raw .DAT and .cda tracks from an optical drive and transcodes
them into cleanly named H.264 MP4 files.
"""

import os
import sys
import subprocess
import argparse
from typing import List
from dotenv import load_dotenv

load_dotenv(".env")

DRIVE_PATH=os.environ.get("DRIVE_PATH")

if not DRIVE_PATH:
    raise RuntimeError

def get_files(vcd_path: str) -> List[str]:
    """Finds and sorts all .DAT and .cda files in the VCD directory."""
    if not os.path.exists(vcd_path):
        print(f"Error: Path '{vcd_path}' does not exist.")
        sys.exit(1)

    files = [
        os.path.join(vcd_path, f)
        for f in os.listdir(vcd_path)
        if f.lower().endswith(".dat") or f.lower().endswith('.cda')
    ]
    files.sort()
    return files

def get_track_duration(file_path: str) -> str:
    """Uses ffprobe to extract track duration in MM:SS format."""
    cmd = [
        "ffprobe", "-v", "error",
        "-show_entries", "format=duration",
        "-of", "default=noprint_wrappers=1:nokey=1",
        file_path
    ]
    try:
        res = subprocess.run(cmd, capture_output=True, text=True, check=True)
        seconds = float(res.stdout.strip())
        mins, secs = divmod(int(seconds), 60)
        return f"{mins:02d}:{secs:02d}"
    except Exception:
        return "Unknown duration"


def rip_and_convert_vcd(vcd_path: str, output_dir: str, auto_name: bool = False) -> None:
    """Rips .DAT and .cda tracks sequentially from optical media to local H.264 files."""
    files = get_files(vcd_path)
    if not files:
        print("No .DAT or .cda files found in the specified path.")
        return

    os.makedirs(output_dir, exist_ok=True)
    total_tracks = len(files)
    print(f"\nFound {total_tracks} VCD tracks. Output directory: {output_dir}\n")

    for idx, dat_file in enumerate(files, start=1):
        raw_name = os.path.basename(dat_file)
        duration = get_track_duration(dat_file)

        if auto_name:
            track_title = f"Track_{idx:02d}"
        else:
            print(f"[{idx}/{total_tracks}] File: {raw_name} | Duration: {duration}")
            user_input = input(f"Enter track name for Track {idx} (Press Enter for 'Track_{idx:02d}'): ").strip()
            track_title = user_input if user_input else f"Track_{idx:02d}"

        # Clean filename to remove invalid characters
        safe_title = "".join(c for c in track_title if c.isalnum() or c in (" ", "_", "-")).rstrip()
        output_filename = f"{idx:02d} - {safe_title}.mp4"
        output_path = os.path.join(output_dir, output_filename)

        print(f"Ripping & Transcoding: {raw_name} -> {output_filename}...")

        cmd = [
            "ffmpeg", "-y",
            "-i", dat_file,
            "-c:v", "libx264",
            "-preset", "ultrafast",
            "-c:a", "aac",
            output_path
        ]

        try:
            # Execute linear single-pass extraction
            subprocess.run(cmd, check=True)
            print(f"Saved: {output_path}\n")
        except subprocess.CalledProcessError as e:
            print(f"Failed converting {raw_name}: {e}\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Rip and convert VCD CD .cda .DAT files to H.264 MP4")
    parser.add_argument("vcd_path", nargs="?", default="/mnt/i", help="Path to VCD MPEGAV directory")
    parser.add_argument("--output", "-o", default="./vcd_ripped", help="Output directory on local drive")
    parser.add_argument("--auto", action="store_true", help="Auto-number tracks without prompting for names")

    args = parser.parse_args()
    rip_and_convert_vcd(args.vcd_path, args.output, args.auto)
