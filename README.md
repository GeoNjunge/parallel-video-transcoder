# Parallel Video Transcoder

A parallel CPU transcoding pipeline for older smart TVs that cannot play AV1. It checks each file with FFprobe, skips video that is already H.264, and converts AV1, MPEG-1, and MPEG-2 to H.264 in an MP4 container. Work is spread across a pool of processes, with each FFmpeg process limited to one thread so the jobs do not all fight over the same cores.

---

## The Origin: Digitizing Media for Dad's Legacy TV

This project originated from a real-world hardware incompatibility issue. My dad wanted to digitize his older video collection and convert downloaded and CD files onto a FAT32 USB drive to watch on his living room TV. However, modern video downloaders frequently compress files using the newer **AV1 codec**.

When plugged into my dad's legacy non-Android smart TV, every video threw a frustrating **"Unsupported Format"** error.

Legacy television architectures rely on fixed-function Application-Specific Integrated Circuits (ASICs) designed long before AV1 hardware decoding existed. Unable to parse the AV1 bitstream, the TV rejected the files. To fix this without spending hours manually converting media files one by one, I built this parallel transcoding pipeline transforming a restrictive hardware bottleneck into an optimized multi-core media processing showcase.

---

## Repository Architecture

```text
parallel-video-transcoder/
├── .github/
│   └── workflows/
│       ├── test.yml             # Pytest on Python 3.9, 3.10, and 3.11
│       ├── docker-publish.yml   # Docker image build and Docker Hub publish
│       └── smoke.yml            # Pull the Docker Hub image, follow the install docs, convert short clips
├── converter/
│   ├── detector.py              # ffprobe wrappers and metadata inspection
│   ├── transcode.py             # FFmpeg execution and error handling
│   └── parallel_convert.py      # CLI entry point for parallel execution
├── docs/
│   ├── ARCHITECTURE.md          # System design and execution flow
│   └── CONTRIBUTORS.md          # Contribution guidelines
├── tests/
│   ├── test_detector.py         # Pytest suite for metadata parsing
│   ├── test_transcode.py        # Pytest suite for transcode logic and CLI help
│   └── test_stage.py            # Pytest suite for the sequential media copy
├── utils/
│   ├── benchmark.py             # Separate sequential vs. process-pool benchmark
│   └── rip_vcd.py               # Sequential VCD .DAT / .cda ripper
├── Dockerfile                   # Single-stage image with FFmpeg and Python
├── docker-compose.yml           # Local volume mapping and container runtime
├── requirements.txt             # Runtime and test dependencies
├── setup.py                     # Package metadata and transcode-cli entry point
├── run.sh                       # POSIX shell entry point
├── SETUP.md                     # Manual system installation guide
└── README.md                    # Core system documentation

```

---

## How the pipeline uses the CPU

Transcoding several files at once can overload a small CPU, including a virtualized environment such as WSL. A few small limits keep the work predictable.

### 1. Worker processes and FFmpeg thread limits

One FFmpeg process will try to use every core it can see. Starting several of those at the same time oversubscribes the machine. This project uses `ProcessPoolExecutor` to run a fixed number of worker processes, and each FFmpeg command is started with `-threads 1`. The worker count and the thread cap are what keep the number of active encode threads from growing without a bound. They do not pin work to specific cores.

### 2. Where the benchmark writes files

`utils/benchmark.py` is a separate tool from normal conversion. It writes temporary outputs under `/tmp/transcode_bench` and deletes them when the run finishes. That path is scratch space for the timing files, on whatever filesystem `/tmp` happens to be.

### 3. Codec check before encoding

`converter/detector.py` runs FFprobe and reads the video codec name. AV1, MPEG-1, and MPEG-2 are transcoded. Other recognized codecs, including H.264, are skipped. If FFprobe returns nothing or fails, detection is reported as an error instead of a successful skip.

### 4. Audio encoding

