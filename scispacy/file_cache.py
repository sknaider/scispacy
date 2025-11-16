"""
Utilities for working with the local dataset cache.
"""

import os
import shutil
import tempfile
import json
import time
from urllib.parse import urlparse
from pathlib import Path
from typing import Optional, Tuple, Union, IO
from hashlib import sha256

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry
from tqdm import tqdm

from scispacy.exceptions import (
    CacheError,
    CacheValidationError,
    DownloadError,
    ResourceNotFoundError,
    TimeoutError as ScispaCyTimeoutError,
)
from scispacy.logging_config import get_logger
from scispacy.security import (
    sanitize_filename,
    validate_file_size,
    validate_path,
    validate_url,
)

logger = get_logger(__name__)

CACHE_ROOT = Path(os.getenv("SCISPACY_CACHE", str(Path.home() / ".scispacy")))
DATASET_CACHE = str(CACHE_ROOT / "datasets")

# HTTP configuration
DEFAULT_TIMEOUT = 30  # seconds
DEFAULT_MAX_RETRIES = 3
DEFAULT_BACKOFF_FACTOR = 2.0


def get_http_session(
    max_retries: int = DEFAULT_MAX_RETRIES,
    backoff_factor: float = DEFAULT_BACKOFF_FACTOR,
) -> requests.Session:
    """
    Create an HTTP session with retry logic.

    Parameters
    ----------
    max_retries : int
        Maximum number of retry attempts.
    backoff_factor : float
        Backoff factor for retries.

    Returns
    -------
    requests.Session
        Configured session with retry logic.
    """
    session = requests.Session()
    retry_strategy = Retry(
        total=max_retries,
        backoff_factor=backoff_factor,
        status_forcelist=[429, 500, 502, 503, 504],
        allowed_methods=["HEAD", "GET", "OPTIONS"],
    )
    adapter = HTTPAdapter(max_retries=retry_strategy)
    session.mount("http://", adapter)
    session.mount("https://", adapter)
    return session


def cached_path(
    url_or_filename: Union[str, Path], cache_dir: Optional[str] = None
) -> str:
    """
    Given something that might be a URL (or might be a local path),
    determine which. If it's a URL, download the file and cache it, and
    return the path to the cached file. If it's already a local path,
    make sure the file exists and then return the path.

    Parameters
    ----------
    url_or_filename : Union[str, Path]
        A URL or local file path.
    cache_dir : str, optional
        Directory to cache downloaded files.

    Returns
    -------
    str
        Path to the cached or local file.

    Raises
    ------
    ResourceNotFoundError
        If a local file doesn't exist.
    CacheError
        If there's an error downloading or caching a file.
    ValueError
        If the input cannot be parsed as a URL or path.
    """
    if cache_dir is None:
        cache_dir = DATASET_CACHE

    if isinstance(url_or_filename, Path):
        url_or_filename = str(url_or_filename)

    try:
        parsed = urlparse(url_or_filename)
    except Exception as e:
        logger.error(
            f"Failed to parse URL or filename: {url_or_filename}",
            extra={"error": str(e)},
        )
        raise ValueError(
            f"Unable to parse {url_or_filename} as a URL or path"
        ) from e

    if parsed.scheme in ("http", "https"):
        # URL, so get it from the cache (downloading if necessary)
        logger.info(
            f"Processing URL: {url_or_filename}", extra={"type": "url_download"}
        )
        return get_from_cache(url_or_filename, cache_dir)
    elif os.path.exists(url_or_filename):
        # File, and it exists.
        logger.debug(f"Using existing local file: {url_or_filename}")
        return url_or_filename
    elif parsed.scheme == "":
        # File, but it doesn't exist.
        logger.error(f"File not found: {url_or_filename}")
        raise ResourceNotFoundError(f"File {url_or_filename} not found")
    else:
        # Something unknown
        logger.error(f"Unknown scheme: {parsed.scheme} for {url_or_filename}")
        raise ValueError(
            f"Unable to parse {url_or_filename} as a URL or as a local path"
        )


def url_to_filename(url: str, etag: Optional[str] = None) -> str:
    """
    Convert `url` into a hashed filename in a repeatable way.
    If `etag` is specified, append its hash to the url's, delimited
    by a period.

    Parameters
    ----------
    url : str
        The URL to convert.
    etag : str, optional
        ETag to include in the filename hash.

    Returns
    -------
    str
        Hashed filename.
    """
    try:
        last_part = url.split("/")[-1]
        # Sanitize the last part of the URL
        last_part = sanitize_filename(last_part)

        url_bytes = url.encode("utf-8")
        url_hash = sha256(url_bytes)
        filename = url_hash.hexdigest()

        if etag:
            etag_bytes = etag.encode("utf-8")
            etag_hash = sha256(etag_bytes)
            filename += "." + etag_hash.hexdigest()

        filename += "." + last_part
        return filename
    except Exception as e:
        logger.error(f"Failed to create filename from URL: {url}", extra={"error": str(e)})
        raise CacheError(f"Failed to create filename from URL: {url}") from e


