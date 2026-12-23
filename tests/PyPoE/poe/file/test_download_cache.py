import io
import struct

import pytest

from PyPoE.poe.file import bundle, file_system, shared
from PyPoE.poe.file.shared import AbstractFileReadOnly


class _Response(io.BytesIO):
    def __init__(self, data: bytes, content_length: int = None):
        super().__init__(data)
        self.headers = {
            "Content-Length": str(content_length if content_length is not None else len(data))
        }

    def getcode(self):
        return 200


class _Reader(AbstractFileReadOnly):
    def _read(self, buffer):
        self.data = buffer.read()
        return self.data


def test_file_system_reuses_cached_index_across_instances(tmp_path, monkeypatch):
    class Index(_Reader):
        PATH = "Bundles2/_.index.bin"

    monkeypatch.setattr(file_system, "Index", Index)
    downloads = []

    def urlopen(url):
        downloads.append(url)
        return _Response(b"index")

    monkeypatch.setattr(shared.request, "urlopen", urlopen)
    url = "https://cdn.example/1.2.3/"

    first = file_system.FileSystem(url, download_cache_dir=str(tmp_path))
    second = file_system.FileSystem(url, download_cache_dir=str(tmp_path))

    assert first.index.data == second.index.data == b"index"
    assert downloads == [url + "Bundles2/_.index.bin"]


def test_cache_isolated_by_full_url_and_game_version(tmp_path, monkeypatch):
    downloads = []

    def urlopen(url):
        downloads.append(url)
        return _Response(url.encode())

    monkeypatch.setattr(shared.request, "urlopen", urlopen)
    urls = [
        "https://cdn.example/1.2.3/Bundles2/_.index.bin",
        "https://cdn.example/1.2.4/Bundles2/_.index.bin",
        "https://cdn.example/1.2.3/Bundles2/_.index.bin?variant=other",
    ]

    for url in urls:
        reader = _Reader()
        reader.read(url, download_cache_dir=str(tmp_path))

    assert downloads == [urls[0], urls[1], urls[0]]
    assert len(list(tmp_path.iterdir())) == 3


def test_bundle_record_uses_download_cache(tmp_path, monkeypatch):
    class Bundle(_Reader):
        def decompress(self):
            pass

    monkeypatch.setattr(bundle, "Bundle", Bundle)
    downloads = []

    def urlopen(url):
        downloads.append(url)
        return _Response(b"bundle")

    monkeypatch.setattr(shared.request, "urlopen", urlopen)
    name = b"test"
    record = bundle.BundleRecord(
        struct.pack("<I", len(name)) + name + struct.pack("<I", 0), None, 0
    )
    url = "https://cdn.example/1.2.3/Bundles2/test.bundle.bin"

    record.read(url, download_cache_dir=str(tmp_path))
    record.read(url, download_cache_dir=str(tmp_path))

    assert record.contents.data == b"bundle"
    assert downloads == [url]


def test_incomplete_download_is_retried_and_only_complete_data_is_cached(tmp_path, monkeypatch):
    responses = [_Response(b"short", content_length=10), _Response(b"complete")]
    downloads = []

    def urlopen(url):
        downloads.append(url)
        return responses.pop(0)

    monkeypatch.setattr(shared.request, "urlopen", urlopen)
    monkeypatch.setattr(shared, "sleep", lambda _: None)

    reader = _Reader()
    assert (
        reader.read("https://cdn.example/1.2.3/file", download_cache_dir=str(tmp_path))
        == b"complete"
    )
    assert len(downloads) == 2
    assert len(list(tmp_path.iterdir())) == 1


def test_incomplete_download_is_never_cached(tmp_path, monkeypatch):
    monkeypatch.setattr(shared.request, "urlopen", lambda _: _Response(b"short", content_length=10))
    monkeypatch.setattr(shared, "sleep", lambda _: None)

    with pytest.raises(OSError, match="Incomplete HTTP response"):
        _Reader().read("https://cdn.example/1.2.3/file", download_cache_dir=str(tmp_path))

    assert list(tmp_path.iterdir()) == []


def test_local_and_uncached_reads_keep_existing_behavior(tmp_path, monkeypatch):
    cache_dir = tmp_path / "cache"
    local_file = tmp_path / "local.bin"
    local_file.write_bytes(b"local")

    assert _Reader().read(str(local_file), download_cache_dir=str(cache_dir)) == b"local"
    assert not cache_dir.exists()

    downloads = []

    def urlopen(url):
        downloads.append(url)
        return _Response(b"remote")

    monkeypatch.setattr(shared.request, "urlopen", urlopen)
    url = "https://cdn.example/1.2.3/file"
    assert _Reader().read(url) == b"remote"
    assert _Reader().read(url) == b"remote"
    assert downloads == [url, url]
    assert not cache_dir.exists()
