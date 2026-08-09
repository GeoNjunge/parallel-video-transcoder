# System Architecture

The **Parallel Video Transcoder** is a CLI tool designed to batch-process media streams concurrently across multi-core processors using FFmpeg backends.

## System Workflow


```

[ Input Directory ]
│
▼
[ CLI / Argument Parser ]
│
▼
[ Batch Manager ]
│
├─► [ ProcessPoolExecutor ]
│        ├── Worker Thread 1 ──► FFmpeg Subprocess ──► Transcoded File
│        ├── Worker Thread 2 ──► FFmpeg Subprocess ──► Transcoded File
│        └── Worker Thread N ──► FFmpeg Subprocess ──► Transcoded File
│
▼
[ Microbenchmark & Metrics ]
│
▼
[ Output Directory ]

```

## Core Components

1. **CLI Engine (`transcode-cli`)**: Handles command-line arguments, path parsing, codec options, and worker pool sizing.
2. **Process Pool Manager**: Uses Python's `concurrent.futures.ProcessPoolExecutor` to distribute video encoding tasks across CPU cores without GIL bottlenecks.
3. **FFmpeg Subprocess Wrapper**: Invokes underlying `ffmpeg` binaries for media stream extraction, encoding (e.g., AV1 to H.264/AAC), and container formatting.
4. **Benchmark Suite**: Captures encoding runtime, throughput (FPS), and calculates parallel speedup ratios.

## Containerization & Pipeline

* **Dockerfile**: Multi-stage/minimal base image bundling `ffmpeg` binaries and application source code.
* **Docker Compose**: Handles local mounting of host `/media_input` and `/media_output` directories.
* **GitHub Actions CI/CD**: Automatically builds, tags, and pushes Docker images to Docker Hub on release tags (`v*.*.*`).