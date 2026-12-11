from __future__ import annotations

import hashlib
from pathlib import Path
from uuid import uuid4

from app.core.config import settings
from app.core.exceptions import BusinessRuleError

# Magic byte signatures so uploaded files are verified by content, not just filename/MIME.
MAGIC_SIGNATURES: dict[str, tuple[bytes, ...]] = {
    ".pdf": (b"%PDF-",),
    ".png": (b"\x89PNG\r\n\x1a\n",),
    ".jpg": (b"\xff\xd8\xff",),
    ".jpeg": (b"\xff\xd8\xff",),
}


def validate_and_inspect_upload(
    original_filename: str | None,
    content_bytes: bytes,
    max_size_bytes: int | None = None,
    allowed_extensions: list[str] | None = None,
) -> tuple[str, str, str, int, str]:
    """
    Validate file extension, size, and magic bytes/content.

    Returns (safe_original_name, extension, stored_filename, size_bytes, sha256_hex).
    """
    if not original_filename:
        raise BusinessRuleError("Uploaded file must include a filename.")

    safe_original_name = Path(original_filename).name.strip()
    if not safe_original_name:
        raise BusinessRuleError("Uploaded filename is invalid.")

    ext = Path(safe_original_name).suffix.lower()
    allowed = allowed_extensions or settings.ALLOWED_UPLOAD_EXTENSIONS
    if ext not in allowed:
        raise BusinessRuleError(
            f"Unsupported file extension '{ext}'. Allowed extensions: {', '.join(allowed)}"
        )

    size_bytes = len(content_bytes)
    if size_bytes == 0:
        raise BusinessRuleError("Uploaded file cannot be empty.")

    limit = max_size_bytes or settings.MAX_UPLOAD_SIZE_BYTES
    if size_bytes > limit:
        raise BusinessRuleError(
            f"File size ({size_bytes} bytes) exceeds maximum allowed size ({limit} bytes)."
        )

    if ext in MAGIC_SIGNATURES:
        signatures = MAGIC_SIGNATURES[ext]
        if not any(content_bytes.startswith(sig) for sig in signatures):
            raise BusinessRuleError(
                f"File content does not match expected signature for '{ext}'."
            )
    elif ext == ".txt":
        if b"\x00" in content_bytes:
            raise BusinessRuleError("Text file cannot contain binary null bytes.")
        try:
            content_bytes.decode("utf-8")
        except UnicodeDecodeError as exc:
            raise BusinessRuleError("Text file must be valid UTF-8 encoded text.") from exc

    stored_filename = f"{uuid4().hex}{ext}"
    sha256_hex = hashlib.sha256(content_bytes).hexdigest()
    return safe_original_name, ext, stored_filename, size_bytes, sha256_hex
