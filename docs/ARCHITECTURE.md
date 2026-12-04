# System Architecture

The **Parallel Video Transcoder** is a CLI tool that batch-processes video files with FFmpeg. Compatible files are skipped after an FFprobe check. Files that need conversion are handed to worker processes.

## Conversion workflow

```text
[ Input Directory ]
        |
        v
[ CLI / Argument Parser ]
        |
        v
[ Discover video files ]
        |
        v
[ FFprobe codec detection ]
        |
        +--> skip when the codec is already outside the target set
        |
        v
[ ProcessPoolExecutor ]
        |-- Worker Process 1 --> FFmpeg subprocess --> MP4
        |-- Worker Process 2 --> FFmpeg subprocess --> MP4
        |-- Worker Process N --> FFmpeg subprocess --> MP4
        |
        v
[ Log results ]
```

## Benchmark utility

`utils/benchmark.py` is not part of the conversion pipeline. It finds one AV1 sample, times a sequential pair of encodes against a two-process run, and prints wall-clock time, speedup, and parallel efficiency. FPS is included only when FFprobe can read a frame count.

```text
[ Sample directory ]
        |
        v
[ utils/benchmark.py ]
        |
        v
[ Sequential FFmpeg run, then a 2-process run ]
        |
        v
[ Printed timing summary ]
```

## Core Components

1. **CLI (`converter/parallel_convert.py`)**: Parses the input directory, worker count, output directory, and log path. `DRIVE_PATH` is an optional default when no directory is passed. `--stage` copies slow media such as a CD into `media_input` one file at a time before the process pool starts.
2. **Codec detection (`converter/detector.py`)**: Uses FFprobe to read the video codec before any encode starts.
3. **Process pool**: Uses `ProcessPoolExecutor` so encoding work is not limited by the GIL. Each FFmpeg process is started with `-threads 1`.
4. **FFmpeg wrapper (`converter/transcode.py`)**: Encodes the video with libx264 and the audio with AAC, then publishes the MP4 with `os.replace()`. With `--output`, a file in a subfolder keeps that folder in its MP4 name, so two inputs named `clip.mkv` do not write the same output.

## Containerization

* **Dockerfile**: A single-stage `python:3.11-slim` image that installs FFmpeg and the application.
* **Docker Compose**: Mounts host `media_input` and `media_output` directories and passes those paths to the CLI.
* **GitHub Actions**: `.github/workflows/test.yml` runs the unit tests. `.github/workflows/docker-publish.yml` builds and pushes the image to Docker Hub.
