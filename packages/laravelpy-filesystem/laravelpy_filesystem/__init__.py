"""laravelpy-filesystem: Storage manager, Local/S3 disks, File operations."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, BinaryIO, Dict, List, Optional, Union
from pathlib import Path
import os
import shutil
import mimetypes
import logging
from abc import ABC, abstractmethod
from datetime import datetime
from urllib.parse import urlparse

logger = logging.getLogger(__name__)


class FilesystemAdapter(ABC):
    """Abstract filesystem adapter interface."""

    @abstractmethod
    def write(self, path: str, contents: Union[str, bytes], config: Dict[str, Any] = None) -> bool:
        """Write contents to a file."""
        pass

    @abstractmethod
    def read(self, path: str) -> Union[str, bytes]:
        """Read contents from a file."""
        pass

    @abstractmethod
    def delete(self, path: str) -> bool:
        """Delete a file."""
        pass

    @abstractmethod
    def exists(self, path: str) -> bool:
        """Check if a file exists."""
        pass

    @abstractmethod
    def size(self, path: str) -> int:
        """Get file size in bytes."""
        pass

    @abstractmethod
    def last_modified(self, path: str) -> datetime:
        """Get last modified timestamp."""
        pass

    @abstractmethod
    def copy(self, from_path: str, to_path: str) -> bool:
        """Copy a file."""
        pass

    @abstractmethod
    def move(self, from_path: str, to_path: str) -> bool:
        """Move a file."""
        pass

    @abstractmethod
    def put(self, path: str, contents: Union[str, bytes], config: Dict[str, Any] = None) -> bool:
        """Alias for write."""
        pass

    @abstractmethod
    def get(self, path: str) -> Union[str, bytes]:
        """Alias for read."""
        pass


@dataclass
class LocalAdapter(FilesystemAdapter):
    """Local filesystem adapter."""

    root: str = "./storage/app"

    def __post_init__(self):
        self.root = os.path.abspath(self.root)
        os.makedirs(self.root, exist_ok=True)

    def _full_path(self, path: str) -> str:
        """Get full absolute path."""
        return os.path.join(self.root, path.lstrip("/"))

    def write(self, path: str, contents: Union[str, bytes], config: Dict[str, Any] = None) -> bool:
        full_path = self._full_path(path)
        os.makedirs(os.path.dirname(full_path), exist_ok=True)

        mode = "wb" if isinstance(contents, bytes) else "w"
        with open(full_path, mode) as f:
            f.write(contents)
        return True

    def read(self, path: str) -> Union[str, bytes]:
        full_path = self._full_path(path)
        if not os.path.exists(full_path):
            raise FileNotFoundError(f"File not found: {path}")

        with open(full_path, "rb") as f:
            content = f.read()

        # Try to decode as text
        try:
            return content.decode("utf-8")
        except UnicodeDecodeError:
            return content

    def delete(self, path: str) -> bool:
        full_path = self._full_path(path)
        if os.path.exists(full_path):
            os.remove(full_path)
            return True
        return False

    def exists(self, path: str) -> bool:
        full_path = self._full_path(path)
        return os.path.exists(full_path)

    def size(self, path: str) -> int:
        full_path = self._full_path(path)
        if os.path.exists(full_path):
            return os.path.getsize(full_path)
        return 0

    def last_modified(self, path: str) -> datetime:
        full_path = self._full_path(path)
        if os.path.exists(full_path):
            return datetime.fromtimestamp(os.path.getmtime(full_path))
        return datetime.min

    def copy(self, from_path: str, to_path: str) -> bool:
        from_full = self._full_path(from_path)
        to_full = self._full_path(to_path)
        if os.path.exists(from_full):
            os.makedirs(os.path.dirname(to_full), exist_ok=True)
            shutil.copy2(from_full, to_full)
            return True
        return False

    def move(self, from_path: str, to_path: str) -> bool:
        from_full = self._full_path(from_path)
        to_full = self._full_path(to_path)
        if os.path.exists(from_full):
            os.makedirs(os.path.dirname(to_full), exist_ok=True)
            shutil.move(from_full, to_full)
            return True
        return False

    def put(self, path: str, contents: Union[str, bytes], config: Dict[str, Any] = None) -> bool:
        return self.write(path, contents, config)

    def get(self, path: str) -> Union[str, bytes]:
        return self.read(path)


@dataclass
class S3Adapter(FilesystemAdapter):
    """S3-compatible filesystem adapter."""

    bucket: str = ""
    region: str = "us-east-1"
    endpoint: Optional[str] = None  # For S3-compatible services (MinIO, DigitalOcean Spaces, etc.)
    access_key: str = ""
    secret_key: str = ""
    url: Optional[str] = None  # Base URL for generating temporary URLs
    visibility: str = "private"  # private, public

    def __post_init__(self):
        if not self.bucket:
            raise ValueError("S3 bucket is required")

    def _get_client(self):
        """Get S3 client (lazy initialization)."""
        try:
            import boto3
        except ImportError:
            raise ImportError("boto3 is required for S3 adapter. Install with: pip install boto3")

        config = {"region_name": self.region}
        if self.endpoint:
            config["endpoint_url"] = self.endpoint

        return boto3.client(
            "s3",
            aws_access_key_id=self.access_key,
            aws_secret_access_key=self.secret_key,
            **config,
        )

    def _get_acl(self, config: Dict[str, Any] = None) -> str:
        """Get ACL from config or default visibility."""
        if config and "visibility" in config:
            return config["visibility"]
        return self.visibility

    def write(self, path: str, contents: Union[str, bytes], config: Dict[str, Any] = None) -> bool:
        client = self._get_client()
        acl = self._get_acl(config)

        if isinstance(contents, str):
            contents = contents.encode("utf-8")

        content_type = config.get("content_type") if config else None
        if not content_type:
            content_type = mimetypes.guess_type(path)[0] or "application/octet-stream"

        extra_args = {"ACL": acl, "ContentType": content_type}
        if config and "metadata" in config:
            extra_args["Metadata"] = config["metadata"]

        client.put_object(
            Bucket=self.bucket,
            Key=path.lstrip("/"),
            Body=contents,
            **extra_args,
        )
        return True

    def read(self, path: str) -> Union[str, bytes]:
        client = self._get_client()
        response = client.get_object(Bucket=self.bucket, Key=path.lstrip("/"))
        content = response["Body"].read()

        try:
            return content.decode("utf-8")
        except UnicodeDecodeError:
            return content

    def delete(self, path: str) -> bool:
        client = self._get_client()
        client.delete_object(Bucket=self.bucket, Key=path.lstrip("/"))
        return True

    def exists(self, path: str) -> bool:
        client = self._get_client()
        try:
            client.head_object(Bucket=self.bucket, Key=path.lstrip("/"))
            return True
        except client.exceptions.NoSuchKey:
            return False

    def size(self, path: str) -> int:
        client = self._get_client()
        try:
            response = client.head_object(Bucket=self.bucket, Key=path.lstrip("/"))
            return response["ContentLength"]
        except client.exceptions.NoSuchKey:
            return 0

    def last_modified(self, path: str) -> datetime:
        client = self._get_client()
        try:
            response = client.head_object(Bucket=self.bucket, Key=path.lstrip("/"))
            return response["LastModified"]
        except client.exceptions.NoSuchKey:
            return datetime.min

    def copy(self, from_path: str, to_path: str) -> bool:
        client = self._get_client()
        client.copy_object(
            Bucket=self.bucket,
            CopySource={"Bucket": self.bucket, "Key": from_path.lstrip("/")},
            Key=to_path.lstrip("/"),
        )
        return True

    def move(self, from_path: str, to_path: str) -> bool:
        self.copy(from_path, to_path)
        self.delete(from_path)
        return True

    def put(self, path: str, contents: Union[str, bytes], config: Dict[str, Any] = None) -> bool:
        return self.write(path, contents, config)

    def get(self, path: str) -> Union[str, bytes]:
        return self.read(path)

    def temporary_url(self, path: str, expiration: int = 3600) -> str:
        """Generate a temporary signed URL."""
        client = self._get_client()
        return client.generate_presigned_url(
            "get_object",
            Params={"Bucket": self.bucket, "Key": path.lstrip("/")},
            ExpiresIn=expiration,
        )

    def url(self, path: str) -> str:
        """Get the public URL for a file."""
        if self.url:
            return f"{self.url.rstrip('/')}/{path.lstrip('/')}"
        return f"https://{self.bucket}.s3.{self.region}.amazonaws.com/{path.lstrip('/')}"


@dataclass
class Disk:
    """Filesystem disk configuration."""

    name: str
    driver: str  # local, s3
    adapter: FilesystemAdapter

    def write(self, path: str, contents: Union[str, bytes], config: Dict[str, Any] = None) -> bool:
        return self.adapter.write(path, contents, config)

    def read(self, path: str) -> Union[str, bytes]:
        return self.adapter.read(path)

    def delete(self, path: str) -> bool:
        return self.adapter.delete(path)

    def exists(self, path: str) -> bool:
        return self.adapter.exists(path)

    def size(self, path: str) -> int:
        return self.adapter.size(path)

    def last_modified(self, path: str) -> datetime:
        return self.adapter.last_modified(path)

    def copy(self, from_path: str, to_path: str) -> bool:
        return self.adapter.copy(from_path, to_path)

    def move(self, from_path: str, to_path: str) -> bool:
        return self.adapter.move(from_path, to_path)

    def put(self, path: str, contents: Union[str, bytes], config: Dict[str, Any] = None) -> bool:
        return self.adapter.put(path, contents, config)

    def get(self, path: str) -> Union[str, bytes]:
        return self.adapter.get(path)

    # Stream support
    def read_stream(self, path: str) -> BinaryIO:
        """Get a read stream for a file."""
        full_path = self._get_full_path(path)
        return open(full_path, "rb")

    def write_stream(self, path: str, stream: BinaryIO, config: Dict[str, Any] = None) -> bool:
        """Write a stream to a file."""
        import io
        contents = stream.read()
        return self.adapter.write(path, contents, config)

    def _get_full_path(self, path: str) -> str:
        """Get full path for local adapter."""
        if isinstance(self.adapter, LocalAdapter):
            return self.adapter._full_path(path)
        raise NotImplementedError("Stream operations only supported for local adapter")

    # Metadata
    def mime_type(self, path: str) -> str:
        """Get MIME type of a file."""
        return mimetypes.guess_type(path)[0] or "application/octet-stream"

    def extension(self, path: str) -> str:
        """Get file extension."""
        return os.path.splitext(path)[1].lstrip(".")

    def basename(self, path: str) -> str:
        """Get file basename."""
        return os.path.basename(path)

    def dirname(self, path: str) -> str:
        """Get directory name."""
        return os.path.dirname(path)


class StorageManager:
    """Storage manager for multiple disks."""

    def __init__(self):
        self._disks: Dict[str, Disk] = {}
        self._default_driver = "local"

    def extend(self, name: str, adapter: FilesystemAdapter, config: Dict[str, Any] = None) -> "StorageManager":
        """Register a custom filesystem adapter."""
        config = config or {}
        self._disks[name] = Disk(
            name=name,
            driver=config.get("driver", "custom"),
            adapter=adapter,
        )
        return self

    def disk(self, name: str = None) -> Disk:
        """Get a disk by name."""
        name = name or self._default_driver
        if name not in self._disks:
            self._disks[name] = self._create_default_disk(name)
        return self._disks[name]

    def _create_default_disk(self, name: str) -> Disk:
        """Create default disk configuration."""
        if name == "local":
            return Disk(
                name="local",
                driver="local",
                adapter=LocalAdapter(root="./storage/app"),
            )
        elif name == "public":
            return Disk(
                name="public",
                driver="local",
                adapter=LocalAdapter(root="./storage/app/public"),
            )
        elif name == "s3":
            return Disk(
                name="s3",
                driver="s3",
                adapter=S3Adapter(
                    bucket=os.environ.get("AWS_BUCKET", ""),
                    region=os.environ.get("AWS_REGION", "us-east-1"),
                    access_key=os.environ.get("AWS_ACCESS_KEY_ID", ""),
                    secret_key=os.environ.get("AWS_SECRET_ACCESS_KEY", ""),
                    endpoint=os.environ.get("AWS_ENDPOINT"),
                    url=os.environ.get("AWS_URL"),
                ),
            )
        else:
            # Default to local
            return Disk(
                name=name,
                driver="local",
                adapter=LocalAdapter(root=f"./storage/app/{name}"),
            )

    def set_default_driver(self, driver: str) -> "StorageManager":
        """Set the default driver."""
        self._default_driver = driver
        return self

    def get_default_driver(self) -> str:
        """Get the default driver."""
        return self._default_driver

    # Proxy methods to default disk
    def write(self, path: str, contents: Union[str, bytes], config: Dict[str, Any] = None) -> bool:
        return self.disk().write(path, contents, config)

    def read(self, path: str) -> Union[str, bytes]:
        return self.disk().read(path)

    def delete(self, path: str) -> bool:
        return self.disk().delete(path)

    def exists(self, path: str) -> bool:
        return self.disk().exists(path)

    def size(self, path: str) -> int:
        return self.disk().size(path)

    def last_modified(self, path: str) -> datetime:
        return self.disk().last_modified(path)

    def copy(self, from_path: str, to_path: str) -> bool:
        return self.disk().copy(from_path, to_path)

    def move(self, from_path: str, to_path: str) -> bool:
        return self.disk().move(from_path, to_path)

    def put(self, path: str, contents: Union[str, bytes], config: Dict[str, Any] = None) -> bool:
        return self.disk().put(path, contents, config)

    def get(self, path: str) -> Union[str, bytes]:
        return self.disk().get(path)

    def url(self, path: str, disk: str = None) -> str:
        """Get URL for a file."""
        d = self.disk(disk)
        if isinstance(d.adapter, S3Adapter):
            return d.adapter.url(path)
        # For local, return relative path
        return f"/storage/{path}"

    def temporary_url(self, path: str, expiration: int = 3600, disk: str = None) -> str:
        """Generate temporary URL for a file."""
        d = self.disk(disk)
        if isinstance(d.adapter, S3Adapter):
            return d.adapter.temporary_url(path, expiration)
        # For local, return direct URL
        return self.url(path, disk)


# Global storage instance
storage = StorageManager()


def Storage(disk: str = None) -> Disk:
    """Helper to get a disk."""
    return storage.disk(disk)


def disk(name: str) -> Disk:
    """Helper to get a disk by name."""
    return storage.disk(name)


__all__ = [
    "FilesystemAdapter",
    "LocalAdapter",
    "S3Adapter",
    "Disk",
    "StorageManager",
    "storage",
    "Storage",
    "disk",
]