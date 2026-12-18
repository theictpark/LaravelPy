"""Tests for laravelpy-filesystem package."""

import os
import tempfile
from laravelpy_filesystem import (
    FilesystemAdapter,
    LocalAdapter,
    S3Adapter,
    Disk,
    StorageManager,
    storage,
    Storage,
    disk,
)


def test_local_adapter_write_read():
    """Test LocalAdapter write and read."""
    with tempfile.TemporaryDirectory() as tmpdir:
        adapter = LocalAdapter(root=tmpdir)

        # Write text
        assert adapter.write("test.txt", "Hello World") is True
        assert adapter.exists("test.txt") is True
        assert adapter.read("test.txt") == "Hello World"

        # Write bytes - non-UTF8 bytes are returned as bytes
        assert adapter.write("binary.bin", b"\xff\xfe\xfd") is True
        content = adapter.read("binary.bin")
        assert isinstance(content, bytes)
        assert content == b"\xff\xfe\xfd"

        # Test size
        assert adapter.size("test.txt") == 11

        # Test delete
        assert adapter.delete("test.txt") is True
        assert adapter.exists("test.txt") is False


def test_local_adapter_copy_move():
    """Test LocalAdapter copy and move."""
    with tempfile.TemporaryDirectory() as tmpdir:
        adapter = LocalAdapter(root=tmpdir)

        adapter.write("source.txt", "Content")
        assert adapter.copy("source.txt", "copied.txt") is True
        assert adapter.read("copied.txt") == "Content"
        assert adapter.exists("source.txt") is True  # Source still exists after copy

        adapter.write("move_source.txt", "Move Content")
        assert adapter.move("move_source.txt", "moved.txt") is True
        assert adapter.read("moved.txt") == "Move Content"
        assert adapter.exists("move_source.txt") is False  # Source removed after move


def test_local_adapter_metadata():
    """Test LocalAdapter metadata methods."""
    with tempfile.TemporaryDirectory() as tmpdir:
        adapter = LocalAdapter(root=tmpdir)

        adapter.write("test.txt", "Hello")
        size = adapter.size("test.txt")
        assert size > 0

        modified = adapter.last_modified("test.txt")
        assert modified is not None


def test_disk_operations():
    """Test Disk wrapper."""
    with tempfile.TemporaryDirectory() as tmpdir:
        adapter = LocalAdapter(root=tmpdir)
        d = Disk(name="test", driver="local", adapter=adapter)

        d.write("disk_test.txt", "Disk Content")
        assert d.read("disk_test.txt") == "Disk Content"
        assert d.exists("disk_test.txt") is True
        assert d.size("disk_test.txt") > 0
        assert d.delete("disk_test.txt") is True
        assert d.exists("disk_test.txt") is False


def test_storage_manager():
    """Test StorageManager."""
    manager = StorageManager()

    # Test default local disk
    local_disk = manager.disk("local")
    assert local_disk is not None
    assert local_disk.driver == "local"

    # Test custom disk
    with tempfile.TemporaryDirectory() as tmpdir:
        adapter = LocalAdapter(root=tmpdir)
        manager.extend("custom", adapter, {"driver": "local"})
        custom_disk = manager.disk("custom")
        assert custom_disk is not None
        assert custom_disk.name == "custom"


def test_storage_helper():
    """Test global storage helper."""
    with tempfile.TemporaryDirectory() as tmpdir:
        adapter = LocalAdapter(root=tmpdir)
        storage.extend("test_helper", adapter, {"driver": "local"})

        d = Storage("test_helper")
        d.write("helper_test.txt", "Helper Content")
        assert d.read("helper_test.txt") == "Helper Content"

        # Test disk() helper
        d2 = disk("test_helper")
        assert d2.read("helper_test.txt") == "Helper Content"


def test_s3_adapter_config():
    """Test S3Adapter configuration."""
    adapter = S3Adapter(
        bucket="test-bucket",
        region="us-west-2",
        access_key="test-key",
        secret_key="test-secret",
        endpoint="http://localhost:9000",
    )
    assert adapter.bucket == "test-bucket"
    assert adapter.region == "us-west-2"
    assert adapter.endpoint == "http://localhost:9000"


def test_s3_adapter_temporary_url():
    """Test S3Adapter temporary_url method exists."""
    adapter = S3Adapter(
        bucket="test-bucket",
        region="us-east-1",
        access_key="test",
        secret_key="test",
    )
    # Method should exist (will fail without real AWS credentials)
    assert hasattr(adapter, "temporary_url")
    assert callable(adapter.temporary_url)


def test_disk_stream_methods():
    """Test Disk stream methods."""
    with tempfile.TemporaryDirectory() as tmpdir:
        adapter = LocalAdapter(root=tmpdir)
        d = Disk(name="test", driver="local", adapter=adapter)

        d.write("stream_test.txt", "Stream Content")

        # Test read_stream
        stream = d.read_stream("stream_test.txt")
        content = stream.read()
        stream.close()
        assert content == b"Stream Content"

        # Test write_stream
        import io
        stream = io.BytesIO(b"New Stream Content")
        d.write_stream("stream_write.txt", stream)
        assert d.read("stream_write.txt") == "New Stream Content"


def test_disk_metadata_methods():
    """Test Disk metadata methods."""
    with tempfile.TemporaryDirectory() as tmpdir:
        adapter = LocalAdapter(root=tmpdir)
        d = Disk(name="test", driver="local", adapter=adapter)

        d.write("documents/report.pdf", "PDF Content")

        # Test mime_type
        mime = d.mime_type("documents/report.pdf")
        assert "pdf" in mime

        # Test extension
        ext = d.extension("documents/report.pdf")
        assert ext == "pdf"

        # Test basename
        base = d.basename("documents/report.pdf")
        assert base == "report.pdf"

        # Test dirname
        dirn = d.dirname("documents/report.pdf")
        assert dirn == "documents"


if __name__ == "__main__":
    test_local_adapter_write_read()
    test_local_adapter_copy_move()
    test_local_adapter_metadata()
    test_disk_operations()
    test_storage_manager()
    test_storage_helper()
    test_s3_adapter_config()
    test_s3_adapter_temporary_url()
    test_disk_stream_methods()
    test_disk_metadata_methods()
    print("All filesystem tests passed!")