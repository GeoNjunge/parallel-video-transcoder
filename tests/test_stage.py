from pathlib import Path
from converter.parallel_convert import is_inside, stage_to_local


def test_stage_copies_one_tree_and_skips_same_size(tmp_path):
    source = tmp_path / "disc"
    (source / "MPEGAV").mkdir(parents=True)
    (source / "MPEGAV" / "a.dat").write_bytes(b"track-a")
    (source / "b.mpg").write_bytes(b"track-b")
    stage = tmp_path / "media_input"

    first = stage_to_local(
        [str(source / "MPEGAV" / "a.dat"), str(source / "b.mpg")],
        str(source),
        str(stage),
    )
    assert [Path(path).read_bytes() for path in first] == [b"track-a", b"track-b"]
    assert (stage / "MPEGAV" / "a.dat").is_file()

    (stage / "MPEGAV" / "a.dat").write_bytes(b"stale")
    second = stage_to_local(
        [str(source / "MPEGAV" / "a.dat"), str(source / "b.mpg")],
        str(source),
        str(stage),
    )
    assert Path(second[0]).read_bytes() == b"track-a"
    assert Path(second[1]).read_bytes() == b"track-b"


def test_stage_same_path_is_left_in_place(tmp_path):
    source = tmp_path / "media_input"
    source.mkdir()
    media = source / "clip.mkv"
    media.write_bytes(b"local")

    staged = stage_to_local([str(media)], str(source), str(source))

    assert staged == [str(media)]
    assert media.read_bytes() == b"local"


def test_is_inside_stage_directory(tmp_path):
    stage = tmp_path / "media_input"
    nested = stage / "MPEGAV"
    nested.mkdir(parents=True)

    assert is_inside(str(nested), str(stage))
    assert is_inside(str(stage), str(stage))
    assert not is_inside(str(tmp_path / "other"), str(stage))
