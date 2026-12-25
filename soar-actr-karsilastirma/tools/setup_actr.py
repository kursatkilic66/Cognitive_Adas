"""Download, verify and build the official ACT-R 7.27.7 sources (single-threaded).

Why from source: the prebuilt ACT-R application does not start on macOS 27,
because the system maps its shared library cache over the fixed address that the
bundled Lisp runtime needs. A current SBCL does not have this problem.

Why single-threaded: it is the same architecture code, but it needs no extra Lisp
libraries and no network port, so several models can run in parallel.

Usage:  python -m tools.setup_actr      (requires: brew install sbcl)
"""

from __future__ import annotations

import hashlib
import io
import shutil
import subprocess
import urllib.request
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ACTR_DIR = ROOT / "third_party" / "act-r"
CORE_PATH = ROOT / "third_party" / "act-r.core"

ACTR_VERSION = "7.27.7"
MIRROR = "asmaloney/ACT-R"  # unmodified mirror of the CMU distribution
ZIP_URL = (
    f"https://github.com/{MIRROR}/releases/download/"
    f"v{ACTR_VERSION}/actr-super-slim-v{ACTR_VERSION}.zip"
)
ZIP_SHA256 = "37b3cd583dcf85f85c2841b83f03900efcd4748bc24608644aeb4df14da59de1"
RAW_URL = f"https://raw.githubusercontent.com/{MIRROR}/v{ACTR_VERSION}/"

# The release zip leaves out other-files/, which holds the keyboard device.
# Values are git blob hashes of the files at tag v7.27.7.
OTHER_FILES = {
    "other-files/bold.lisp": "2b1a08da67767eae1a2b80d4198f8d9cab8a884b",
    "other-files/buffer-history.lisp": "70d9d32e9b1e15711d467d1ac40c8a14cbb4150f",
    "other-files/env-graphic-trace.lisp": "a589a43e7a2ae8c0f8cf5d13662370d3dd399200",
    "other-files/keyboard.lisp": "9d8b7ff220916fb60f449a0e7b49199f610b6d05",
    "other-files/microphone.lisp": "4a2d8148302ef44d579493840345d5c54c23fef4",
    "other-files/mouse.lisp": "e47f7281e33567f1632e23fda28fe4b04c3ae64a",
    "other-files/perceptual-history.lisp": "af7f89fe9349f19d5fa59fcaf51c0b8389edfe84",
    "other-files/production-history.lisp": "b93e32a80a7492a2527310fb63f017e18090d8ac",
    "other-files/retrieval-history.lisp": "2070fd6c2b0b5edd9eb318b62425b89dfd8a8cac",
    "other-files/system-param-init.lisp": "17d31a2a2eb02cb81cd2f831cc5f2cd092f6e7e8",
}

# Recent SBCL versions drop the CL-USER nickname when a package is redefined.
# ACT-R already adds the nickname for CLISP; this does the same for SBCL.
PATCH_FILE = "load-act-r.lisp"
PATCH_OLD = """#+(and :sbcl (not :win32))
  (eval `(defpackage ,(package-name *package*) (:shadow "RESET" )))"""
PATCH_NEW = """#+(and :sbcl (not :win32))
  (eval `(defpackage ,(package-name *package*) (:nicknames "CL-USER") (:shadow "RESET" )))"""


def find_sbcl() -> str:
    """Return the path of the SBCL executable or fail with install advice."""
    path = shutil.which("sbcl") or "/opt/homebrew/bin/sbcl"
    if not Path(path).exists():
        raise SystemExit("SBCL not found. Install it with: brew install sbcl")
    return path


def _get(url: str) -> bytes:
    with urllib.request.urlopen(url, timeout=60) as response:
        return response.read()


def _git_blob_sha1(data: bytes) -> str:
    return hashlib.sha1(b"blob %d\0" % len(data) + data).hexdigest()


def download() -> None:
    """Fetch the pinned sources, checking every file against a fixed hash."""
    data = _get(ZIP_URL)
    if hashlib.sha256(data).hexdigest() != ZIP_SHA256:
        raise SystemExit("ACT-R zip does not match the pinned SHA-256.")
    ACTR_DIR.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        archive.extractall(ACTR_DIR)
    for name, expected in OTHER_FILES.items():
        content = _get(RAW_URL + name)
        if _git_blob_sha1(content) != expected:
            raise SystemExit(f"{name} does not match the pinned hash.")
        target = ACTR_DIR / name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(content)

    source = ACTR_DIR / PATCH_FILE
    text = source.read_text()
    if text.count(PATCH_OLD) != 1:
        raise SystemExit(f"Cannot apply the SBCL patch to {PATCH_FILE}.")
    source.write_text(text.replace(PATCH_OLD, PATCH_NEW))


def build_core() -> None:
    """Compile ACT-R and save a Lisp image so that later starts are instant."""
    CORE_PATH.unlink(missing_ok=True)
    loader = ACTR_DIR / "load-single-threaded-act-r.lisp"
    script = (
        "(progn (handler-bind ((warning #'muffle-warning))"
        f' (load "{loader}"))'
        f' (sb-ext:save-lisp-and-die "{CORE_PATH}"))'
    )
    command = [find_sbcl(), "--noinform", "--no-sysinit", "--no-userinit"]
    command += ["--non-interactive", "--eval", script]
    result = subprocess.run(command, capture_output=True, text=True, timeout=600)
    if not CORE_PATH.exists():
        raise SystemExit("ACT-R build failed:\n" + (result.stdout + result.stderr)[-3000:])


def main() -> None:
    download()
    build_core()
    print(f"ACT-R {ACTR_VERSION} ready: {CORE_PATH.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
