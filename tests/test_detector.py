import subprocess
from unittest.mock import MagicMock, patch
import pytest
from converter.detector import check_codec, get_video_metadata


def test_check_codec_file_not_found():
    with pytest.raises(FileNotFoundError):
        check_codec("non_existent_video_file.mp4")


@patch("subprocess.run")
def test_check_codec_success(mock_run, tmp_path):
    test_file = tmp_path / "sample.mp4"
    test_file.write_text("dummy video content")

    mock_run.return_value = MagicMock(stdout="av1\n", returncode=0)
    codec = check_codec(str(test_file))

    assert codec == "av1"
    mock_run.assert_called_once()


@patch("subprocess.run")
def test_check_codec_empty_output(mock_run, tmp_path):
    test_file = tmp_path / "sample.mp4"
    test_file.write_text("dummy content")

    mock_run.return_value = MagicMock(stdout=" \n", returncode=0)
    codec = check_codec(str(test_file))

    assert codec == "unknown"


@patch("subprocess.run")
def test_check_codec_ffprobe_error(mock_run, tmp_path):
    test_file = tmp_path / "sample.mp4"
    test_file.write_text("dummy content")

    mock_run.side_effect = subprocess.CalledProcessError(1, "ffprobe")
    codec = check_codec(str(test_file))

    assert codec == "unknown"


@patch("subprocess.run")
def test_get_video_metadata_success(mock_run, tmp_path):
    test_file = tmp_path / "sample.mp4"
    test_file.write_text("dummy content")

    mock_run.return_value = MagicMock(stdout="h264\n1920\n1080\n", returncode=0)
    codec, resolution = get_video_metadata(str(test_file))

    assert codec == "h264"
    assert resolution == "1920x1080"