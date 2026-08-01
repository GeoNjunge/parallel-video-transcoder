### `SETUP.md`

# Installation & Setup Guide

This guide walks you through setting up system dependencies, virtual environments, usage modes, and testing infrastructure for the **Parallel Video Transcoder**.

---

## System Prerequisites

The underlying processing engine relies on `ffmpeg` and `ffprobe` multimedia binaries to inspect containers and transcode video streams.

### 1. Install System Multimedia Binaries

* **Linux (Ubuntu / Debian / WSL):**
  ```bash
  sudo apt update && sudo apt install -y ffmpeg
  ```

* **macOS (via Homebrew):**
    ```bash
    brew install ffmpeg

    ```


* **Windows (via Winget / Chocolatey):**
    ```cmd
    winget install Gyan.FFmpeg
    ```



Verify installation by checking that both binaries are accessible in your path:

```bash
ffmpeg -version
ffprobe -version

```

---

## Python Environment Setup

### 1. Clone the Repository

```bash
git clone [https://github.com/GeoNjunge/parallel-video-transcoder.git](https://github.com/GeoNjunge/parallel-video-transcoder.git)
cd parallel-video-transcoder

```

### 2. Initialize Virtual Environment

Create and activate an isolated Python 3 environment to manage packages cleanly:

```bash
# Create virtual environment
python3 -m venv venv

# Activate environment (Linux / macOS)
source venv/bin/activate

# Activate environment (Windows PowerShell)
# .\venv\Scripts\Activate.ps1

```

### 3. Install Python Dependencies

Install testing frameworks and coverage modules:

```bash
pip install --upgrade pip
pip install -r requirements.txt

```

---

## Execution & Workflow Interfaces

Make the universal POSIX script executable:

```bash
chmod +x run.sh

```

### Option A: Using the `run.sh` Shell Script

The shell script routes standard CLI invocations:

```bash
# Convert all AV1 videos in a target directory
./run.sh convert /path/to/your/usb_drive

# Run performance microbenchmarks against an AV1 sample
./run.sh benchmark /path/to/your/usb_drive

```

### Option B: Direct Python Script Invocation

For fine-grained control over process workers or custom log output paths:

```bash
# Run parallel transcode with 4 workers and custom log destination
python3 converter/parallel_convert.py /path/to/media --workers 4 --log output.log

# Run standalone codec inspector
python3 utils/check_codec.py /path/to/media

```
# Converting VCD files to h264 e.g on a CD
# mount cd

# Create local folder for converted VCD tracks
mkdir -p ~/vcd_album

# Execute parallel transcoding from optical drive to local folder
python3 -m converter.parallel_convert /mnt/i/MPEGAV --output ~/vcd_album --workers 4

---

## Running Unit Tests & CI Pipeline

Run the full unit test suite using `pytest`:

```bash
# Run tests with terminal coverage summary
pytest --cov=converter --cov-report=term-missing

```