def filename_to_url(filename: str, cache_dir: Optional[str] = None) -> Tuple[str, str]:
    """
    Return the url and etag (which may be ``None``) stored for `filename`.

    Parameters
    ----------
    filename : str
        Cached filename.
    cache_dir : str, optional
        Cache directory.

    Returns
    -------
    Tuple[str, str]
        URL and etag.

    Raises
    ------
    ResourceNotFoundError
        If filename or its metadata don't exist.
    CacheValidationError
        If metadata is invalid.
    """
    if cache_dir is None:
        cache_dir = DATASET_CACHE

    try:
        validate_path(cache_dir, allow_create=False)
    except Exception as e:
        logger.error(f"Invalid cache directory: {cache_dir}", extra={"error": str(e)})
        raise CacheError(f"Invalid cache directory: {cache_dir}") from e

    cache_path = os.path.join(cache_dir, filename)
    if not os.path.exists(cache_path):
        raise ResourceNotFoundError(f"Cached file not found: {cache_path}")

    meta_path = cache_path + ".json"
    if not os.path.exists(meta_path):
        raise ResourceNotFoundError(f"Metadata file not found: {meta_path}")

    try:
        with open(meta_path, "r", encoding="utf-8") as meta_file:
            metadata = json.load(meta_file)
    except json.JSONDecodeError as e:
        logger.error(f"Invalid JSON in metadata file: {meta_path}", extra={"error": str(e)})
        raise CacheValidationError(f"Invalid metadata format in {meta_path}") from e
    except Exception as e:
        logger.error(f"Failed to read metadata: {meta_path}", extra={"error": str(e)})
        raise CacheError(f"Failed to read metadata from {meta_path}") from e

    url = metadata.get("url")
    etag = metadata.get("etag")

    if not url:
        raise CacheValidationError(f"No URL in metadata file: {meta_path}")

    return url, etag


def http_get(
    url: str, temp_file: IO, timeout: int = DEFAULT_TIMEOUT, session: Optional[requests.Session] = None
) -> None:
    """
    Download a file from a URL using HTTP GET with progress bar.

    Parameters
    ----------
    url : str
        URL to download from.
    temp_file : IO
        File object to write to.
    timeout : int, optional
        Request timeout in seconds.
    session : requests.Session, optional
        HTTP session to use. If None, creates a new session with retry logic.

    Raises
    ------
    DownloadError
        If download fails.
    ScispaCyTimeoutError
        If request times out.
    """
    if session is None:
        session = get_http_session()

    try:
        logger.info(f"Starting download: {url}", extra={"url": url})
        req = session.get(url, stream=True, timeout=timeout)
        req.raise_for_status()

        total = int(req.headers.get("content-length", 0))

        # Validate file size
        if total > 0:
            try:
                validate_file_size(total)
            except Exception as e:
                logger.error(
                    f"File size validation failed: {total} bytes",
                    extra={"url": url, "size": total},
                )
                raise

        pbar = tqdm(total=total, unit="iB", unit_scale=True, unit_divisor=1024)
        downloaded = 0

        for chunk in req.iter_content(chunk_size=1024 * 8):  # 8KB chunks
            if chunk:  # filter out keep-alive new chunks
                size = temp_file.write(chunk)
                pbar.update(size)
                downloaded += size

        pbar.close()
        logger.info(
            f"Download complete: {url}",
            extra={"url": url, "bytes_downloaded": downloaded},
        )

    except requests.exceptions.Timeout as e:
        logger.error(f"Download timeout: {url}", extra={"error": str(e)})
        raise ScispaCyTimeoutError(f"Download timeout for {url}") from e
    except requests.exceptions.HTTPError as e:
        logger.error(
            f"HTTP error during download: {url}",
            extra={"error": str(e), "status_code": e.response.status_code if e.response else None},
        )
        raise DownloadError(f"HTTP error downloading {url}: {e}") from e
    except requests.exceptions.RequestException as e:
        logger.error(f"Network error during download: {url}", extra={"error": str(e)})
        raise DownloadError(f"Network error downloading {url}: {e}") from e
    except Exception as e:
        logger.error(f"Unexpected error during download: {url}", extra={"error": str(e)})
        raise DownloadError(f"Failed to download {url}: {e}") from e


