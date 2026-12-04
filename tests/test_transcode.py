import os
import shutil
import subprocess
import sys
from unittest.mock import patch
import pytest
from converter.transcode import transcode_to_h264


def test_transcode_missing_file():
    success, msg, _ = transcode_to_h264("missing_file.mp4")
    assert not success
    assert "File not found" in msg


@patch("converter.transcode.check_codec")
def test_transcode_skip_non_av1(mock_check, tmp_path):
    test_file = tmp_path / "sample.mp4"
    test_file.write_text("dummy")

    mock_check.return_value = "h264"
    success, msg, _ = transcode_to_h264(str(test_file))

    assert success
    assert "Skipped" in msg


@patch("subprocess.run")
@patch("converter.transcode.check_codec")
def test_transcode_ffmpeg_failure(mock_check, mock_run, tmp_path):
    test_file = tmp_path / "sample.mp4"
    test_file.write_text("dummy")

    mock_check.return_value = "av1"
    mock_run.side_effect = subprocess.CalledProcessError(1, "ffmpeg", stderr="Corrupt bitstream")

    success, msg, _ = transcode_to_h264(str(test_file))

    assert not success
    assert "Corrupt bitstream" in msg
    assert test_file.read_text() == "dummy"


@patch("subprocess.run")
@patch("converter.transcode.check_codec")
def test_original_survives_failed_conversion(mock_check, mock_run, tmp_path):
    test_file = tmp_path / "sample.mkv"
    test_file.write_bytes(b"original-bytes")

    mock_check.return_value = "av1"
    mock_run.side_effect = subprocess.CalledProcessError(1, "ffmpeg", stderr="Encoder failed")

    success, msg, _ = transcode_to_h264(str(test_file))

    assert not success
    assert "Encoder failed" in msg
    assert test_file.read_bytes() == b"original-bytes"
    assert not (tmp_path / "sample.mp4").exists()
    assert not (tmp_path / "sample.temp.mp4").exists()


def test_transcode_synthetic_video(tmp_path):
    if not shutil.which("ffmpeg") or not shutil.which("ffprobe"):
        pytest.skip("ffmpeg and ffprobe are required")

    source = tmp_path / "clip.mpg"
    generated = subprocess.run(
        [
            "ffmpeg", "-y", "-f", "lavfi",
            "-i", "testsrc=size=64x64:rate=5:duration=1",
            "-pix_fmt", "yuv420p", "-c:v", "mpeg2video",
            str(source),
        ],
        capture_output=True,
        text=True,
    )
    assert generated.returncode == 0, generated.stderr

    output_dir = tmp_path / "out"
    success, msg, _ = transcode_to_h264(str(source), threads=1, output_dir=str(output_dir))

    assert success, msg
    output = output_dir / "clip.mp4"
    assert output.is_file()
    assert source.is_file()

    probe = subprocess.run(
        [
            "ffprobe", "-v", "error", "-select_streams", "v:0",
            "-show_entries", "stream=codec_name",
            "-of", "default=noprint_wrappers=1:nokey=1",
            str(output),
        ],
        capture_output=True,
        text=True,
        check=True,
    )
    assert probe.stdout.strip() == "h264"


def test_cli_help_without_env(tmp_path):
    env = os.environ.copy()
    env.pop("DRIVE_PATH", None)
    root = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
    env["PYTHONPATH"] = root

    result = subprocess.run(
        [sys.executable, "-m", "converter.parallel_convert", "--help"],
        cwd=tmp_path,
        env=env,
        capture_output=True,
        text=True,
    )

    assert result.returncode == 0, result.stderr
    assert "workers" in result.stdout