Production conversion in `converter/transcode.py` encodes audio as AAC (`-c:a aac`) so the MP4 has a widely supported audio track. The benchmark copies the audio stream (`-c:a copy`) so its timing stays focused on the video encode.

---

## Containerization & CI/CD Pipeline

The project is packaged as a standalone Docker image and automatically published via GitHub Actions.

### 1. Running with Docker Compose (Recommended)

Mount your local video input and output folders without installing `ffmpeg` or `python` on the host machine. Compose passes the input directory, output directory, and worker count for you:

```bash
mkdir -p media_input media_output
docker compose up

```

### 2. Running directly via Docker Hub Image

The image entry point is the converter CLI, so the container still needs a directory argument:

```bash
docker pull unfitbeard/parallel-video-transcoder:latest

docker run --rm \
  -v /path/to/your/input:/app/media_input \
  -v /path/to/your/output:/app/media_output \
  unfitbeard/parallel-video-transcoder:latest \
  /app/media_input --output /app/media_output --workers 4

```

GitHub Actions pulls `unfitbeard/parallel-video-transcoder:latest` after each published build, and again every Monday. That job runs the Docker command above against short generated AV1, MPEG-1, and MPEG-2 clips, and checks that H.264 files are left alone. A second job follows the native install steps below (`ffmpeg`, a virtualenv, `pip install -e .`, `transcode-cli`, and `./run.sh`) on every push and pull request. Run the workflow by hand from the Actions tab when you want to recheck the published image without pulling it locally.

---

## Local Setup & Native Execution

### Prerequisites

If running natively without Docker, ensure `ffmpeg` and `ffprobe` binaries are available in your system path.

* **Linux / Debian / WSL:**

```bash
sudo apt update && sudo apt install ffmpeg -y

```

* **macOS:**

```bash
brew install ffmpeg

```

### Installation

1. **Clone the repository:**

```bash
git clone https://github.com/GeoNjunge/parallel-video-transcoder.git
cd parallel-video-transcoder

```

2. **Initialize Python virtual environment and install the package:**

```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
pip install -e .

```

`pip install -e .` registers the `transcode-cli` command from `setup.py`. A `.env` file is optional. Copy `.env.example` to `.env` and set `DRIVE_PATH` only if you want a default input directory. Passing a path on the command line does not require it.

3. **Set execution permissions:**

```bash
chmod +x run.sh

```

---

## Native Usage Instructions

Use the POSIX wrapper script (`run.sh`) to execute conversion or evaluation workloads:

```bash
# Run production parallel transcoding on a specific directory/USB path
./run.sh convert /path/to/media/folder

# Run the separate benchmark against a directory that contains an AV1 sample
./run.sh benchmark /path/to/media/folder

```

Or call the module directly:

```bash
python3 -m converter.parallel_convert /path/to/media/folder --workers 4

# CD or DVD: copy one file at a time into media_input, then transcode the copies
python3 -m converter.parallel_convert /mnt/i/MPEGAV --stage --workers 2

```

After `pip install -e .`, the same CLI is available as `transcode-cli`.

---

## Benchmark & Performance Summary

These figures are from one earlier run on a 480p AV1 file, `05 - The World Is A Cycle by Richie Spice.mp4`. The benchmark encoded that file twice with one FFmpeg thread, then again with two worker processes. Audio was copied, not re-encoded. This is a historical result from that run, not a claim about every machine.

| Metric | Sequential Baseline (1 Worker) | Bounded Parallel Pipeline (2 Workers) |
| --- | --- | --- |
| **Wall-Clock Duration** | `30.31s` | `21.07s` |
| **Transcoding Throughput** | `463.2 FPS` | `666.5 FPS` |
| **Speedup Factor** | **1.0x (Baseline)** | **1.44x Faster** |

*Parallel efficiency on that 2-worker run was **71.9%** (`1.44 / 2`). The throughput delta was **+203.3 FPS**.*
