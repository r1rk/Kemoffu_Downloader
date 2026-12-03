import os
import re
import time
import json
import threading
from urllib.parse import urlparse
from PyQt6.QtCore import QObject, pyqtSignal

try:
    from curl_cffi import requests as cffi_requests
    HAS_CURL_CFFI = True
except ImportError:
    import requests as cffi_requests
    HAS_CURL_CFFI = False

APP_UA_DEFAULT = "KemoffuDownloader/1.2.0 (+https://github.com/r1rk/kemoffu_downloader)"


class IpGate:
    """プロキシ/IPごとの適応型レートリミットゲート (2〜8本)"""
    def __init__(self, initial_limit=5, min_limit=2, max_limit=8):
        self.limit = initial_limit
        self.min_limit = min_limit
        self.max_limit = max_limit
        self.consecutive_success = 0
        self.active_count = 0
        self.lock = threading.Lock()

    def record_success(self):
        with self.lock:
            self.consecutive_success += 1
            if self.consecutive_success >= 10:
                self.limit = min(self.max_limit, self.limit + 1)
                self.consecutive_success = 0

    def record_failure(self):
        with self.lock:
            self.limit = max(self.min_limit, self.limit - 1)
            self.consecutive_success = 0


def build_file_urls(post: dict, domain: str) -> list:
    """file.path と attachments[].path からダウンロード対象URLリストを生成"""
    urls = []
    # 1. メイン画像
    post_file = post.get('file')
    if post_file and isinstance(post_file, dict) and post_file.get('path'):
        name = post_file.get('name') or post_file['path'].split('/')[-1]
        fn, ext = os.path.splitext(name)
        server = post_file.get('server')
        if server:
            url = f"{server.rstrip('/')}/data{post_file['path']}?f={name}"
            alt_url = f"https://file.{domain}/data{post_file['path']}?f={name}"
        else:
            url = f"https://file.{domain}/data{post_file['path']}?f={name}"
            alt_url = f"https://n2.{domain}/data{post_file['path']}?f={name}"
        urls.append({
            'url': url,
            'alt_url': alt_url,
            'filename': fn,
            'ext': ext.lstrip('.'),
            'name': name,
            'path': post_file['path'],
            'index': 1
        })
    # 2. 添付ファイル
    attachments = post.get('attachments') or []
    for att in attachments:
        if not isinstance(att, dict) or not att.get('path'):
            continue
        if post_file and att.get('path') == post_file.get('path'):
            continue
        name = att.get('name') or att['path'].split('/')[-1]
        fn, ext = os.path.splitext(name)
        server = att.get('server')
        if server:
            url = f"{server.rstrip('/')}/data{att['path']}?f={name}"
            alt_url = f"https://file.{domain}/data{att['path']}?f={name}"
        else:
            url = f"https://file.{domain}/data{att['path']}?f={name}"
            alt_url = f"https://n2.{domain}/data{att['path']}?f={name}"
        urls.append({
            'url': url,
            'alt_url': alt_url,
            'filename': fn,
            'ext': ext.lstrip('.'),
            'name': name,
            'path': att['path'],
            'index': len(urls) + 1
        })
    return urls


def expand_pattern(pattern: str, ctx: dict, date_pattern: str = "%Y%m%d") -> str:
    """{published} {id} {title} {index} {filename} {ext} を解決"""
    pub = ctx.get('published', '')
    if pub and isinstance(pub, str):
        clean_date = re.sub(r'[^0-9]', '', pub)[:8]
    else:
        clean_date = "unknown_date"

    res = pattern
    replacements = {
        '{published}': clean_date,
        '{id}': str(ctx.get('id', '')),
        '{title}': str(ctx.get('title', 'No Title')),
        '{index}': str(ctx.get('index', 1)).zfill(2),
        '{filename}': str(ctx.get('filename', '')),
        '{ext}': str(ctx.get('ext', '')),
        '{username}': str(ctx.get('username', 'unknown')),
        '{service}': str(ctx.get('service', 'unknown')),
        '{site}': str(ctx.get('site', 'pawchive.pw')),
    }
    for k, v in replacements.items():
        safe_v = re.sub(r'[\\/:*?"<>|]', '_', str(v))
        res = res.replace(k, safe_v)
    return res


