"""上流 L4cache/kemono-dl (6f432fc) を取得・展開するモジュール（無改造）"""
import os
import shutil
import zipfile
import tempfile
import urllib.request
from pathlib import Path

KEMONO_DL_REPO = "L4cache/kemono-dl"
KEMONO_DL_COMMIT = "6f432fc050233cb14bf825529a4cdf6ca5bcfdc2"
DEFAULT_ZIP_URL = f"https://codeload.github.com/{KEMONO_DL_REPO}/zip/{KEMONO_DL_COMMIT}"


def has_engine(dest_dir) -> bool:
    base = Path(dest_dir)
    return (base / "kemono-dl.py").is_file() and (base / "src" / "main.py").is_file()


def fetch_engine(dest_dir, progress_cb=None, url=None) -> None:
    base = Path(dest_dir).resolve()
    if has_engine(base):
        return

    zip_url = url or os.environ.get("KEMOFFU_ENGINE_URL") or DEFAULT_ZIP_URL
    tmp_dir = Path(tempfile.mkdtemp(prefix="kemoffu_engine_fetch_"))
    zip_path = tmp_dir / "kemono_dl.zip"
    try:
        req = urllib.request.Request(
            zip_url,
            headers={"User-Agent": "KemoffuDownloader/2.0.0 (+https://github.com/r1rk/kemoffu_downloader)"},
        )
        with urllib.request.urlopen(req, timeout=30) as res, open(zip_path, "wb") as f:
            total_hdr = res.headers.get("Content-Length")
            total_bytes = int(total_hdr) if total_hdr and total_hdr.isdigit() else 0
            downloaded = 0
            while True:
                chunk = res.read(65536)
                if not chunk:
                    break
                f.write(chunk)
                downloaded += len(chunk)
                if progress_cb:
                    done_mb = downloaded / (1024 * 1024)
                    if total_bytes > 0:
                        pct = min(100, int(downloaded * 100 / total_bytes))
                        total_mb = total_bytes / (1024 * 1024)
                        progress_cb(pct, f"{done_mb:.1f} MB / {total_mb:.1f} MB")
                    else:
                        progress_cb(0, f"{done_mb:.1f} MB")

        if progress_cb:
            progress_cb(100, "展開しています..." if os.environ.get("LANG", "").startswith("ja") or True else "Extracting...")

        base.mkdir(parents=True, exist_ok=True)
        with zipfile.ZipFile(zip_path, "r") as zf:
            for info in zf.infolist():
                parts = info.filename.split("/", 1)
                if len(parts) < 2 or not parts[1]:
                    continue
                rel = parts[1]
                if rel != "kemono-dl.py" and not rel.startswith("src/"):
                    continue
                target = (base / rel).resolve()
                if not (str(target).startswith(str(base) + os.sep) or target == base):
                    continue
                if info.is_dir():
                    target.mkdir(parents=True, exist_ok=True)
                else:
                    target.parent.mkdir(parents=True, exist_ok=True)
                    with zf.open(info) as src_f, open(target, "wb") as dst_f:
                        shutil.copyfileobj(src_f, dst_f)

        if not has_engine(base):
            raise RuntimeError("展開後に kemono-dl.py または src/main.py が見つかりません。")
    finally:
        shutil.rmtree(tmp_dir, ignore_errors=True)
