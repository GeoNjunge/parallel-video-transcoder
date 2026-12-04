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
git clone https://github.com/GeoNjunge/parallel-video-transcoder.git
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

`requirements.txt` installs the runtime dependency (`python-dotenv`) and the test tools. `setup.py` installs the package and the `transcode-cli` command. There is no extras group such as `[dev]`.

```bash
pip install --upgrade pip
pip install -r requirements.txt
pip install -e .
```

### 4. Optional environment file

`DRIVE_PATH` is optional. Copy the example only if you want the CLI to default to a directory when you do not pass one:

```bash
cp .env.example .env
```

```text
DRIVE_PATH=/path/to/media
```

An explicit command-line path works without this file.

---

## Execution & Workflow Interfaces

Make the POSIX script executable:

```bash
chmod +x run.sh
```

### Option A: Using the `run.sh` Shell Script

```bash
# Convert supported videos in a target directory
./run.sh convert /path/to/your/usb_drive

# Run the separate benchmark against a directory with an AV1 sample
./run.sh benchmark /path/to/your/usb_drive
```

### Option B: Direct Python invocation

```bash
# Run parallel transcode with 4 workers and a custom log path
python3 -m converter.parallel_convert /path/to/media --workers 4 --log output.log

# Same command after pip install -e .
transcode-cli /path/to/media --workers 4 --log output.log
```

### Converting VCD files to H.264

`utils/rip_vcd.py` reads `.DAT` and `.cda` tracks one at a time. It does not need `DRIVE_PATH`.

```bash
mkdir -p ~/vcd_album

# Prompt for each track name
python3 -m utils.rip_vcd /mnt/i/MPEGAV --output ~/vcd_album

# Or number tracks automatically
python3 -m utils.rip_vcd /mnt/i/MPEGAV --output ~/vcd_album --auto
```

A CD or DVD-RW has one laser. Reading it with several workers makes the drive seek between files. `--stage` copies each file into `media_input` first, then the worker pool reads those local copies. Transcoded files go to `media_output` unless you pass `--output`.

```bash
python3 -m converter.parallel_convert /mnt/i/MPEGAV --stage --workers 2
```

For a batch that is already on a hard disk or SSD, point the converter at that folder directly:

```bash
python3 -m converter.parallel_convert /path/to/media --output ~/vcd_album --workers 4
```

---

## Running Unit Tests

```bash
pytest --cov=converter --cov-report=term-missing
```