def get_from_cache(
    url: str,
    cache_dir: Optional[str] = None,
    timeout: int = DEFAULT_TIMEOUT,
    validate_security: bool = True,
) -> str:
    """
    Given a URL, look for the corresponding dataset in the local cache.
    If it's not there, download it. Then return the path to the cached file.

    Parameters
    ----------
    url : str
        URL to download.
    cache_dir : str, optional
        Directory to cache files.
    timeout : int, optional
        Request timeout in seconds.
    validate_security : bool, optional
        If True, validate URL against security policies.

    Returns
    -------
    str
        Path to cached file.

    Raises
    ------
    DownloadError
        If download fails.
    CacheError
        If caching operations fail.
    URLValidationError
        If URL fails security validation.
    """
    if cache_dir is None:
        cache_dir = DATASET_CACHE

    # Validate URL security
    if validate_security:
        try:
            validate_url(url)
        except Exception as e:
            logger.error(f"URL validation failed: {url}", extra={"error": str(e)})
            raise

    # Create cache directory
    try:
        os.makedirs(cache_dir, exist_ok=True)
        logger.debug(f"Cache directory ready: {cache_dir}")
    except Exception as e:
        logger.error(
            f"Failed to create cache directory: {cache_dir}", extra={"error": str(e)}
        )
        raise CacheError(f"Failed to create cache directory: {cache_dir}") from e

    # Create HTTP session with retry logic
    session = get_http_session()

    # Get file metadata
    try:
        logger.debug(f"Fetching metadata for: {url}")
        response = session.head(url, allow_redirects=True, timeout=timeout)
        response.raise_for_status()
    except requests.exceptions.Timeout as e:
        logger.error(f"Timeout fetching metadata: {url}", extra={"error": str(e)})
        raise ScispaCyTimeoutError(f"Timeout fetching metadata for {url}") from e
    except requests.exceptions.HTTPError as e:
        logger.error(
            f"HTTP error fetching metadata: {url}",
            extra={
                "error": str(e),
                "status_code": e.response.status_code if e.response else None,
            },
        )
        raise DownloadError(
            f"HEAD request failed for {url} with status {e.response.status_code if e.response else 'unknown'}"
        ) from e
    except requests.exceptions.RequestException as e:
        logger.error(
            f"Network error fetching metadata: {url}", extra={"error": str(e)}
        )
        raise DownloadError(f"Network error fetching metadata for {url}") from e

    etag = response.headers.get("ETag")
    filename = url_to_filename(url, etag)

    # Get cache path
    cache_path = os.path.join(cache_dir, filename)

    # Check if file is already cached
    if os.path.exists(cache_path):
        logger.info(f"Using cached file: {cache_path}", extra={"url": url})
        return cache_path

    # Download to temporary file, then copy to cache
    logger.info(f"File not in cache, downloading: {url}")

    try:
        with tempfile.NamedTemporaryFile(
            mode="wb", delete=False, dir=cache_dir
        ) as temp_file:
            temp_path = temp_file.name
            logger.debug(
                f"Downloading to temporary file: {temp_path}", extra={"url": url}
            )

            try:
                # Download file
                http_get(url, temp_file, timeout=timeout, session=session)

                # Flush and sync to disk
                temp_file.flush()
                os.fsync(temp_file.fileno())

            except Exception as e:
                # Clean up temporary file on error
                logger.error(
                    f"Download failed, cleaning up: {temp_path}",
                    extra={"error": str(e)},
                )
                try:
                    os.unlink(temp_path)
                except Exception:
                    pass
                raise

        # Move temporary file to final location
        try:
            logger.debug(f"Moving {temp_path} to {cache_path}")
            shutil.move(temp_path, cache_path)
        except Exception as e:
            logger.error(
                f"Failed to move temp file to cache",
                extra={"temp": temp_path, "cache": cache_path, "error": str(e)},
            )
            # Clean up temp file
            try:
                os.unlink(temp_path)
            except Exception:
                pass
            raise CacheError(f"Failed to cache file: {e}") from e

        # Write metadata
        meta = {"url": url, "etag": etag}
        meta_path = cache_path + ".json"
        try:
            with open(meta_path, "w", encoding="utf-8") as meta_file:
                json.dump(meta, meta_file, indent=2)
            logger.debug(f"Metadata written: {meta_path}")
        except Exception as e:
            logger.error(
                f"Failed to write metadata: {meta_path}", extra={"error": str(e)}
            )
            raise CacheError(f"Failed to write metadata: {e}") from e

        logger.info(f"File cached successfully: {cache_path}", extra={"url": url})
        return cache_path

    except (DownloadError, ScispaCyTimeoutError, CacheError):
        # Re-raise our custom exceptions
        raise
    except Exception as e:
        logger.error(f"Unexpected error caching file: {url}", extra={"error": str(e)})
        raise CacheError(f"Unexpected error caching {url}: {e}") from e
