import hashlib
import math
import os
if not hasattr(os, "process_cpu_count"):
    os.process_cpu_count = os.cpu_count
import shutil
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Tuple

VENDOR_DIR = Path(__file__).resolve().parent / "vendor"
if VENDOR_DIR.is_dir() and str(VENDOR_DIR) not in sys.path:
    sys.path.insert(0, str(VENDOR_DIR))

from app.core.event import Event, eventmanager
from app.log import logger
from app.plugins import _PluginBase
from app.schemas.types import EventType, NotificationType

SKIP_SUFFIXES = (".tmp", ".part", ".!qb", ".crdownload", ".uploading")
HISTORY_LIMIT = 500


def _fmt_size(size_bytes: int) -> str:
    if size_bytes >= 1024 * 1024 * 1024:
        return f"{size_bytes / (1024 * 1024 * 1024):.2f} GB"
    return f"{size_bytes / (1024 * 1024):.1f} MB"


class _ProgressFileReader:
    """File-like wrapper that reports read bytes for real-time OSS upload progress."""

    def __init__(self, path: Path, total_bytes: int, on_progress: Callable[[int, int], None]):
        self._fp = open(path, "rb")
        self._total = max(1, int(total_bytes))
        self._on_progress = on_progress
        self._max_pos = 0
        self._last_cb = 0.0
        self.name = str(path)

    def read(self, size: int = -1) -> bytes:
        data = self._fp.read(size)
        if data:
            pos = self._fp.tell()
            if pos > self._max_pos:
                self._max_pos = pos
                now = time.monotonic()
                if now - self._last_cb >= 0.25 or pos >= self._total:
                    self._last_cb = now
                    self._on_progress(min(pos, self._total), self._total)
        return data

    def seek(self, offset: int, whence: int = 0) -> int:
        return self._fp.seek(offset, whence)

    def tell(self) -> int:
        return self._fp.tell()

    def fileno(self) -> int:
        return self._fp.fileno()

    def close(self) -> None:
        self._fp.close()

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.close()
        return False


