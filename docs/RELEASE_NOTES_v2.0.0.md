# Release Notes — v2.0.0

## 日本語 (ja)

> **重要なお知らせ**: **1.1.1 以前の方は手動で入れ直し**をお願いします（配布形式が `onedir` 構成へ移行し、旧 `UpdateChecker` は `url` フィールドのみ参照していたため自動通知・自動更新の対象外です）。

### 主な変更点
- **配布構成の刷新 (`onedir` + アドオン分離)**: `kemoffu-base.zip`（90MB 未満）と任意の `webengine-addon.zip` に分割し、SHA256 チェックサム（`SHA256SUMS.txt`）を公開しました。
- **Python のインストール不要化 (F-36)**: 配布版 `.exe` ではシステムの Python を一切使わず、アプリ自身の内部実行モード（`--internal-run-kemono-dl`）で同梱 `kemono-dl` を動作させます。一時停止・再開・強制停止も従来どおり機能します。
- **`kemono-dl` の同梱 (F-34)**: 修正済みの `kemono-dl.py` / `src/` をパッケージに同梱し、新規環境でも初回起動時の外部ダウンロードなしで動作するようにしました。
- **pawchive 404 の修正 (F-30 / F-31)**: pawchive の添付ファイル URL 生成を `attachment['server']` / `file.{domain}` 基準に修正し、404 発生時には別ノードで最大 2 回自動再試行するよう改善しました。
- **ログイン画面・WebEngine の修正 (F-35 / G1-4)**: WebEngine アドオン展開環境で `CookieLoginDialog` が開かない問題について、`QTWEBENGINEPROCESS_PATH` 等のパス解決およびプロファイル初期化を整備し、ログイン画面の読み込みと Cookie 取得が正常に完了することを確認しました。
- **その他の安定化**: `kemono.cr` API の `Accept: text/css` 対応と `application/octet-stream` フォールバック（F-29）、一時停止中のタイムアウト監視抑止（F-32）、`UpdateChecker` の `download_url` 参照対応（F-24）を実施しました。

---

## English (en)

> **Important Notice**: **Users on v1.1.1 or earlier must reinstall manually** (the distribution switched to `onedir` layout and older `UpdateChecker` versions did not read `download_url`).

### Highlights
- **New Distribution Layout (`onedir` + Optional Addon)**: Split packages into `kemoffu-base.zip` (< 90 MB) and optional `webengine-addon.zip`, with SHA256 verification (`SHA256SUMS.txt`).
- **No Python Installation Required (F-36)**: The packaged `.exe` runs the bundled `kemono-dl` internally via `--internal-run-kemono-dl` without requiring a system Python installation. Suspend, resume, and force-stop continue to work as before.
- **Bundled `kemono-dl` (F-34)**: Patched `kemono-dl.py` and `src/` are now bundled directly in the distribution so fresh installs work out of the box without downloading from GitHub on first launch.
- **404 Fixes (F-30 / F-31)**: Fixed pawchive attachment URL routing to use `attachment['server']` / `file.{domain}` instead of `n{node}`, and added up to 2 automatic retries on alternate nodes upon 404 responses.
- **Browser Login Dialog Fix (F-35 / G1-4)**: Fixed WebEngine addon path/environment setup (`QTWEBENGINEPROCESS_PATH`, resources, locales) and verified `CookieLoginDialog` opens, loads the login page, and saves extracted cookies properly.
- **Additional Reliability Improvements**: Added `Accept: text/css` retry and `application/octet-stream` decompression/fallback for `kemono.cr` APIs (F-29), suppressed watchdog stall kills while paused (F-32), and updated `UpdateChecker` to read `download_url` (F-24).
