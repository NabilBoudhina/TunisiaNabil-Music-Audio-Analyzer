import asyncio
import hashlib
import io

import pytest
from fastapi import HTTPException
from starlette.datastructures import UploadFile

from backend import main


def test_audio_upload_streams_and_hashes_without_changing_bytes(tmp_path, monkeypatch):
    monkeypatch.setattr(main, "MAX_AUDIO_UPLOAD_BYTES", 16)
    upload = UploadFile(filename="sample.mp3", file=io.BytesIO(b"audio-data"))
    destination = tmp_path / "sample.mp3"

    size, digest = asyncio.run(main._write_upload_limited(upload, destination))

    assert size == len(b"audio-data")
    assert destination.read_bytes() == b"audio-data"
    assert digest == hashlib.sha256(b"audio-data").hexdigest()


def test_audio_upload_rejects_oversize_and_removes_partial_file(tmp_path, monkeypatch):
    monkeypatch.setattr(main, "MAX_AUDIO_UPLOAD_BYTES", 5)
    upload = UploadFile(filename="large.mp3", file=io.BytesIO(b"123456"))
    destination = tmp_path / "large.mp3"

    with pytest.raises(HTTPException) as error:
        asyncio.run(main._write_upload_limited(upload, destination))

    assert error.value.status_code == 413
    assert not destination.exists()


def test_audio_upload_rejects_empty_file(tmp_path):
    upload = UploadFile(filename="empty.mp3", file=io.BytesIO(b""))
    destination = tmp_path / "empty.mp3"

    with pytest.raises(HTTPException) as error:
        asyncio.run(main._write_upload_limited(upload, destination))

    assert error.value.status_code == 400
    assert not destination.exists()


def test_uploaded_size_preserves_stream_position():
    upload = UploadFile(filename="sample.mp3", file=io.BytesIO(b"123456"))
    upload.file.seek(2)
    assert main._uploaded_size(upload) == 6
    assert upload.file.tell() == 2


def test_audio_batch_rejects_aggregate_size_before_processing(monkeypatch):
    monkeypatch.setattr(main, "MAX_AUDIO_BATCH_UPLOAD_BYTES", 10)
    uploads = [
        UploadFile(filename="one.mp3", file=io.BytesIO(b"123456")),
        UploadFile(filename="two.mp3", file=io.BytesIO(b"abcdef")),
    ]

    async def unexpected_analyze(*args, **kwargs):
        pytest.fail("Batch processing must not start when aggregate size is over limit")

    monkeypatch.setattr(main, "analyze", unexpected_analyze)
    with pytest.raises(HTTPException) as error:
        asyncio.run(main.analyze_batch(files=uploads, request=None))

    assert error.value.status_code == 413


def test_audio_batch_rejects_more_than_28_files_before_processing(monkeypatch):
    uploads = [
        UploadFile(filename=f"track-{index}.mp3", file=io.BytesIO(b"x"))
        for index in range(main.MAX_AUDIO_BATCH_FILES + 1)
    ]

    async def unexpected_analyze(*args, **kwargs):
        pytest.fail("Batch processing must not start above the configured file-count limit")

    monkeypatch.setattr(main, "analyze", unexpected_analyze)
    with pytest.raises(HTTPException) as error:
        asyncio.run(main.analyze_batch(files=uploads, request=None))

    assert error.value.status_code == 400
    assert "28 files" in error.value.detail


def test_audio_batch_accepts_configured_file_count_when_under_aggregate_limit(monkeypatch):
    uploads = [
        UploadFile(filename=f"track-{index}.mp3", file=io.BytesIO(b"x"))
        for index in range(main.MAX_AUDIO_BATCH_FILES)
    ]
    async def fake_analyze(file, advanced, request):
        return {"file_name": file.filename}

    monkeypatch.setattr(main, "analyze", fake_analyze)
    result = asyncio.run(main.analyze_batch(files=uploads, request=None))

    assert result["count"] == 28
    assert len(result["results"]) == 28