class CD2ArchiveRelay(_PluginBase):
    # 插件名称
    plugin_name = "115 秒传接力"
    # 插件描述
    plugin_desc = "监听硬链接整理完成，使用 115 Cookie 走客户端原生接口秒传至网盘目标目录（0 流量、不走 Open API 限流），未命中自动重试或兜底直传，传完自动清理硬链接。"
    # 插件图标
    plugin_icon = "refresh2.png"
    # 插件版本
    plugin_version = "2.2.0"
    # 插件作者
    plugin_author = "noway2004"
    # 作者主页
    author_url = "https://github.com/noway2004"
    # 插件配置项ID前缀
    plugin_config_prefix = "cd2archiverelay_"
    # 加载顺序
    plugin_order = 20
    # 可使用的用户级别
    auth_level = 1

    # 配置属性
    _enabled: bool = False
    _notify: bool = False
    _onlyonce: bool = False
    _cookies_115: str = ""
    _source_dir: str = "/link/mp_secupload"
    _dest_115_dir: str = "/下载归档"
    _retry_interval: int = 180
    _fallback_after_failures: int = 3
    _fallback_cd2_dir: str = ""
    _legacy_cd2_src: str = ""
    _delete_on_success: bool = True
    _poll_interval: int = 15

    # 运行态缓存
    _scan_lock = threading.Lock()
    _state_lock = threading.Lock()
    _client = None
    _client_cookie: str = ""
    _cached_pid: Optional[int] = None
    _cached_pid_dir: str = ""
    _sha1_cache: Dict[Tuple[int, int, int], str] = {}
    _retry_state: Dict[str, Dict[str, Any]] = {}
    _in_progress: set = set()
    _running_tasks: Dict[str, Dict[str, Any]] = {}
    _queued_tasks: Dict[str, Dict[str, Any]] = {}
    _legacy_tracked: Dict[str, Tuple[Tuple[int, int, int], float]] = {}
    _rapid_pool: Optional[ThreadPoolExecutor] = None
    _oss_pool: Optional[ThreadPoolExecutor] = None
    _order_seq: int = 0

    @classmethod
    def _ensure_pools(cls) -> Tuple[ThreadPoolExecutor, ThreadPoolExecutor]:
        with cls._state_lock:
            if cls._rapid_pool is None:
                cls._rapid_pool = ThreadPoolExecutor(max_workers=2, thread_name_prefix="cd2-rapid")
            if cls._oss_pool is None:
                cls._oss_pool = ThreadPoolExecutor(max_workers=2, thread_name_prefix="cd2-oss")
            return cls._rapid_pool, cls._oss_pool

    def init_plugin(self, config: dict = None):
        if config:
            self._enabled = bool(config.get("enabled", False))
            self._notify = bool(config.get("notify", False))
            self._onlyonce = bool(config.get("onlyonce", False))
            self._cookies_115 = (config.get("cookies_115") or "").strip()
            self._source_dir = (config.get("source_dir") or "/link/mp_secupload").strip()
            self._dest_115_dir = (config.get("dest_115_dir") or "/下载归档").strip()
            self._fallback_cd2_dir = (config.get("fallback_cd2_dir") or "").strip()
            self._legacy_cd2_src = (config.get("legacy_cd2_src") or "").strip()
            self._delete_on_success = bool(config.get("delete_on_success", True))
            try:
                self._retry_interval = max(15, int(config.get("retry_interval") or 180))
            except Exception:
                self._retry_interval = 180
            try:
                raw_fb = config.get("fallback_after_failures")
                self._fallback_after_failures = max(0, int(3 if raw_fb is None or raw_fb == "" else raw_fb))
            except Exception:
                self._fallback_after_failures = 3
            try:
                self._poll_interval = max(5, int(config.get("poll_interval") or 15))
            except Exception:
                self._poll_interval = 15

            with self._state_lock:
                if self._cookies_115 != self._client_cookie:
                    self._client = None
                    self._client_cookie = ""
                    self._cached_pid = None
                if self._dest_115_dir != self._cached_pid_dir:
                    self._cached_pid = None
                    self._cached_pid_dir = ""

        if self._onlyonce:
            logger.info("【115秒传接力】收到立即运行指令，开始执行全量秒传巡检...")
            self._onlyonce = False
            self.update_config(self._dump_config())
            threading.Thread(target=self.scan_and_relay, kwargs={"force_now": True}, daemon=True).start()

    def _dump_config(self) -> Dict[str, Any]:
        return {
            "enabled": self._enabled,
            "notify": self._notify,
            "onlyonce": False,
            "cookies_115": self._cookies_115,
            "source_dir": self._source_dir,
            "dest_115_dir": self._dest_115_dir,
            "retry_interval": self._retry_interval,
            "fallback_after_failures": self._fallback_after_failures,
            "fallback_cd2_dir": self._fallback_cd2_dir,
            "legacy_cd2_src": self._legacy_cd2_src,
            "delete_on_success": self._delete_on_success,
            "poll_interval": self._poll_interval,
        }

    def get_state(self) -> bool:
        return self._enabled

    @staticmethod
    def get_render_mode() -> Tuple[str, Optional[str]]:
        return "vue", "dist/assets"

    @staticmethod
    def get_command() -> List[Dict[str, Any]]:
        return []

    def get_api(self) -> List[Dict[str, Any]]:
        return [
            {
                "path": "/status",
                "endpoint": self.api_status,
                "methods": ["GET"],
                "auth": "bear",
                "summary": "获取运行中/等待中任务队列与历史记录（支持搜索与分页）",
            },
            {
                "path": "/scan",
                "endpoint": self.api_trigger_scan,
                "methods": ["POST"],
                "auth": "bear",
                "summary": "立即触发一次秒传巡检",
            },
        ]

    def get_service(self) -> List[Dict[str, Any]]:
        if self._enabled:
            return [
                {
                    "id": "CD2ArchiveRelay",
                    "name": "115 秒传接力巡检",
                    "trigger": "interval",
                    "func": self.scan_and_relay,
                    "kwargs": {"seconds": self._poll_interval},
                }
            ]
        return []

    def get_form(self) -> Tuple[List[dict], Dict[str, Any]]:
        return [], self._dump_config()

    def get_page(self) -> List[dict]:
        return []

    def _update_running(self, key: str, *, stage: Optional[str] = None, percent: Optional[float] = None, done_bytes: Optional[int] = None, total_bytes: Optional[int] = None):
        with self._state_lock:
            task = self._running_tasks.get(key)
            if not task:
                return
            if stage is not None:
                task["stage"] = stage
            if percent is not None:
                task["percent"] = round(max(0.0, min(100.0, float(percent))), 1)
            if done_bytes is not None:
                task["done_bytes"] = int(done_bytes)
            if total_bytes is not None and total_bytes > 0:
                task["total_bytes"] = int(total_bytes)
                task["size"] = _fmt_size(int(total_bytes))
            task["updated_at"] = time.time()

    def _collect_queue_snapshot(self) -> Tuple[List[Dict[str, Any]], int, int]:
        now_wall = time.time()
        now_mono = time.monotonic()

        with self._state_lock:
            running_raw = [dict(v) for v in self._running_tasks.values()]
            queued_raw = [dict(v) for k, v in self._queued_tasks.items() if k not in self._running_tasks]
            retry_copy = {k: dict(v) for k, v in self._retry_state.items()}
            legacy_copy = dict(self._legacy_tracked)
            active_keys = set(self._running_tasks.keys()) | set(self._queued_tasks.keys())

        running_raw.sort(key=lambda x: (0 if x.get("lane") == "rapid" else 1, x.get("started_at", 0.0), x.get("name", "")))
        running_items: List[Dict[str, Any]] = []
        for item in running_raw:
            elapsed = max(0.0, now_wall - float(item.get("started_at") or now_wall))
            lane_tag = "秒传通道" if item.get("lane") == "rapid" else "直传通道"
            running_items.append({
                "state": "running",
                "name": item.get("name", ""),
                "size": item.get("size", ""),
                "stage": item.get("stage", "处理中"),
                "percent": round(float(item.get("percent") or 0.0), 1),
                "detail": f"[{lane_tag}] {item.get('stage', '处理中')} · 已耗时 {elapsed:.0f}s",
            })

        rapid_q = [x for x in queued_raw if x.get("lane", "rapid") == "rapid"]
        oss_q = [x for x in queued_raw if x.get("lane") == "oss"]
        rapid_q.sort(key=lambda x: (x.get("order", 0), x.get("queued_at", 0.0), x.get("name", "")))
        oss_q.sort(key=lambda x: (x.get("order", 0), x.get("queued_at", 0.0), x.get("name", "")))
        waiting_items: List[Dict[str, Any]] = []
        for idx, item in enumerate(rapid_q, 1):
            waiting_items.append({
                "state": "waiting",
                "name": item.get("name", ""),
                "size": item.get("size", ""),
                "stage": "秒传排队",
                "percent": 0.0,
                "detail": f"秒传通道第 {idx} 位 · 等待秒传线程",
            })
        for idx, item in enumerate(oss_q, 1):
            waiting_items.append({
                "state": "waiting",
                "name": item.get("name", ""),
                "size": item.get("size", ""),
                "stage": "直传排队",
                "percent": 0.0,
                "detail": f"直传通道第 {idx} 位 · 等待直传线程（不阻塞秒传）",
            })

        # Also inspect source_dir on disk for retry-waiting or newly arrived files not yet in pool
        root = Path(self._source_dir) if self._source_dir else None
        if root and root.is_dir():
            disk_pending: List[Tuple[float, Dict[str, Any]]] = []
            try:
                for dirpath, _, filenames in os.walk(root):
                    for fn in sorted(filenames):
                        if fn.startswith(".") or fn.lower().endswith(SKIP_SUFFIXES):
                            continue
                        fp = Path(dirpath) / fn
                        key = str(fp)
                        if key in active_keys:
                            continue
                        try:
                            st = fp.stat()
                        except OSError:
                            continue
                        if st.st_size <= 0:
                            continue
                        rstate = retry_copy.get(key)
                        if rstate and now_wall < rstate.get("next_try", 0):
                            remain = max(1, int(rstate["next_try"] - now_wall))
                            fails = int(rstate.get("fails", 1))
                            stage = "等待重试"
                            detail = f"第 {fails}/{self._fallback_after_failures} 次未命中 · {remain}s 后重试"
                            sort_key = float(rstate["next_try"])
                        else:
                            stage = "等待巡检"
                            detail = "已就绪 · 等待加入执行队列"
                            sort_key = float(st.st_mtime)
                        disk_pending.append((sort_key, {
                            "state": "waiting",
                            "name": fn,
                            "size": _fmt_size(st.st_size),
                            "stage": stage,
                            "percent": 0.0,
                            "detail": detail,
                        }))
            except OSError:
                pass
            disk_pending.sort(key=lambda x: x[0])
            waiting_items.extend(it for _, it in disk_pending)

        for lname, (sig, first_seen) in sorted(legacy_copy.items()):
            remain = max(0, int(30 - (now_mono - first_seen)))
            waiting_items.append({
                "state": "waiting",
                "name": lname,
                "size": _fmt_size(int(sig[0])),
                "stage": "清尾等待",
                "percent": 0.0,
                "detail": f"等待文件稳定 ({remain}s)",
            })

        return running_items + waiting_items, len(running_items), len(waiting_items)

    def api_status(
        self,
        q: str = "",
        status_filter: str = "all",
        history_page: int = 1,
        history_size: int = 10,
        queue_page: int = 1,
        queue_size: int = 5,
    ) -> Dict[str, Any]:
        # Queue pagination (default 5 per page)
        q_size = max(1, min(50, int(queue_size or 5)))
        all_queue, running_count, waiting_count = self._collect_queue_snapshot()
        q_total = len(all_queue)
        q_pages = max(1, math.ceil(q_total / q_size)) if q_total else 1
        q_page = max(1, min(q_pages, int(queue_page or 1)))
        q_start = (q_page - 1) * q_size
        queue_slice = all_queue[q_start:q_start + q_size]

        # History query + pagination (default 10 per page)
        h_size = max(1, min(100, int(history_size or 10)))
        history = self.get_data("history") or []
        all_history_total = len(history)
        kw = (q or "").strip().lower()
        sf = (status_filter or "all").strip().lower()

        filtered = []
        for item in history:
            if not isinstance(item, dict):
                continue
            name = str(item.get("name", ""))
            mode = str(item.get("mode", ""))
            st_txt = str(item.get("status", ""))
            tm = str(item.get("time", ""))
            if sf == "success" and not ("成功" in st_txt or "已移至" in st_txt):
                continue
            if sf == "fail" and ("成功" in st_txt or "已移至" in st_txt):
                continue
            if kw and kw not in f"{name} {mode} {st_txt} {tm}".lower():
                continue
            filtered.append(item)

        h_total = len(filtered)
        h_pages = max(1, math.ceil(h_total / h_size)) if h_total else 1
        h_page = max(1, min(h_pages, int(history_page or 1)))
        h_start = (h_page - 1) * h_size
        history_slice = filtered[h_start:h_start + h_size]

        return {
            "enabled": self._enabled,
            "running_count": running_count,
            "waiting_count": waiting_count,
            "queue_total": q_total,
            "queue_page": q_page,
            "queue_size": q_size,
            "queue_pages": q_pages,
            "queue_items": queue_slice,
            "history_all_total": all_history_total,
            "history_total": h_total,
            "history_page": h_page,
            "history_size": h_size,
            "history_pages": h_pages,
            "history_items": history_slice,
        }

    def api_trigger_scan(self) -> Dict[str, Any]:
        threading.Thread(target=self.scan_and_relay, kwargs={"force_now": True}, daemon=True).start()
        return {"success": True, "message": "已触发秒传巡检"}

    @eventmanager.register(EventType.TransferComplete)
    def on_transfer_complete(self, event: Event):
        if not self._enabled:
            return
        threading.Thread(target=self.scan_and_relay, kwargs={"force_now": False}, daemon=True).start()

    def _get_client_and_pid(self):
        if not self._cookies_115:
            return None, 0
        with self._state_lock:
            if self._client is None or self._client_cookie != self._cookies_115:
                from p115client import P115Client
                self._client = P115Client(self._cookies_115)
                self._client_cookie = self._cookies_115
                self._cached_pid = None
            if self._cached_pid is None or self._cached_pid_dir != self._dest_115_dir:
                resp = self._client.fs_dir_getid(self._dest_115_dir)
                cid = int((resp or {}).get("id") or 0)
                if cid <= 0:
                    raise RuntimeError(f"无法获取 115 目录 CID ({self._dest_115_dir}): {resp}")
                self._cached_pid = cid
                self._cached_pid_dir = self._dest_115_dir
            return self._client, self._cached_pid

    def _compute_sha1(self, fp: Path, on_progress: Optional[Callable[[int, int], None]] = None) -> Tuple[str, int]:
        st = fp.stat()
        key = (st.st_ino, st.st_size, st.st_mtime_ns)
        with self._state_lock:
            cached = self._sha1_cache.get(key)
        if cached:
            if on_progress:
                on_progress(st.st_size, max(1, st.st_size))
            return cached, st.st_size

        h = hashlib.sha1()
        done = 0
        total = max(1, st.st_size)
        last_cb = 0.0
        with open(fp, "rb") as f:
            while chunk := f.read(4 * 1024 * 1024):
                h.update(chunk)
                done += len(chunk)
                if on_progress:
                    now = time.monotonic()
                    if now - last_cb >= 0.2 or done >= total:
                        last_cb = now
                        on_progress(done, total)
        digest = h.hexdigest().upper()
        with self._state_lock:
            if len(self._sha1_cache) > 500:
                self._sha1_cache.clear()
            self._sha1_cache[key] = digest
        return digest, st.st_size

    def _record_history(self, name: str, size_bytes: int, mode: str, status: str):
        with self._state_lock:
            history = self.get_data("history") or []
            history.insert(0, {
                "time": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                "name": name,
                "size": _fmt_size(size_bytes),
                "mode": mode,
                "status": status,
            })
            self.save_data("history", history[:HISTORY_LIMIT])

    def _cleanup_link(self, fp: Path, root: Path):
        if not self._delete_on_success:
            return
        try:
            fp.unlink(missing_ok=True)
        except OSError as e:
            logger.warning(f"【115秒传接力】清理硬链接失败 {fp}: {e}")
        cur = fp.parent
        while cur != root and root in cur.parents:
            try:
                cur.rmdir()
                cur = cur.parent
            except OSError:
                break

    def _copy_with_progress(self, src: Path, dst: Path, total_bytes: int, key: str):
        copied = 0
        total = max(1, total_bytes)
        last_cb = 0.0
        with open(src, "rb") as rf, open(dst, "wb") as wf:
            while chunk := rf.read(4 * 1024 * 1024):
                wf.write(chunk)
                copied += len(chunk)
                now = time.monotonic()
                if now - last_cb >= 0.25 or copied >= total:
                    last_cb = now
                    pct = min(99.5, (copied / total) * 100.0)
                    self._update_running(key, stage="CD2 兜底", percent=pct, done_bytes=copied, total_bytes=total)
        try:
            shutil.copystat(src, dst)
        except OSError:
            pass

    def _process_rapid_file(self, fp: Path, root: Path, force_now: bool = False):
        """快车道：仅执行 SHA1 与 115 秒传校验；达兜底阈值后立即移交 OSS 独立线程池，不阻塞新文件秒传。"""
        key = str(fp)
        handed_to_oss = False
        try:
            if not fp.is_file():
                return
            st = fp.stat()
            if st.st_size <= 0:
                return

            now = time.time()
            with self._state_lock:
                rstate = self._retry_state.get(key)
            if rstate and not force_now and now < rstate.get("next_try", 0):
                return

            with self._state_lock:
                self._queued_tasks.pop(key, None)
                self._running_tasks[key] = {
                    "key": key,
                    "lane": "rapid",
                    "name": fp.name,
                    "size_bytes": st.st_size,
                    "size": _fmt_size(st.st_size),
                    "stage": "连接 115",
                    "percent": 0.0,
                    "done_bytes": 0,
                    "total_bytes": st.st_size,
                    "started_at": time.time(),
                    "updated_at": time.time(),
                }

            client, pid = self._get_client_and_pid()
            if not client or not pid:
                logger.warning("【115秒传接力】未配置 115 Cookie，跳过秒传")
                return

            t0 = time.time()
            self._update_running(key, stage="计算 SHA1", percent=0.0)

            def on_sha1_progress(done: int, total: int):
                pct = min(92.0, (done / max(1, total)) * 92.0)
                self._update_running(key, stage="计算 SHA1", percent=pct, done_bytes=done, total_bytes=total)

            sha1, fsize = self._compute_sha1(fp, on_progress=on_sha1_progress)
            t_sha = time.time() - t0

            self._update_running(key, stage="秒传校验", percent=95.0)

            def read_range(sign_check: str) -> str:
                start, end = map(int, sign_check.split("-"))
                with open(fp, "rb") as f:
                    f.seek(start)
                    data = f.read(end - start + 1)
                return hashlib.sha1(data).hexdigest().upper()

            t1 = time.time()
            resp = client.upload_file_init(
                filename=fp.name,
                filesha1=sha1,
                filesize=fsize,
                read_range_bytes_or_hash=read_range,
                pid=pid,
            )
            t_api = time.time() - t1

            status_val = resp.get("status")
            is_reuse = bool(resp.get("reuse")) or status_val == 2

            if is_reuse:
                self._update_running(key, stage="秒传完成", percent=100.0)
                logger.info(
                    f"【115秒传接力】秒传成功: {fp.name} ({fsize/1024/1024:.1f} MB, SHA1 {t_sha:.1f}s + 接口 {t_api:.2f}s)"
                )
                self._cleanup_link(fp, root)
                with self._state_lock:
                    self._retry_state.pop(key, None)
                self._record_history(fp.name, fsize, "115秒传", f"成功 ({t_sha + t_api:.1f}s)")
                if self._notify:
                    self.post_message(
                        mtype=NotificationType.Plugin,
                        title="115 秒传成功",
                        text=f"文件：{fp.name}\n大小：{fsize/1024/1024:.1f} MB\n目标：{self._dest_115_dir}\n耗时：{t_sha + t_api:.1f}s",
                    )
                return

            fails = (rstate.get("fails", 0) if rstate else 0) + 1
            if fails <= self._fallback_after_failures and not (force_now and self._fallback_after_failures == 0):
                next_try = time.time() + self._retry_interval
                with self._state_lock:
                    self._retry_state[key] = {"fails": fails, "next_try": next_try}
                logger.info(
                    f"【115秒传接力】秒传未命中 ({fails}/{self._fallback_after_failures})，{self._retry_interval}s 后重试: {fp.name}"
                )
                return

            # 移交独立 OSS 直传线程池，立刻释放秒传快车道线程
            _, oss_pool = self._ensure_pools()
            with self._state_lock:
                self._running_tasks.pop(key, None)
                CD2ArchiveRelay._order_seq += 1
                self._queued_tasks[key] = {
                    "key": key,
                    "lane": "oss",
                    "name": fp.name,
                    "size_bytes": fsize,
                    "size": _fmt_size(fsize),
                    "queued_at": time.time(),
                    "order": CD2ArchiveRelay._order_seq,
                }
            oss_pool.submit(self._process_oss_file, fp, root, sha1, fsize, fails)
            handed_to_oss = True
            logger.info(f"【115秒传接力】连续 {fails} 次未命中秒传，已移交独立 OSS 直传通道: {fp.name}")

        except Exception as e:
            logger.error(f"【115秒传接力】处理 {fp.name} 出错: {e}")
            with self._state_lock:
                rstate = self._retry_state.get(key) or {"fails": 0}
                self._retry_state[key] = {"fails": rstate["fails"] + 1, "next_try": time.time() + self._retry_interval}
        finally:
            if not handed_to_oss:
                with self._state_lock:
                    self._running_tasks.pop(key, None)
                    self._queued_tasks.pop(key, None)
                    self._in_progress.discard(key)

    def _process_oss_file(self, fp: Path, root: Path, sha1: str, fsize: int, fails: int):
        """慢车道：独立线程池执行 OSS 直传或 CD2 兜底，完全不阻塞秒传快车道。"""
        key = str(fp)
        try:
            if not fp.is_file():
                return
            with self._state_lock:
                self._queued_tasks.pop(key, None)
                self._running_tasks[key] = {
                    "key": key,
                    "lane": "oss",
                    "name": fp.name,
                    "size_bytes": fsize,
                    "size": _fmt_size(fsize),
                    "stage": "OSS 直传",
                    "percent": 0.0,
                    "done_bytes": 0,
                    "total_bytes": fsize,
                    "started_at": time.time(),
                    "updated_at": time.time(),
                }

            client, pid = self._get_client_and_pid()
            if not client or not pid:
                logger.warning("【115秒传接力】未配置 115 Cookie，跳过 OSS 直传")
                return

            logger.info(f"【115秒传接力】[直传通道] 开始 OSS 直传兜底: {fp.name}")
            t_up0 = time.time()
            uploaded_ok = False
            mode_used = "OSS直传"

            def on_oss_progress(done: int, total: int):
                pct = min(99.5, (done / max(1, total)) * 100.0)
                self._update_running(key, stage="OSS 直传", percent=pct, done_bytes=done, total_bytes=total)

            try:
                with _ProgressFileReader(fp, fsize, on_oss_progress) as pf:
                    up_resp = client.upload_file(
                        file=pf,
                        pid=pid,
                        filename=fp.name,
                        filesha1=sha1,
                        filesize=fsize,
                    )
                if up_resp and (up_resp.get("state") or up_resp.get("status") in (1, 2) or up_resp.get("data")):
                    uploaded_ok = True
            except Exception as oss_err:
                logger.warning(f"【115秒传接力】OSS 直传异常，改走 CD2 兜底 ({fp.name}): {oss_err}")

            if not uploaded_ok and self._fallback_cd2_dir:
                cd2_dst_dir = Path(self._fallback_cd2_dir)
                try:
                    if cd2_dst_dir.is_dir():
                        mode_used = "CD2兜底"
                        self._update_running(key, stage="CD2 兜底", percent=0.0, done_bytes=0, total_bytes=fsize)
                        tmp_dst = cd2_dst_dir / f".{fp.name}.uploading"
                        final_dst = cd2_dst_dir / fp.name
                        self._copy_with_progress(fp, tmp_dst, fsize, key)
                        os.replace(tmp_dst, final_dst)
                        uploaded_ok = True
                except OSError as cd2_err:
                    logger.warning(f"【115秒传接力】CD2 兜底异常 ({fp.name}): {cd2_err}")

            if uploaded_ok:
                self._update_running(key, stage=f"{mode_used}完成", percent=100.0)
                dt = time.time() - t_up0
                logger.info(f"【115秒传接力】{mode_used}成功: {fp.name} ({fsize/1024/1024:.1f} MB, 耗时 {dt:.1f}s)")
                self._cleanup_link(fp, root)
                with self._state_lock:
                    self._retry_state.pop(key, None)
                self._record_history(fp.name, fsize, mode_used, f"成功 ({dt:.1f}s)")
                if self._notify:
                    self.post_message(
                        mtype=NotificationType.Plugin,
                        title=f"115 {mode_used}完成",
                        text=f"文件：{fp.name}\n大小：{fsize/1024/1024:.1f} MB\n目标：{self._dest_115_dir}\n耗时：{dt:.1f}s",
                    )
            else:
                with self._state_lock:
                    self._retry_state[key] = {"fails": fails, "next_try": time.time() + self._retry_interval}
                self._record_history(fp.name, fsize, "兜底失败", "稍后重试")

        except Exception as e:
            logger.error(f"【115秒传接力】[直传通道] 处理 {fp.name} 出错: {e}")
            with self._state_lock:
                self._retry_state[key] = {"fails": fails + 1, "next_try": time.time() + self._retry_interval}
        finally:
            with self._state_lock:
                self._running_tasks.pop(key, None)
                self._queued_tasks.pop(key, None)
                self._in_progress.discard(key)

    def _sweep_legacy_cd2_staging(self):
        if not self._legacy_cd2_src or not self._fallback_cd2_dir:
            return
        src_dir = Path(self._legacy_cd2_src)
        dst_dir = Path(self._fallback_cd2_dir)
        try:
            if not src_dir.is_dir() or not dst_dir.is_dir():
                return
            entries = sorted(src_dir.iterdir(), key=lambda x: x.name)
        except OSError as e:
            logger.warning(f"【115秒传接力】旧中转目录暂不可访问，跳过本轮清尾: {e}")
            return
        now = time.monotonic()
        seen = set()
        for entry in entries:
            name = entry.name
            if name.startswith(".") or name.lower().endswith(SKIP_SUFFIXES):
                continue
            seen.add(name)
            try:
                if not entry.is_file():
                    continue
                st = entry.stat()
                sig = (st.st_size, st.st_mtime_ns, 1)
            except OSError:
                continue
            if sig[0] <= 0:
                continue
            prev = self._legacy_tracked.get(name)
            if prev is None or prev[0] != sig:
                self._legacy_tracked[name] = (sig, now)
                continue
            if now - prev[1] < 30:
                continue
            dst = dst_dir / name
            try:
                if dst.exists() and dst.is_file():
                    dst.unlink()
                os.rename(entry, dst)
                logger.info(f"【115秒传接力】旧中转清尾秒移: {name}")
                self._legacy_tracked.pop(name, None)
                self._record_history(name, sig[0], "CD2清尾", "已移至归档")
            except OSError as e:
                logger.warning(f"【115秒传接力】旧中转清尾失败 {name}: {e}")
        for gone in list(self._legacy_tracked.keys()):
            if gone not in seen:
                self._legacy_tracked.pop(gone, None)

    def scan_and_relay(self, force_now: bool = False):
        if not self._enabled and not force_now:
            return
        if not self._scan_lock.acquire(blocking=False):
            return
        try:
            self._sweep_legacy_cd2_staging()

            root = Path(self._source_dir)
            if not root.is_dir():
                return

            candidates: List[Tuple[int, str, Path]] = []
            for dirpath, _, filenames in os.walk(root):
                for fn in sorted(filenames):
                    if fn.startswith(".") or fn.lower().endswith(SKIP_SUFFIXES):
                        continue
                    fp = Path(dirpath) / fn
                    key = str(fp)
                    try:
                        st = fp.stat()
                        if st.st_size <= 0:
                            continue
                    except OSError:
                        continue
                    with self._state_lock:
                        if key in self._in_progress:
                            continue
                        rstate = self._retry_state.get(key)
                        if rstate and not force_now and time.time() < rstate.get("next_try", 0):
                            continue
                        fails_so_far = int(rstate.get("fails", 0)) if rstate else 0
                        self._in_progress.add(key)
                        CD2ArchiveRelay._order_seq += 1
                        self._queued_tasks[key] = {
                            "key": key,
                            "lane": "rapid",
                            "name": fn,
                            "size_bytes": st.st_size,
                            "size": _fmt_size(st.st_size),
                            "queued_at": time.time(),
                            "order": CD2ArchiveRelay._order_seq,
                        }
                    candidates.append((fails_so_far, fn, fp))

            if not candidates:
                return

            # 新文件（fails=0）优先插队进入秒传快车道，避免被多轮未命中的文件拖后
            candidates.sort(key=lambda x: (x[0], x[1]))
            rapid_pool, _ = self._ensure_pools()
            for _, _, fp in candidates:
                rapid_pool.submit(self._process_rapid_file, fp, root, force_now)
        finally:
            self._scan_lock.release()

    def stop_service(self):
        with self._state_lock:
            rp, op = CD2ArchiveRelay._rapid_pool, CD2ArchiveRelay._oss_pool
            CD2ArchiveRelay._rapid_pool = None
            CD2ArchiveRelay._oss_pool = None
            self._legacy_tracked.clear()
            self._running_tasks.clear()
            self._queued_tasks.clear()
            self._in_progress.clear()
        for pool in (rp, op):
            if pool is not None:
                try:
                    pool.shutdown(wait=False, cancel_futures=True)
                except Exception:
                    pass
