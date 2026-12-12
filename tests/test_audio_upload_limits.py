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
