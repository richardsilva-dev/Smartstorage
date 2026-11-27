import smartstorage


def test_transfer_copies_authorized_files_without_deleting(tmp_path, monkeypatch):
    source = tmp_path / "Documents"
    destination = tmp_path / "External"
    source.mkdir()
    destination.mkdir()
    original = source / "note.txt"
    original.write_text("hello storage", encoding="utf-8")
    monkeypatch.setattr(smartstorage, "free_gb", lambda path: 5.0)

    result = smartstorage.transfer({
        "sources": [str(source)], "destination": str(destination),
        "threshold_gb": 100, "delete_after_verify": False,
    })

    copied = destination / "Documents" / "note.txt"
    assert result["copied"] == 1
    assert copied.read_text(encoding="utf-8") == "hello storage"
    assert original.exists()


def test_transfer_deletes_original_only_when_enabled(tmp_path, monkeypatch):
    source = tmp_path / "Pictures"
    destination = tmp_path / "External"
    source.mkdir()
    destination.mkdir()
    original = source / "photo.bin"
    original.write_bytes(b"image-data")
    monkeypatch.setattr(smartstorage, "free_gb", lambda path: 5.0)

    result = smartstorage.transfer({
        "sources": [str(source)], "destination": str(destination),
        "threshold_gb": 100, "delete_after_verify": True,
    })

    assert result["deleted"] == 1
    assert not original.exists()
    assert (destination / "Pictures" / "photo.bin").read_bytes() == b"image-data"


def test_no_transfer_when_space_is_above_threshold(tmp_path, monkeypatch):
    source = tmp_path / "source"
    destination = tmp_path / "External"
    source.mkdir()
    destination.mkdir()
    (source / "file.txt").write_text("data")
    monkeypatch.setattr(smartstorage, "free_gb", lambda path: 150.0)

    result = smartstorage.transfer({
        "sources": [str(source)], "destination": str(destination),
        "threshold_gb": 100, "delete_after_verify": False,
    })

    assert result["copied"] == 0
    assert "acima do limite" in result["message"]


def test_rejects_destination_inside_authorized_source(tmp_path):
    source = tmp_path / "source"
    destination = source / "backup"
    destination.mkdir(parents=True)
    try:
        smartstorage.transfer({
            "sources": [str(source)], "destination": str(destination),
            "threshold_gb": 100,
        }, force=True)
    except ValueError as exc:
        assert "dentro" in str(exc)
    else:
        raise AssertionError("Expected overlapping destination to be rejected")