def download_one(session, url: str, dest: str, proxy: str = None, gate: IpGate = None,
                 app_ua: str = None, cancel_event: threading.Event = None,
                 pause_event: threading.Event = None, progress_cb = None,
                 alt_url: str = None) -> bool:
    """.part + Rangeレジューム + 403でUA差し替え最大3回"""
    part_file = dest + ".part"
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    if os.path.exists(dest) and os.path.getsize(dest) > 0:
        return True

    resume_bytes = os.path.getsize(part_file) if os.path.exists(part_file) else 0
    proxies = {"http": proxy, "https": proxy} if proxy else None

    ua_candidates = [
        app_ua or APP_UA_DEFAULT,
        "KemonoDownloader/2.0 (compatible; curl)",
        "PawchiveDownloader/1.0 (+https://github.com/r1rk/kemoffu_downloader)"
    ]

    target_urls = [url]
    if alt_url and alt_url != url:
        target_urls.append(alt_url)

    for current_url in target_urls:
        for attempt, ua in enumerate(ua_candidates):
            if cancel_event and cancel_event.is_set():
                return False

            while pause_event and pause_event.is_set():
                time.sleep(0.5)
                if cancel_event and cancel_event.is_set():
                    return False

            headers = {
                "User-Agent": ua,
                "Referer": "https://pawchive.pw/",
                "Accept": "*/*"
            }
            if resume_bytes > 0:
                headers["Range"] = f"bytes={resume_bytes}-"

            try:
                resp = session.get(current_url, headers=headers, proxies=proxies, stream=True, timeout=30)
                if resp.status_code in (200, 206):
                    mode = 'ab' if (resume_bytes > 0 and resp.status_code == 206) else 'wb'
                    if mode == 'wb':
                        resume_bytes = 0
                    
                    content_length = resp.headers.get('content-length')
                    total_bytes = int(content_length) + resume_bytes if content_length else 0
                    downloaded_bytes = resume_bytes

                    with open(part_file, mode) as f:
                        for chunk in resp.iter_content(chunk_size=65536):
                            if cancel_event and cancel_event.is_set():
                                return False
                            while pause_event and pause_event.is_set():
                                time.sleep(0.5)
                            if chunk:
                                f.write(chunk)
                                downloaded_bytes += len(chunk)
                                if progress_cb and total_bytes > 0:
                                    progress_cb(downloaded_bytes, total_bytes)

                    os.replace(part_file, dest)
                    if gate:
                        gate.record_success()
                    return True
                elif resp.status_code == 403:
                    if gate:
                        gate.record_failure()
                    time.sleep(1)
                    continue
                elif resp.status_code == 416:
                    if os.path.exists(part_file) and os.path.getsize(part_file) > 0:
                        os.replace(part_file, dest)
                    return True
                elif resp.status_code == 429:
                    if gate:
                        gate.record_failure()
                    time.sleep(30)
                    continue
                else:
                    if gate:
                        gate.record_failure()
                    return False
            except Exception:
                if gate:
                    gate.record_failure()
                time.sleep(1)
                continue
    return False


