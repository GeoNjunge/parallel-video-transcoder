import subprocess
from unittest.mock import MagicMock, patch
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