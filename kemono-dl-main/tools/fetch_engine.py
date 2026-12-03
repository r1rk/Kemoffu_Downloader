"""開発用 CLI: engine_fetch.fetch_engine を呼び出してリポジトリ直下にエンジンを配置する"""
import sys
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BASE))

from engine_fetch import fetch_engine  # noqa: E402


def main():
    def _progress(pct, msg):
        print(f"[{pct:3d}%] {msg}", flush=True)

    try:
        fetch_engine(BASE, progress_cb=_progress)
        print("fetch_engine: OK", flush=True)
    except Exception as e:
        print(f"[ERROR] fetch_engine failed: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
