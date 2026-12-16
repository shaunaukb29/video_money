"""Pre-diagnosis file validation and binary integrity checks."""

from __future__ import annotations

import hashlib
from dataclasses import dataclass
from pathlib import Path

from src.config import SUPPORTED_EXTENSIONS

_DISALLOWED_MAGIC_PREFIXES: tuple[tuple[bytes, str], ...] = (
    (b"\x7fELF", "ELF executable"),
    (b"MZ", "Windows/DOS executable"),
    (b"\xfe\xed\xfa\xce", "Mach-O executable"),
    (b"\xfe\xed\xfa\xcf", "Mach-O 64-bit executable"),
    (b"\xcf\xfa\xed\xfe", "Mach-O 64-bit executable"),
    (b"\xce\xfa\xed\xfe", "Mach-O executable"),
    (b"\xca\xfe\xba\xbe", "Mach-O universal binary or Java class"),
    (b"PK\x03\x04", "ZIP archive"),
    (b"PK\x05\x06", "ZIP archive"),
    (b"Rar!\x1a\x07", "RAR archive"),
    (b"\x1f\x8b\x08", "GZIP archive"),
    (b"7z\xbc\xaf\x27\x1c", "7z archive"),
    (b"%PDF-", "PDF document"),
    (b"#!", "script file"),
)

_ISOBMFF_BOX_TYPES = frozenset({b"ftyp", b"mdat", b"moov", b"free", b"skip", b"wide", b"pnot"})


@dataclass(frozen=True)
class FileValidationResult:
    valid: bool
    file_size: int
    extension: str
    has_isobmff_header: bool
    reason: str | None = None


def verify_binary_checksum(binary_path: Path, expected_sha256: str) -> bool:
    """Verify SHA-256 checksum of a native executable."""
    digest = hashlib.sha256()
    with binary_path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest().lower() == expected_sha256.strip().lower()


def validate_uploaded_file(path: Path, max_bytes: int) -> FileValidationResult:
    """Validate file existence, size, extension, and header bytes."""
    if not path.exists() or not path.is_file():
        return FileValidationResult(
            valid=False,
            file_size=0,
            extension=path.suffix.lower(),
            has_isobmff_header=False,
            reason="Uploaded file could not be found.",
        )

    size = path.stat().st_size
    ext = path.suffix.lower()

    if size == 0:
        return FileValidationResult(
            valid=False,
            file_size=0,
            extension=ext,
            has_isobmff_header=False,
            reason="The file is empty (0 bytes) and contains no video data.",
        )

    if size > max_bytes:
        return FileValidationResult(
            valid=False,
            file_size=size,
            extension=ext,
            has_isobmff_header=False,
            reason=f"The file exceeds the current upload limit of {max_bytes // (1024 * 1024)} MB.",
        )

    if ext not in SUPPORTED_EXTENSIONS:
        return FileValidationResult(
            valid=False,
            file_size=size,
            extension=ext,
            has_isobmff_header=False,
            reason=f"Unsupported file type '{ext or 'none'}'. Currently only MP4 and MOV are supported.",
        )

    header = path.read_bytes()[:64] if size <= 64 else _read_head(path, 64)

    for magic, label in _DISALLOWED_MAGIC_PREFIXES:
        if header.startswith(magic):
            return FileValidationResult(
                valid=False,
                file_size=size,
                extension=ext,
                has_isobmff_header=False,
                reason=f"This file appears to be a {label}, not an MP4 or MOV video.",
            )

    has_isobmff = len(header) >= 8 and header[4:8] in _ISOBMFF_BOX_TYPES
    return FileValidationResult(
        valid=True,
        file_size=size,
        extension=ext,
        has_isobmff_header=has_isobmff,
        reason=None,
    )


def _read_head(path: Path, n: int) -> bytes:
    with path.open("rb") as fh:
        return fh.read(n)