class NativeWorker(QObject):
    log_signal = pyqtSignal(str, str)
    progress_signal = pyqtSignal(str, float, float, str)
    finished_signal = pyqtSignal(str, dict, bool, bool)
    preview_signal = pyqtSignal(str, str, str, str, str, str, str, str)

    def __init__(self, task, proxy, base_args, is_custom_dest, final_dest_dir,
                 dirname_pattern, fetch_previews=False, kemono_dl_path=None,
                 python_executable=None, app_ua=None):
        super().__init__()
        self.task = task
        self.task_id = task["id"]
        self.proxy = proxy
        self.base_args = base_args
        self.is_custom_dest = is_custom_dest
        self.final_dest_dir = final_dest_dir
        self.dirname_pattern = dirname_pattern
        self.fetch_previews = fetch_previews
        self.app_ua = app_ua or APP_UA_DEFAULT

        self.current_domain = "pawchive.pw"
        self.current_service = None
        self.current_username = "unknown"
        self.current_user_id = None
        self.exit_code = -1
        self.success = False
        self.proxy_dead = False
        self.skipped_never_imported = False

        # WorkerProcess 完全互換インターフェース
        self.active_preview_tasks = 0
        self.cli_finished = False
        self._finalized = False

        self.error_count_403_file = 0
        self.error_count_403_api = 0
        self.consecutive_file_403 = 0
        self.error_count_429 = 0

        self.cancel_event = threading.Event()
        self.pause_event = threading.Event()
        self.thread = None
        self.gate = IpGate()

        # パス設定
        if self.is_custom_dest:
            safe_pattern = re.sub(r'^[a-zA-Z]:', '', self.dirname_pattern).lstrip('\\/')
            base_staging = os.path.join(os.environ.get("LOCALAPPDATA", os.path.expanduser("~")), "kemoffu_downloader", "_temp_staging_batch")
            self.staging_dir = base_staging
            self.dest_root = os.path.join(self.staging_dir, safe_pattern)
        else:
            self.staging_dir = None
            self.dest_root = self.dirname_pattern

    def start(self):
        self.thread = threading.Thread(target=self._run, daemon=True)
        self.thread.start()

    def suspend(self):
        self.pause_event.set()
        self.log_signal.emit(self.task_id, "一時停止しました")

    def resume(self):
        self.pause_event.clear()
        self.log_signal.emit(self.task_id, "再開しました")

    def stop(self, force=False):
        self.cancel_event.set()

    def check_and_finalize(self):
        """WorkerProcess互換: プレビュー取得完了を待ってから終了シグナルを発行"""
        if not self.cli_finished:
            return
        if self.active_preview_tasks > 0:
            return
        if self._finalized:
            return
        self._finalized = True
        self.finished_signal.emit(self.task_id, self.task, self.success, self.skipped_never_imported)

    def _run(self):
        target = self.task.get("target", "")
        self.log_signal.emit(self.task_id, f"開始 (Native): {target} (Proxy: {self.proxy or 'None'})")

        m = re.search(r'https://([^/]+)/([^/]+)/user/([^/]+)(?:/post/([^/]+))?', target)
        if not m:
            self.log_signal.emit(self.task_id, f"無効なURL形式: {target}")
            self.exit_code = 1
            self.success = False
            self.cli_finished = True
            self.check_and_finalize()
            return

        self.current_domain, self.current_service, self.current_user_id, post_id = m.groups()
        self.current_username = self.task.get("extracted_name") or "unknown"

        # アーカイブファイル取得
        archive_path = None
        for i, arg in enumerate(self.base_args):
            if arg == "--archive" and i + 1 < len(self.base_args):
                archive_path = self.base_args[i + 1]
                break

        # アーカイブチェック
        if archive_path and post_id and os.path.exists(archive_path):
            with open(archive_path, 'r', encoding='utf-8', errors='ignore') as f:
                archived = set(line.strip() for line in f)
            expected_archive_line = f"https://{self.current_domain}/{self.current_service}/user/{self.current_user_id}/post/{post_id}"
            if expected_archive_line in archived:
                self.log_signal.emit(self.task_id, f"INFO:Skipping post {post_id} | post already archived")
                self.exit_code = 0
                self.success = True
                self.cli_finished = True
                self.check_and_finalize()
                return

        session = cffi_requests.Session()
        proxies = {"http": self.proxy, "https": self.proxy} if self.proxy else None

        # 単一投稿のメタデータ取得
        if post_id:
            api_url = f"https://{self.current_domain}/api/v1/{self.current_service}/user/{self.current_user_id}/post/{post_id}"
            headers = {"User-Agent": self.app_ua, "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8"}
            try:
                resp = session.get(api_url, headers=headers, proxies=proxies, timeout=30)
                if resp.status_code == 200:
                    post_data = resp.json()
                    if isinstance(post_data, list) and len(post_data) > 0:
                        post = post_data[0]
                    elif isinstance(post_data, dict):
                        post = post_data.get('post') or post_data
                    else:
                        post = {}
                else:
                    self.log_signal.emit(self.task_id, f"APIエラー: HTTP {resp.status_code}")
                    self.exit_code = 1
                    self.success = False
                    self.cli_finished = True
                    self.check_and_finalize()
                    return
            except Exception as e:
                self.log_signal.emit(self.task_id, f"API取得例外: {e}")
                self.exit_code = 1
                self.success = False
                self.cli_finished = True
                self.check_and_finalize()
                return

            post_title = post.get('title', 'No Title')
            self.log_signal.emit(self.task_id, f"INFO:Downloading Post | {post_title}")

            file_list = build_file_urls(post, self.current_domain)
            if not file_list:
                self.log_signal.emit(self.task_id, "INFO:添付ファイルなし")

            # 保存先ディレクトリ
            ctx = {
                'published': post.get('published', ''),
                'id': post.get('id', post_id),
                'title': post_title,
                'username': self.current_username,
                'service': self.current_service,
                'site': self.current_domain
            }
            post_dir = expand_pattern(self.dest_root, ctx)

            # ファイルダウンロード
            all_ok = True
            for f_info in file_list:
                if self.cancel_event.is_set():
                    all_ok = False
                    break
                f_ctx = dict(ctx)
                f_ctx.update(f_info)
                fname = f"{f_info['index']}_{f_info['name']}"
                dest_path = os.path.join(post_dir, fname)

                self.log_signal.emit(self.task_id, f"INFO:Downloading: {fname}")

                def on_progress(cur, tot):
                    pct = (cur / tot) * 100 if tot > 0 else 0
                    self.progress_signal.emit(self.task_id, cur / (1024*1024), tot / (1024*1024),
                                              f"{cur//1024}KB / {tot//1024}KB ({pct:.1f}%)")

                ok = download_one(
                    session, f_info['url'], dest_path, proxy=self.proxy,
                    gate=self.gate, app_ua=self.app_ua,
                    cancel_event=self.cancel_event, pause_event=self.pause_event,
                    progress_cb=on_progress, alt_url=f_info.get('alt_url')
                )
                if not ok:
                    self.log_signal.emit(self.task_id, f"ERROR:Failed to download: {f_info['url']}")
                    all_ok = False
                    break

            if all_ok:
                if archive_path and post_id:
                    try:
                        os.makedirs(os.path.dirname(archive_path), exist_ok=True)
                        with open(archive_path, 'a', encoding='utf-8') as f:
                            f.write(f"https://{self.current_domain}/{self.current_service}/user/{self.current_user_id}/post/{post_id}\n")
                    except Exception as e:
                        self.log_signal.emit(self.task_id, f"アーカイブ書き込みエラー: {e}")
                self.exit_code = 0
                self.success = True
            else:
                self.exit_code = 1
                self.success = False

        self.cli_finished = True
        self.check_and_finalize()
