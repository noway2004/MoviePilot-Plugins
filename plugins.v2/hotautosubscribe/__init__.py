import json
import re
import threading
import time
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional, Tuple
from urllib.parse import urlencode
from urllib.request import ProxyHandler, Request, build_opener

from apscheduler.triggers.cron import CronTrigger
from fastapi import Body, Query

from app.chain.media import MediaChain
from app.chain.subscribe import SubscribeChain
from app.core.config import settings
from app.core.metainfo import MetaInfo
from app.db.mediaserver_oper import MediaServerOper
from app.db.subscribe_oper import SubscribeOper
from app.log import logger
from app.plugins import _PluginBase
from app.schemas.types import MediaType, NotificationType


GROUPS: List[Dict[str, Any]] = [
    {
        "key": "douban",
        "title": "豆瓣榜单",
        "desc": "豆瓣实时热门电影、电视剧、综艺、美剧与韩剧",
        "color": "#00B51D",
        "sources": [
            {"key": "douban_movie_hot", "title": "热门电影", "full_title": "豆瓣·热门电影", "kind": "douban", "col": "movie_hot_gaia", "mtype": "movie"},
            {"key": "douban_tv_hot", "title": "热门电视剧", "full_title": "豆瓣·热门电视剧", "kind": "douban", "col": "tv_hot", "mtype": "tv"},
            {"key": "douban_variety", "title": "热门综艺", "full_title": "豆瓣·热门综艺", "kind": "douban", "col": "tv_variety_show", "mtype": "tv"},
            {"key": "douban_us", "title": "近期热门美剧", "full_title": "豆瓣·近期热门美剧", "kind": "douban", "col": "tv_american", "mtype": "tv"},
            {"key": "douban_kr", "title": "近期热门韩剧", "full_title": "豆瓣·近期热门韩剧", "kind": "douban", "col": "tv_korean", "mtype": "tv"},
        ],
    },
    {
        "key": "tencent",
        "title": "腾讯视频",
        "desc": "腾讯视频热播电视剧与国产动漫",
        "color": "#FF6A00",
        "sources": [
            {"key": "tencent_tv", "title": "热播电视剧", "full_title": "腾讯视频·热播电视剧", "kind": "tmdb_net", "net": "2007", "is_anime": False, "mtype": "tv"},
            {"key": "tencent_anime", "title": "热播动漫", "full_title": "腾讯视频·热播动漫", "kind": "tmdb_net", "net": "2007", "is_anime": True, "mtype": "tv"},
        ],
    },
    {
        "key": "youku",
        "title": "优酷视频",
        "desc": "优酷热播电视剧与动漫",
        "color": "#0B84FF",
        "sources": [
            {"key": "youku_tv", "title": "热播电视剧", "full_title": "优酷·热播电视剧", "kind": "tmdb_net", "net": "1419", "is_anime": False, "mtype": "tv"},
            {"key": "youku_anime", "title": "热播动漫", "full_title": "优酷·热播动漫", "kind": "tmdb_net", "net": "1419", "is_anime": True, "mtype": "tv"},
        ],
    },
    {
        "key": "iqiyi",
        "title": "爱奇艺",
        "desc": "爱奇艺官方实时热度榜（电视剧与动漫）",
        "color": "#00BE06",
        "sources": [
            {"key": "iqiyi_tv", "title": "热播电视剧", "full_title": "爱奇艺·热播电视剧", "kind": "iqiyi", "cid": "2", "net": "1330", "is_anime": False, "mtype": "tv"},
            {"key": "iqiyi_anime", "title": "热播动漫", "full_title": "爱奇艺·热播动漫", "kind": "iqiyi", "cid": "4", "net": "1330", "is_anime": True, "mtype": "tv"},
        ],
    },
    {
        "key": "mango",
        "title": "芒果TV",
        "desc": "芒果TV热播剧集与动漫",
        "color": "#F59E0B",
        "sources": [
            {"key": "mango_tv", "title": "热播电视剧", "full_title": "芒果TV·热播电视剧", "kind": "tmdb_net", "net": "1631", "is_anime": False, "mtype": "tv"},
            {"key": "mango_anime", "title": "热播动漫", "full_title": "芒果TV·热播动漫", "kind": "tmdb_net", "net": "1631", "is_anime": True, "mtype": "tv"},
        ],
    },
    {
        "key": "anime",
        "title": "日番 & BangumiTV",
        "desc": "TMDB 日本热门新番、BangumiTV 当季放送日历与近期热度榜",
        "color": "#EC4899",
        "sources": [
            {"key": "jp_anime_hot", "title": "TMDB 日番热门", "full_title": "日番热门", "kind": "jp_anime", "mtype": "tv"},
            {"key": "bangumi_calendar", "title": "BangumiTV 当季新番", "full_title": "BangumiTV·当季热播新番", "kind": "bangumi_calendar", "mtype": "tv"},
            {"key": "bangumi_hot", "title": "BangumiTV 近期热度", "full_title": "BangumiTV·近期热度榜", "kind": "bangumi_hot", "mtype": "tv"},
        ],
    },
]

GROUP_MAP: Dict[str, Dict[str, Any]] = {g["key"]: g for g in GROUPS}
SOURCES: List[Dict[str, Any]] = []
SOURCE_TO_GROUP: Dict[str, str] = {}
for _g in GROUPS:
    for _s in _g["sources"]:
        _item = dict(_s)
        _item["group"] = _g["key"]
        _item["group_title"] = _g["title"]
        SOURCES.append(_item)
        SOURCE_TO_GROUP[_s["key"]] = _g["key"]

SOURCE_MAP = {s["key"]: s for s in SOURCES}
ALL_SOURCE_KEYS = [s["key"] for s in SOURCES]

HDR_DOUBAN = {
    "User-Agent": "Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Mobile/15E148 MicroMessenger/8.0.42",
    "Referer": "https://servicewechat.com/wx2f9b06c1de1ccfca/91/page-frame.html",
    "Accept": "application/json",
}
HDR_WEB = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/131.0.0.0 Safari/537.36",
    "Accept": "application/json",
}
HDR_BGM = {
    "User-Agent": "MoviePilot-HotAutoSubscribe/2.0 (https://github.com/jxxghp/MoviePilot)",
    "Accept": "application/json",
    "Content-Type": "application/json",
}

CJK_RE = re.compile(r"[\u4e00-\u9fff]")
NON_ZH_SCRIPT_RE = re.compile(r"[\u3040-\u30ff\uac00-\ud7af]")
DUP_VARIANT_RE = re.compile(r"[（(]\s*(?:分季版|合集版|剧集组|总集篇)\s*[）)]")
YEAR_RE = re.compile(r"(19\d{2}|20\d{2})")
CN_NUM = {"一": 1, "二": 2, "三": 3, "四": 4, "五": 5, "六": 6, "七": 7, "八": 8, "九": 9, "十": 10}
SEASON_RE = re.compile(
    r"(?:第\s*([0-9]+|[一二三四五六七八九十]+)\s*[季期]|\bSeason\s*([1-9]\d?)\b|\bS0?([1-9]\d?)\b)",
    re.IGNORECASE,
)


def _is_chinese_title(name: str) -> bool:
    if not name:
        return False
    return bool(CJK_RE.search(name)) and not bool(NON_ZH_SCRIPT_RE.search(name))


def _parse_cn_or_int(val: str) -> Optional[int]:
    if not val:
        return None
    if val.isdigit():
        return int(val)
    if val in CN_NUM:
        return CN_NUM[val]
    if val.startswith("十") and len(val) == 2 and val[1] in CN_NUM:
        return 10 + CN_NUM[val[1]]
    return None


def _extract_season(title: str) -> Optional[int]:
    if not title:
        return None
    m = SEASON_RE.search(title)
    if not m:
        return None
    raw = m.group(1) or m.group(2) or m.group(3)
    return _parse_cn_or_int(raw)


def _extract_year(text: str) -> Optional[int]:
    if not text:
        return None
    m = YEAR_RE.search(str(text))
    return int(m.group(1)) if m else None


def _to_int(val: Any, default: int = 0) -> int:
    try:
        if val is None or str(val).strip() == "":
            return default
        return int(float(str(val).strip()))
    except Exception:
        return default


def _to_float(val: Any, default: float = 0.0) -> float:
    try:
        if val is None or str(val).strip() == "":
            return default
        return float(str(val).strip())
    except Exception:
        return default


def _normalize_poster(poster: Optional[str]) -> str:
    if not poster:
        return ""
    p = str(poster).strip()
    if p.startswith("//"):
        return "https:" + p
    if p.startswith("/"):
        return f"https://image.tmdb.org/t/p/w342{p}"
    return p


def _build_default_group_configs(enabled_sources: Optional[List[str]] = None) -> Dict[str, Dict[str, Any]]:
    active_set = set(enabled_sources) if enabled_sources is not None else set(ALL_SOURCE_KEYS)
    cfgs: Dict[str, Dict[str, Any]] = {}
    for g in GROUPS:
        g_sources = [s["key"] for s in g["sources"] if s["key"] in active_set]
        cfgs[g["key"]] = {
            "enabled": len(g_sources) > 0,
            "sources": g_sources if g_sources else [s["key"] for s in g["sources"]],
            "limit": "",
            "min_year": "",
            "max_year": "",
            "min_vote": "",
            "allow_unrated": None,
            "exclude_keywords": "",
        }
    return cfgs


class HotAutoSubscribe(_PluginBase):
    plugin_name = "热播自动订阅"
    plugin_desc = "汇聚豆瓣、腾讯/优酷/爱奇艺/芒果热播剧集与动漫、日番与 BangumiTV 热度榜，支持分平台独立筛选与海报式订阅历史管理。"
    plugin_icon = "rss.png"
    plugin_version = "2.1.0"
    plugin_author = "noway2004"
    author_url = "https://github.com/noway2004"
    plugin_config_prefix = "hotautosubscribe_"
    plugin_order = 25
    auth_level = 1

    _enabled: bool = False
    _notify: bool = True
    _onlyonce: bool = False
    _dry_run: bool = False
    _allow_emby_exists: bool = False
    _cron: str = "30 8 * * *"
    _sources: List[str] = list(ALL_SOURCE_KEYS)
    _limit_per_source: int = 15
    _min_year: int = 2025
    _max_year: int = 0
    _min_vote: float = 0.0
    _allow_unrated: bool = True
    _exclude_keywords: str = "先导片,幕后,花絮,演唱会,晚会"
    _username: str = "热播自动订阅"
    _recent_days: int = 120
    _clear_history: bool = False
    _group_configs: Dict[str, Dict[str, Any]] = {}

    _run_lock = threading.Lock()
    _running_group: Optional[str] = None

    def _default_config(self) -> Dict[str, Any]:
        return {
            "enabled": False,
            "notify": True,
            "onlyonce": False,
            "dry_run": False,
            "allow_emby_exists": False,
            "cron": "30 8 * * *",
            "sources": list(ALL_SOURCE_KEYS),
            "limit_per_source": 15,
            "min_year": 2025,
            "max_year": "",
            "min_vote": "",
            "allow_unrated": True,
            "exclude_keywords": "先导片,幕后,花絮,演唱会,晚会",
            "username": "热播自动订阅",
            "recent_days": 120,
            "clear_history": False,
            "group_configs": _build_default_group_configs(),
        }

    def _serialize_config(self) -> Dict[str, Any]:
        return {
            "enabled": self._enabled,
            "notify": self._notify,
            "onlyonce": False,
            "dry_run": self._dry_run,
            "allow_emby_exists": self._allow_emby_exists,
            "cron": self._cron,
            "sources": list(self._sources),
            "limit_per_source": self._limit_per_source,
            "min_year": self._min_year if self._min_year else "",
            "max_year": self._max_year if self._max_year else "",
            "min_vote": self._min_vote if self._min_vote else "",
            "allow_unrated": self._allow_unrated,
            "exclude_keywords": self._exclude_keywords,
            "username": self._username,
            "recent_days": self._recent_days,
            "clear_history": False,
            "group_configs": self._group_configs,
        }

    def _normalize_group_configs(self, raw_gc: Any, flat_sources: List[str]) -> Dict[str, Dict[str, Any]]:
        defaults = _build_default_group_configs(flat_sources)
        if not isinstance(raw_gc, dict) or not raw_gc:
            return defaults
        out: Dict[str, Dict[str, Any]] = {}
        for g in GROUPS:
            gkey = g["key"]
            valid_keys = [s["key"] for s in g["sources"]]
            inc = raw_gc.get(gkey)
            if not isinstance(inc, dict):
                out[gkey] = defaults[gkey]
                continue
            sub_srcs = inc.get("sources")
            if isinstance(sub_srcs, list):
                clean_srcs = [k for k in sub_srcs if k in valid_keys]
            else:
                clean_srcs = defaults[gkey]["sources"]
            au = inc.get("allow_unrated")
            if au not in (True, False, None):
                au = None
            out[gkey] = {
                "enabled": bool(inc.get("enabled", defaults[gkey]["enabled"])),
                "sources": clean_srcs,
                "limit": "" if inc.get("limit") in (None, "") else max(1, min(50, _to_int(inc.get("limit"), 15))),
                "min_year": "" if inc.get("min_year") in (None, "") else _to_int(inc.get("min_year"), 0),
                "max_year": "" if inc.get("max_year") in (None, "") else _to_int(inc.get("max_year"), 0),
                "min_vote": "" if inc.get("min_vote") in (None, "") else round(_to_float(inc.get("min_vote"), 0.0), 1),
                "allow_unrated": au,
                "exclude_keywords": str(inc.get("exclude_keywords") or "").strip(),
            }
        return out

    def init_plugin(self, config: dict = None):
        if config:
            self._enabled = bool(config.get("enabled", False))
            self._notify = bool(config.get("notify", True))
            self._onlyonce = bool(config.get("onlyonce", False))
            self._dry_run = bool(config.get("dry_run", False))
            self._allow_emby_exists = bool(config.get("allow_emby_exists", False))
            self._cron = (config.get("cron") or "30 8 * * *").strip()

            raw_sources = config.get("sources")
            if isinstance(raw_sources, list) and raw_sources:
                flat_sources = [k for k in raw_sources if k in SOURCE_MAP]
            else:
                flat_sources = list(ALL_SOURCE_KEYS)

            self._limit_per_source = max(1, min(50, _to_int(config.get("limit_per_source"), 15)))
            self._min_year = _to_int(config.get("min_year"), 2025)
            self._max_year = _to_int(config.get("max_year"), 0)
            self._min_vote = _to_float(config.get("min_vote"), 0.0)
            self._allow_unrated = bool(config.get("allow_unrated", True))
            self._exclude_keywords = str(config.get("exclude_keywords") or "").strip()
            self._username = (config.get("username") or "热播自动订阅").strip()
            self._recent_days = max(30, min(730, _to_int(config.get("recent_days"), 120)))
            self._clear_history = bool(config.get("clear_history", False))

            self._group_configs = self._normalize_group_configs(config.get("group_configs"), flat_sources)
            # Keep flat _sources synchronized with group_configs
            synced: List[str] = []
            for g in GROUPS:
                gc = self._group_configs.get(g["key"]) or {}
                if gc.get("enabled"):
                    for sk in gc.get("sources") or []:
                        if sk in SOURCE_MAP:
                            synced.append(sk)
            self._sources = synced
        else:
            self._group_configs = _build_default_group_configs()

        need_save = False
        if self._clear_history:
            self.save_data("history", [])
            self.save_data("last_summary", {})
            self._clear_history = False
            need_save = True

        if self._onlyonce:
            self._onlyonce = False
            need_save = True
            self._spawn_run_async(group_key=None, dry_run_override=None)

        if need_save:
            self.update_config(self._serialize_config())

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
            {"path": "/config", "endpoint": self.api_get_config, "methods": ["GET"], "auth": "bear", "summary": "读取热播自动订阅配置与分组元信息"},
            {"path": "/config", "endpoint": self.api_save_config, "methods": ["POST"], "auth": "bear", "summary": "保存热播自动订阅配置"},
            {"path": "/history", "endpoint": self.api_get_history, "methods": ["GET"], "auth": "bear", "summary": "分页查询订阅历史与统计计数"},
            {"path": "/history/delete", "endpoint": self.api_delete_history, "methods": ["POST"], "auth": "bear", "summary": "删除单条或批量历史记录"},
            {"path": "/history/subscribe", "endpoint": self.api_subscribe_item, "methods": ["POST"], "auth": "bear", "summary": "从历史卡片手动添加订阅"},
            {"path": "/run", "endpoint": self.api_run_now, "methods": ["POST"], "auth": "bear", "summary": "立即运行全部或指定平台分组"},
            {"path": "/subscribes", "endpoint": self.api_get_subscribes, "methods": ["GET"], "auth": "bear", "summary": "查看本插件管理的活跃订阅与屏蔽名单"},
            {"path": "/subscribes/delete", "endpoint": self.api_delete_subscribe, "methods": ["POST"], "auth": "bear", "summary": "删除一条活跃订阅"},
            {"path": "/blocklist", "endpoint": self.api_update_blocklist, "methods": ["POST"], "auth": "bear", "summary": "添加或移除永久屏蔽片名/TMDB"},
        ]

    def get_service(self) -> List[Dict[str, Any]]:
        if self._enabled and self._cron:
            try:
                return [
                    {
                        "id": "HotAutoSubscribe",
                        "name": "热播榜单自动订阅",
                        "trigger": CronTrigger.from_crontab(self._cron),
                        "func": self.run_once,
                        "kwargs": {},
                    }
                ]
            except Exception as err:
                logger.error(f"【热播自动订阅】Cron 表达式无效({self._cron})：{err}")
        return []

    def get_form(self) -> Tuple[Optional[List[dict]], Dict[str, Any]]:
        return None, self._default_config()

    def get_page(self) -> Optional[List[dict]]:
        return None

    # ---------- Helpers for History, Counts & Blocklist ----------

    def _get_history_list(self) -> List[Dict[str, Any]]:
        raw = self.get_data("history")
        return raw if isinstance(raw, list) else []

    def _get_blocklist(self) -> List[Dict[str, Any]]:
        raw = self.get_data("blocklist")
        return raw if isinstance(raw, list) else []

    def _compute_counts(self, history: List[Dict[str, Any]]) -> Dict[str, int]:
        counts = {
            "all": len(history),
            "subscribed": 0,
            "emby_exists": 0,
            "sub_exists": 0,
            "filtered": 0,
            "unrecognized": 0,
            "dry_run": 0,
            "failed": 0,
        }
        for it in history:
            st = it.get("status", "")
            if st in counts:
                counts[st] += 1
        return counts

    def _is_blocked(self, title: str, tmdb_id: Optional[int]) -> bool:
        bl = self._get_blocklist()
        if not bl:
            return False
        t_low = (title or "").strip().lower()
        tid_str = str(tmdb_id) if tmdb_id else ""
        for entry in bl:
            if tid_str and str(entry.get("tmdb_id") or "") == tid_str:
                return True
            et = str(entry.get("title") or "").strip().lower()
            if et and et == t_low:
                return True
        return False

    # ---------- Plugin REST API Endpoints ----------

    def api_get_config(self) -> Dict[str, Any]:
        history = self._get_history_list()
        counts = self._compute_counts(history)
        enabled_groups = sum(1 for g in GROUPS if (self._group_configs.get(g["key"]) or {}).get("enabled"))
        groups_meta = [
            {
                "key": g["key"],
                "title": g["title"],
                "desc": g["desc"],
                "color": g["color"],
                "sources": [{"key": s["key"], "title": s["title"], "full_title": s["full_title"], "mtype": s["mtype"]} for s in g["sources"]],
            }
            for g in GROUPS
        ]
        return {
            "config": self._serialize_config(),
            "groups": groups_meta,
            "overview": {
                "enabled_groups": enabled_groups,
                "total_groups": len(GROUPS),
                "enabled_sources": len(self._sources),
                "total_sources": len(ALL_SOURCE_KEYS),
                "running": self._run_lock.locked(),
                "running_group": self._running_group,
                "last_summary": self.get_data("last_summary") or {},
                "counts": counts,
            },
            "version": self.plugin_version,
        }

    def api_save_config(self, payload: Dict[str, Any] = Body(...)) -> Dict[str, Any]:
        if not isinstance(payload, dict):
            return {"success": False, "message": "无效配置载荷"}
        merged = self._serialize_config()
        merged.update(payload)
        self.init_plugin(merged)
        self.update_config(self._serialize_config())
        try:
            from app.scheduler import Scheduler
            Scheduler().update_plugin_job("HotAutoSubscribe")
        except Exception as exc:
            logger.warning(f"【热播自动订阅】刷新定时任务失败（不影响配置保存）：{exc}")
        return {"success": True, "config": self._serialize_config(), "message": "配置已保存"}

    def api_get_history(
        self,
        status: str = Query("all"),
        group: str = Query("all"),
        keyword: str = Query(""),
        page: int = Query(1),
        page_size: int = Query(12),
    ) -> Dict[str, Any]:
        history = self._get_history_list()
        counts = self._compute_counts(history)
        kw = (keyword or "").strip().lower()
        filtered: List[Dict[str, Any]] = []
        for idx, it in enumerate(history):
            if status and status != "all" and it.get("status") != status:
                continue
            if group and group != "all":
                ig = it.get("group") or SOURCE_TO_GROUP.get(it.get("source_key", ""), "")
                if not ig:
                    # Fallback for legacy history entries by source name prefix
                    src_name = str(it.get("source") or "")
                    if group == "douban" and "豆瓣" in src_name:
                        ig = "douban"
                    elif group == "tencent" and "腾讯" in src_name:
                        ig = "tencent"
                    elif group == "youku" and "优酷" in src_name:
                        ig = "youku"
                    elif group == "iqiyi" and "爱奇艺" in src_name:
                        ig = "iqiyi"
                    elif group == "mango" and "芒果" in src_name:
                        ig = "mango"
                    elif group == "anime" and ("日番" in src_name or "Bangumi" in src_name):
                        ig = "anime"
                if ig != group:
                    continue
            if kw:
                hay = f"{it.get('title', '')} {it.get('display_title', '')} {it.get('source', '')} {it.get('reason', '')}".lower()
                if kw not in hay:
                    continue
            row = dict(it)
            if not row.get("uid"):
                row["uid"] = f"legacy-{idx}-{row.get('title', '')}"
            filtered.append(row)

        ps = max(1, min(60, _to_int(page_size, 12)))
        total = len(filtered)
        pages = max(1, (total + ps - 1) // ps)
        pg = max(1, min(pages, _to_int(page, 1)))
        start = (pg - 1) * ps
        return {
            "total": total,
            "page": pg,
            "page_size": ps,
            "pages": pages,
            "counts": counts,
            "items": filtered[start : start + ps],
            "running": self._run_lock.locked(),
            "running_group": self._running_group,
            "last_summary": self.get_data("last_summary") or {},
        }

    def api_delete_history(self, payload: Dict[str, Any] = Body(...)) -> Dict[str, Any]:
        uids = payload.get("uids") or []
        if payload.get("uid"):
            uids = [payload["uid"]]
        if payload.get("clear_all"):
            self.save_data("history", [])
            return {"success": True, "deleted": "all"}
        uid_set = {str(u) for u in uids if u}
        if not uid_set:
            return {"success": False, "message": "未指定要删除的记录"}
        history = self._get_history_list()
        kept = []
        deleted = 0
        for idx, it in enumerate(history):
            u = str(it.get("uid") or f"legacy-{idx}-{it.get('title', '')}")
            if u in uid_set:
                deleted += 1
            else:
                kept.append(it)
        self.save_data("history", kept)
        return {"success": True, "deleted": deleted}

    def api_subscribe_item(self, payload: Dict[str, Any] = Body(...)) -> Dict[str, Any]:
        title = str(payload.get("title") or "").strip()
        tmdb_id = _to_int(payload.get("tmdb_id"), 0)
        mtype_raw = str(payload.get("mtype") or "tv").lower()
        mtype = MediaType.MOVIE if mtype_raw == "movie" else MediaType.TV
        season = _to_int(payload.get("season"), 0) or (1 if mtype == MediaType.TV else None)
        year = str(payload.get("year") or "").strip()
        uid = str(payload.get("uid") or "")

        if not title and not tmdb_id:
            return {"success": False, "message": "缺少片名或 TMDB ID"}

        try:
            sub_chain = SubscribeChain()
            mi = None
            if not tmdb_id:
                mi = MediaChain().recognize_media(meta=MetaInfo(title=title), mtype=mtype)
                if mi and getattr(mi, "tmdb_id", None):
                    tmdb_id = int(mi.tmdb_id)
                    title = mi.title or title
                    year = str(getattr(mi, "year", "") or year)
            elif mtype == MediaType.TV:
                mi = MediaChain().recognize_media(tmdbid=tmdb_id, mtype=mtype)
            if not tmdb_id:
                return {"success": False, "message": "未能识别到 TMDB 媒体信息"}
            extra_kw: Dict[str, Any] = {}
            ep_note = ""
            if mtype == MediaType.TV and mi:
                eff_y = _extract_year(year) or _extract_year(getattr(mi, "year", "") or "")
                best_ep, ep_src = self._resolve_tv_total_episode(mi, season, eff_y, {"title": title})
                if best_ep:
                    extra_kw["total_episode"] = best_ep
                    ep_note = f"（{ep_src}补全 {best_ep} 集）"
            sid, msg = sub_chain.add(
                title=title,
                year=year,
                mtype=mtype,
                tmdbid=tmdb_id,
                season=season if mtype == MediaType.TV else None,
                exist_ok=False,
                username=self._username,
                **extra_kw,
            )
            if sid:
                if uid:
                    history = self._get_history_list()
                    for it in history:
                        if str(it.get("uid") or "") == uid:
                            it["status"] = "subscribed"
                            it["reason"] = f"手动订阅 #{sid}{ep_note}"
                            break
                    self.save_data("history", history)
                return {"success": True, "sid": sid, "message": f"已添加订阅 #{sid}{ep_note}"}
            return {"success": False, "message": str(msg or "已存在或订阅失败")}
        except Exception as exc:
            return {"success": False, "message": str(exc)}

    def api_run_now(self, payload: Dict[str, Any] = Body(default={})) -> Dict[str, Any]:
        if self._run_lock.locked():
            return {"success": False, "message": "已有巡检任务正在运行中，请稍候"}
        group_key = (payload or {}).get("group") or None
        if group_key and group_key not in GROUP_MAP:
            return {"success": False, "message": f"未知来源分组：{group_key}"}
        dry_override = (payload or {}).get("dry_run")
        if dry_override not in (True, False, None):
            dry_override = None
        self._spawn_run_async(group_key=group_key, dry_run_override=dry_override)
        target_label = GROUP_MAP[group_key]["title"] if group_key else "全部已启用分组"
        return {"success": True, "message": f"已启动 {target_label} 巡检任务"}

    def api_get_subscribes(self, keyword: str = Query("")) -> Dict[str, Any]:
        kw = (keyword or "").strip().lower()
        items: List[Dict[str, Any]] = []
        try:
            all_subs = SubscribeOper().list() or []
            for s in all_subs:
                uname = str(getattr(s, "username", "") or "")
                if uname != self._username:
                    continue
                name = str(getattr(s, "name", "") or "")
                if kw and kw not in name.lower():
                    continue
                total_ep = getattr(s, "total_episode", 0) or 0
                lack_ep = getattr(s, "lack_episode", 0) or 0
                items.append(
                    {
                        "id": getattr(s, "id", None),
                        "name": name,
                        "year": str(getattr(s, "year", "") or ""),
                        "type": str(getattr(s, "type", "") or ""),
                        "season": getattr(s, "season", None),
                        "tmdbid": getattr(s, "tmdbid", None),
                        "poster": _normalize_poster(getattr(s, "poster", "") or ""),
                        "state": str(getattr(s, "state", "") or ""),
                        "total_episode": total_ep,
                        "lack_episode": lack_ep,
                        "date": str(getattr(s, "date", "") or ""),
                        "username": uname,
                    }
                )
            items.sort(key=lambda x: str(x.get("date") or ""), reverse=True)
        except Exception as exc:
            logger.warning(f"【热播自动订阅】查询订阅列表异常：{exc}")
        return {
            "subscribes": items,
            "total": len(items),
            "blocklist": self._get_blocklist(),
            "username": self._username,
        }

    def api_delete_subscribe(self, payload: Dict[str, Any] = Body(...)) -> Dict[str, Any]:
        sid = _to_int((payload or {}).get("id"), 0)
        if not sid:
            return {"success": False, "message": "缺少订阅 ID"}
        try:
            SubscribeOper().delete(sid)
            return {"success": True, "message": f"已删除订阅 #{sid}"}
        except Exception as exc:
            return {"success": False, "message": str(exc)}

    def api_update_blocklist(self, payload: Dict[str, Any] = Body(...)) -> Dict[str, Any]:
        action = str((payload or {}).get("action") or "add")
        title = str((payload or {}).get("title") or "").strip()
        tmdb_id = _to_int((payload or {}).get("tmdb_id"), 0) or None
        bl = self._get_blocklist()
        if action == "add":
            if not title and not tmdb_id:
                return {"success": False, "message": "请输入片名或 TMDB ID"}
            key_t = title.lower()
            exists = any(
                (tmdb_id and str(x.get("tmdb_id") or "") == str(tmdb_id))
                or (key_t and str(x.get("title") or "").strip().lower() == key_t)
                for x in bl
            )
            if not exists:
                bl.insert(
                    0,
                    {
                        "title": title or f"TMDB:{tmdb_id}",
                        "tmdb_id": tmdb_id,
                        "time": datetime.now().strftime("%Y-%m-%d %H:%M"),
                    },
                )
                self.save_data("blocklist", bl[:500])
            return {"success": True, "blocklist": bl, "message": f"已屏蔽《{title or tmdb_id}》"}
        if action == "remove":
            key_t = title.lower()
            new_bl = [
                x
                for x in bl
                if not (
                    (tmdb_id and str(x.get("tmdb_id") or "") == str(tmdb_id))
                    or (key_t and str(x.get("title") or "").strip().lower() == key_t)
                )
            ]
            self.save_data("blocklist", new_bl)
            return {"success": True, "blocklist": new_bl, "message": "已取消屏蔽"}
        return {"success": False, "message": "未知操作"}

    # ---------- HTTP & Source Fetchers ----------

    @staticmethod
    def _http_json(url: str, headers: Optional[dict] = None, use_proxy: bool = False, timeout: int = 12) -> Any:
        handlers = [] if use_proxy else [ProxyHandler({})]
        opener = build_opener(*handlers)
        req = Request(url, headers=headers or HDR_WEB)
        with opener.open(req, timeout=timeout) as resp:
            raw = resp.read(2 * 1024 * 1024).decode("utf-8", "replace")
            return json.loads(raw) if raw else {}

    @staticmethod
    def _http_post_json(
        url: str,
        payload: dict,
        headers: Optional[dict] = None,
        use_proxy: bool = True,
        timeout: int = 12,
    ) -> Any:
        handlers = [] if use_proxy else [ProxyHandler({})]
        opener = build_opener(*handlers)
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        req = Request(url, data=body, headers=headers or HDR_BGM, method="POST")
        with opener.open(req, timeout=timeout) as resp:
            raw = resp.read(2 * 1024 * 1024).decode("utf-8", "replace")
            return json.loads(raw) if raw else {}

    @staticmethod
    def _tmdb_key() -> str:
        return (getattr(settings, "TMDB_API_KEY", None) or "db55323b8d3e4154498498a75642b381").strip()

    def _fetch_douban_collection(self, src: dict, limit: int) -> List[Dict[str, Any]]:
        col = src["col"]
        url = f"https://m.douban.com/rexxar/api/v2/subject_collection/{col}/items?start=0&count={limit}"
        data = self._http_json(url, headers=HDR_DOUBAN, use_proxy=False, timeout=12)
        out: List[Dict[str, Any]] = []
        for it in (data.get("subject_collection_items") or [])[:limit]:
            title = (it.get("title") or "").strip()
            if not title:
                continue
            rating = it.get("rating") or {}
            vote = float(rating.get("value") or 0)
            year = _extract_year(it.get("year") or it.get("card_subtitle") or it.get("release_date") or "")
            pic = it.get("pic") or {}
            poster = _normalize_poster(pic.get("normal") or pic.get("large") or "")
            out.append(
                {
                    "title": title,
                    "alt_title": None,
                    "year": year,
                    "vote": round(vote, 1),
                    "mtype": src["mtype"],
                    "tmdb_id": None,
                    "douban_id": str(it.get("id") or "") or None,
                    "season": _extract_season(title) if src["mtype"] == "tv" else None,
                    "poster": poster,
                    "source": src["full_title"],
                    "source_key": src["key"],
                    "group": src["group"],
                }
            )
        return out

    def _fetch_tmdb_discover(self, params: dict, src: dict, limit: int) -> List[Dict[str, Any]]:
        q = {
            "api_key": self._tmdb_key(),
            "language": "zh-CN",
            "sort_by": "popularity.desc",
        }
        q.update(params)
        out: List[Dict[str, Any]] = []
        seen_ids = set()
        for page in (1, 2):
            if len(out) >= limit:
                break
            q["page"] = page
            url = "https://api.themoviedb.org/3/discover/tv?" + urlencode(q)
            data = self._http_json(url, headers=HDR_WEB, use_proxy=True, timeout=14)
            results = data.get("results") or []
            if not results:
                break
            for it in results:
                tid = it.get("id")
                name = (it.get("name") or "").strip()
                if not tid or tid in seen_ids or not name:
                    continue
                if not _is_chinese_title(name) or DUP_VARIANT_RE.search(name):
                    continue
                seen_ids.add(tid)
                year = _extract_year(it.get("first_air_date") or "")
                vote = round(float(it.get("vote_average") or 0), 1)
                poster = _normalize_poster(it.get("poster_path") or "")
                out.append(
                    {
                        "title": name,
                        "alt_title": None,
                        "year": year,
                        "vote": vote,
                        "mtype": "tv",
                        "tmdb_id": int(tid),
                        "douban_id": None,
                        "season": None,
                        "poster": poster,
                        "source": src["full_title"],
                        "source_key": src["key"],
                        "group": src["group"],
                    }
                )
                if len(out) >= limit:
                    break
        return out

    def _fetch_tmdb_network(self, src: dict, limit: int, eff_min_year: int) -> List[Dict[str, Any]]:
        since = (datetime.now() - timedelta(days=self._recent_days)).strftime("%Y-%m-%d")
        params: Dict[str, Any] = {
            "with_networks": src["net"],
            "air_date.gte": since,
        }
        if src.get("is_anime"):
            params["with_genres"] = "16"
            params["without_genres"] = "10762"
        else:
            params["without_genres"] = "16,10762,10763,10764,10766,10767,99"
        items = self._fetch_tmdb_discover(params, src, limit)
        if len(items) < limit:
            wide_params = dict(params)
            wide_params.pop("air_date.gte", None)
            if eff_min_year:
                wide_params["first_air_date.gte"] = f"{eff_min_year}-01-01"
            seen = {it["tmdb_id"] for it in items if it.get("tmdb_id")}
            for it in self._fetch_tmdb_discover(wide_params, src, limit):
                if it.get("tmdb_id") not in seen:
                    seen.add(it.get("tmdb_id"))
                    items.append(it)
                if len(items) >= limit:
                    break
        return items[:limit]

    def _fetch_iqiyi(self, src: dict, limit: int, eff_min_year: int) -> List[Dict[str, Any]]:
        out: List[Dict[str, Any]] = []
        seen_titles = set()
        try:
            url = f"https://mesh.if.iqiyi.com/portal/pcw/rankList/comSecRankList?category_id={src['cid']}&page_size={limit}&rank_type=1"
            data = self._http_json(url, headers=HDR_WEB, use_proxy=False, timeout=12)
            for block in (data.get("data") or {}).get("items") or []:
                for it in block.get("contents") or []:
                    title = (it.get("title") or "").strip()
                    if not title or title in seen_titles or DUP_VARIANT_RE.search(title):
                        continue
                    seen_titles.add(title)
                    year = _extract_year(it.get("publishTime") or it.get("year") or it.get("desc") or "")
                    vote = round(float(it.get("score") or 0), 1)
                    poster = _normalize_poster(it.get("img") or it.get("imageUrl") or "")
                    out.append(
                        {
                            "title": title,
                            "alt_title": None,
                            "year": year,
                            "vote": vote,
                            "mtype": "tv",
                            "tmdb_id": None,
                            "douban_id": None,
                            "season": _extract_season(title),
                            "poster": poster,
                            "source": src["full_title"],
                            "source_key": src["key"],
                            "group": src["group"],
                        }
                    )
                    if len(out) >= limit:
                        break
                if len(out) >= limit:
                    break
        except Exception as exc:
            logger.warning(f"【热播自动订阅】{src['full_title']} 官方热度接口失败，回退 TMDB：{exc}")

        if len(out) < limit:
            fallback = self._fetch_tmdb_network(src, limit, eff_min_year)
            for it in fallback:
                if it["title"] not in seen_titles:
                    seen_titles.add(it["title"])
                    out.append(it)
                if len(out) >= limit:
                    break
        return out[:limit]

    def _fetch_jp_anime(self, src: dict, limit: int) -> List[Dict[str, Any]]:
        since = (datetime.now() - timedelta(days=min(self._recent_days, 120))).strftime("%Y-%m-%d")
        params = {
            "with_origin_country": "JP",
            "with_genres": "16",
            "without_genres": "10762",
            "air_date.gte": since,
        }
        items = self._fetch_tmdb_discover(params, src, limit)
        if len(items) < limit:
            seen = {it["title"] for it in items}
            try:
                db_src = dict(src)
                db_src["col"] = "tv_animation"
                for it in self._fetch_douban_collection(db_src, limit):
                    if it["title"] not in seen:
                        seen.add(it["title"])
                        items.append(it)
                    if len(items) >= limit:
                        break
            except Exception as exc:
                logger.warning(f"【热播自动订阅】豆瓣动画补充失败：{exc}")
        return items[:limit]

    def _fetch_bangumi_calendar(self, src: dict, limit: int) -> List[Dict[str, Any]]:
        data = self._http_json("https://api.bgm.tv/calendar", headers=HDR_BGM, use_proxy=True, timeout=14)
        all_items = [it for day in (data or []) for it in (day.get("items") or [])]
        all_items.sort(key=lambda x: ((x.get("collection") or {}).get("doing") or 0), reverse=True)
        out: List[Dict[str, Any]] = []
        seen_ids = set()
        for it in all_items:
            bid = it.get("id")
            if not bid or bid in seen_ids:
                continue
            cn = (it.get("name_cn") or "").strip()
            orig = (it.get("name") or "").strip()
            title = cn or orig
            if not title or DUP_VARIANT_RE.search(title):
                continue
            seen_ids.add(bid)
            rating = it.get("rating") or {}
            vote = round(float(rating.get("score") or 0), 1)
            year = _extract_year(it.get("air_date") or "")
            season = _extract_season(cn) or _extract_season(orig)
            imgs = it.get("images") or {}
            poster = _normalize_poster(imgs.get("large") or imgs.get("common") or imgs.get("medium") or "")
            out.append(
                {
                    "title": title,
                    "alt_title": orig if orig and orig != title else None,
                    "year": year,
                    "vote": vote,
                    "mtype": "tv",
                    "tmdb_id": None,
                    "douban_id": None,
                    "season": season,
                    "eps_count": _to_int(it.get("eps") or it.get("eps_count") or it.get("total_episodes"), 0),
                    "poster": poster,
                    "source": src["full_title"],
                    "source_key": src["key"],
                    "group": src["group"],
                }
            )
            if len(out) >= limit:
                break
        return out

    def _fetch_bangumi_hot(self, src: dict, limit: int, eff_min_year: int) -> List[Dict[str, Any]]:
        since_year = eff_min_year if eff_min_year else (datetime.now().year - 1)
        payload = {
            "sort": "heat",
            "filter": {
                "type": [2],
                "air_date": [f">={since_year}-01-01"],
            },
        }
        url = f"https://api.bgm.tv/v0/search/subjects?limit={min(limit * 2, 50)}&offset=0"
        data = self._http_post_json(url, payload, headers=HDR_BGM, use_proxy=True, timeout=14)
        out: List[Dict[str, Any]] = []
        seen_ids = set()
        for it in data.get("data") or []:
            bid = it.get("id")
            if not bid or bid in seen_ids:
                continue
            cn = (it.get("name_cn") or "").strip()
            orig = (it.get("name") or "").strip()
            title = cn or orig
            if not title or DUP_VARIANT_RE.search(title):
                continue
            seen_ids.add(bid)
            plat = (it.get("platform") or "").strip()
            mtype = "movie" if plat == "剧场版" else "tv"
            rating = it.get("rating") or {}
            vote = round(float(rating.get("score") or it.get("score") or 0), 1)
            year = _extract_year(it.get("date") or "")
            season = (_extract_season(cn) or _extract_season(orig)) if mtype == "tv" else None
            imgs = it.get("images") or {}
            poster = _normalize_poster(imgs.get("large") or imgs.get("common") or it.get("image") or "")
            out.append(
                {
                    "title": title,
                    "alt_title": orig if orig and orig != title else None,
                    "year": year,
                    "vote": vote,
                    "mtype": mtype,
                    "tmdb_id": None,
                    "douban_id": None,
                    "season": season,
                    "eps_count": _to_int(it.get("eps") or it.get("eps_count") or it.get("total_episodes"), 0),
                    "poster": poster,
                    "source": src["full_title"],
                    "source_key": src["key"],
                    "group": src["group"],
                }
            )
            if len(out) >= limit:
                break
        return out

    def _fetch_source(self, key: str, limit: int, eff_min_year: int) -> List[Dict[str, Any]]:
        src = SOURCE_MAP.get(key)
        if not src:
            return []
        kind = src["kind"]
        if kind == "douban":
            return self._fetch_douban_collection(src, limit)
        if kind == "tmdb_net":
            return self._fetch_tmdb_network(src, limit, eff_min_year)
        if kind == "iqiyi":
            return self._fetch_iqiyi(src, limit, eff_min_year)
        if kind == "jp_anime":
            return self._fetch_jp_anime(src, limit)
        if kind == "bangumi_calendar":
            return self._fetch_bangumi_calendar(src, limit)
        if kind == "bangumi_hot":
            return self._fetch_bangumi_hot(src, limit, eff_min_year)
        return []

    # ---------- Recognition, Dedup & Emby Checks ----------

    @staticmethod
    def _resolve_latest_season(mediainfo, explicit_season: Optional[int]) -> int:
        if explicit_season and explicit_season > 0:
            return explicit_season
        seasons_map = getattr(mediainfo, "seasons", None) or {}
        valid = [int(k) for k in seasons_map.keys() if str(k).isdigit() and int(k) > 0]
        if valid:
            return max(valid)
        return 1

    @staticmethod
    def _is_in_emby(mediainfo, target_season: Optional[int]) -> bool:
        tmdbid = getattr(mediainfo, "tmdb_id", None)
        if not tmdbid:
            return False
        try:
            item = MediaServerOper().exists(tmdbid=tmdbid)
            if not item:
                return False
            mtype = getattr(mediainfo, "type", None)
            if mtype == MediaType.MOVIE:
                return True
            if mtype == MediaType.TV:
                snum = int(target_season or 1)
                raw_si = getattr(item, "seasoninfo", None)
                if isinstance(raw_si, str):
                    si = json.loads(raw_si) if raw_si else {}
                elif isinstance(raw_si, dict):
                    si = raw_si
                else:
                    si = {}
                emby_eps = si.get(str(snum)) or si.get(snum) or []
                if not emby_eps:
                    return False
                seasons_map = getattr(mediainfo, "seasons", None) or {}
                total_eps = len(seasons_map.get(snum) or seasons_map.get(str(snum)) or [])
                if total_eps > 0 and len(emby_eps) >= total_eps:
                    return True
        except Exception as exc:
            logger.warning(f"【热播自动订阅】检查 Emby 存在状态异常：{exc}")
        return False

    @staticmethod
    def _is_already_subscribed(mediainfo, target_season: Optional[int]) -> bool:
        tmdbid = getattr(mediainfo, "tmdb_id", None)
        doubanid = getattr(mediainfo, "douban_id", None)
        mtype = getattr(mediainfo, "type", None)
        try:
            oper = SubscribeOper()
            if mtype == MediaType.MOVIE:
                if oper.exists(tmdbid=tmdbid, doubanid=doubanid):
                    return True
                if oper.exist_history(tmdbid=tmdbid, doubanid=doubanid):
                    return True
            else:
                snum = int(target_season or 1)
                if oper.exists(tmdbid=tmdbid, doubanid=doubanid, season=snum):
                    return True
                if oper.exist_history(tmdbid=tmdbid, doubanid=doubanid, season=snum):
                    return True
        except Exception as exc:
            logger.warning(f"【热播自动订阅】检查订阅存在状态异常：{exc}")
        return False

    @staticmethod
    def _tmdb_season_episode_count(mediainfo, season: Optional[int]) -> int:
        snum = int(season or 1)
        seasons_map = getattr(mediainfo, "seasons", None) or {}
        eps = seasons_map.get(snum) or seasons_map.get(str(snum)) or []
        cnt = len(eps) if isinstance(eps, (list, tuple, set, dict)) else 0
        for sinfo in (getattr(mediainfo, "season_info", None) or []):
            if isinstance(sinfo, dict) and _to_int(sinfo.get("season_number"), -1) == snum:
                cnt = max(cnt, _to_int(sinfo.get("episode_count"), 0))
        return cnt

    @staticmethod
    def _norm_title_key(text: str) -> str:
        return re.sub(r"[\s·•:：\-—_，,。.！!？?()（）【】\[\]《》'\"“”]+", "", (text or "")).lower()

    def _lookup_douban_episodes(
        self,
        title: str,
        season: Optional[int],
        eff_year: Optional[int],
        douban_id: Optional[str] = None,
    ) -> int:
        try:
            from app.modules.douban.apiv2 import DoubanApi
            api = DoubanApi()
            did = str(douban_id or "").strip()
            if not did and title:
                snum = int(season or 1)
                queries = [f"{title} 第{snum}季", title] if snum > 1 else [title]
                base_norm = self._norm_title_key(self._clean_search_title(title))
                for q in queries:
                    res = api.search(q) or {}
                    for it in (res.get("items") or []):
                        t = it.get("target") or {}
                        if it.get("target_type") != "tv" and t.get("type") != "tv":
                            continue
                        t_title = (t.get("title") or "").strip()
                        t_norm = self._norm_title_key(self._clean_search_title(t_title))
                        if not t_norm or (base_norm not in t_norm and t_norm not in base_norm):
                            continue
                        t_year = _extract_year(t.get("year") or "")
                        if eff_year and t_year and abs(t_year - eff_year) > 1:
                            continue
                        if snum > 1:
                            t_season = _extract_season(t_title)
                            if t_season and t_season != snum:
                                continue
                        did = str(t.get("id") or "").strip()
                        if did:
                            break
                    if did:
                        break
            if did:
                det = api.tv_detail(did) or {}
                eps = _to_int(det.get("episodes_count"), 0)
                if 1 <= eps <= 2000:
                    return eps
        except Exception as exc:
            logger.debug(f"【热播自动订阅】查询豆瓣总集数失败({title}): {exc}")
        return 0

    def _resolve_tv_total_episode(
        self,
        mediainfo,
        target_season: Optional[int],
        eff_year: Optional[int],
        cand: Optional[Dict[str, Any]] = None,
    ) -> Tuple[Optional[int], str]:
        """当 TMDB 季总集数缺失或偏小（<=6，如首播仅录3集）时，自动用豆瓣/Bangumi 总集数补全。"""
        tmdb_eps = self._tmdb_season_episode_count(mediainfo, target_season)
        cand_eps = _to_int((cand or {}).get("eps_count"), 0)
        if not (1 <= cand_eps <= 2000):
            cand_eps = 0

        douban_eps = 0
        if tmdb_eps <= 6:
            did = (cand or {}).get("douban_id") or getattr(mediainfo, "douban_id", None)
            search_title = getattr(mediainfo, "title", None) or (cand or {}).get("title") or ""
            douban_eps = self._lookup_douban_episodes(search_title, target_season, eff_year, douban_id=did)

        best = max(tmdb_eps, douban_eps, cand_eps)
        if best > tmdb_eps and best > 0:
            src_label = "豆瓣" if douban_eps >= cand_eps and douban_eps == best else "Bangumi"
            logger.info(
                f"【热播自动订阅】《{getattr(mediainfo, 'title', '')} S{str(target_season or 1).zfill(2)}》"
                f"TMDB 集数({tmdb_eps})不足，已由{src_label}补全总集数：{best}"
            )
            return best, src_label
        return None, ""

    @staticmethod
    def _clean_search_title(title: str) -> str:
        t = re.sub(r"\s*第[一二三四五六七八九十\d]+[季期部]\s*", " ", title)
        t = re.sub(r"\s*Season\s*\d+\s*$", "", t, flags=re.IGNORECASE)
        t = re.sub(r"\s*年番\s*$", "", t)
        t = re.sub(r"\s+[Ss]\d{1,2}\s*$", "", t)
        return re.sub(r"\s+", " ", t).strip() or title

    def _recognize_candidate(self, media_chain: MediaChain, cand: Dict[str, Any], mtype: MediaType):
        title = cand["title"]
        douban_id = cand.get("douban_id")
        alt_from_cand = (cand.get("alt_title") or "").strip()
        try:
            if cand.get("tmdb_id"):
                return media_chain.recognize_media(tmdbid=cand["tmdb_id"], mtype=mtype)

            meta = MetaInfo(title=title)
            if cand.get("year"):
                meta.year = str(cand["year"])
            if mtype == MediaType.TV and cand.get("season"):
                meta.begin_season = cand["season"]
            mi = media_chain.recognize_media(meta=meta, mtype=mtype)

            if not mi or not getattr(mi, "tmdb_id", None):
                clean_title = self._clean_search_title(title)
                if clean_title != title or cand.get("year"):
                    meta2 = MetaInfo(title=clean_title)
                    if mtype == MediaType.TV and cand.get("season"):
                        meta2.begin_season = cand["season"]
                    mi = media_chain.recognize_media(meta=meta2, mtype=mtype)

            if (not mi or not getattr(mi, "tmdb_id", None)) and alt_from_cand:
                clean_alt = self._clean_search_title(alt_from_cand)
                meta_alt = MetaInfo(title=clean_alt)
                if mtype == MediaType.TV and cand.get("season"):
                    meta_alt.begin_season = cand["season"]
                mi = media_chain.recognize_media(meta=meta_alt, mtype=mtype)

            if (not mi or not getattr(mi, "tmdb_id", None)) and douban_id:
                db_info = media_chain.recognize_media(doubanid=douban_id, mtype=mtype)
                alt_title = getattr(db_info, "en_title", None) or getattr(db_info, "original_title", None) if db_info else None
                if alt_title and alt_title.strip() and alt_title.strip() != title:
                    meta3 = MetaInfo(title=alt_title.strip())
                    if cand.get("year"):
                        meta3.year = str(cand["year"])
                    mi = media_chain.recognize_media(meta=meta3, mtype=mtype)

            if mi and getattr(mi, "tmdb_id", None):
                if douban_id and not getattr(mi, "douban_id", None):
                    mi.douban_id = douban_id
                return mi
        except Exception as exc:
            logger.warning(f"【热播自动订阅】识别《{title}》异常：{exc}")
        return None

    def _effective_group_rules(self, group_key: str) -> Dict[str, Any]:
        gc = self._group_configs.get(group_key) or {}
        limit = _to_int(gc.get("limit"), 0) or self._limit_per_source
        min_year = _to_int(gc.get("min_year"), 0) if gc.get("min_year") not in (None, "") else self._min_year
        max_year = _to_int(gc.get("max_year"), 0) if gc.get("max_year") not in (None, "") else self._max_year
        min_vote = _to_float(gc.get("min_vote"), 0.0) if gc.get("min_vote") not in (None, "") else self._min_vote
        allow_unrated = self._allow_unrated if gc.get("allow_unrated") is None else bool(gc.get("allow_unrated"))
        kw_raw = ",".join(filter(None, [self._exclude_keywords, str(gc.get("exclude_keywords") or "").strip()]))
        exclude_terms = [x.strip().lower() for x in re.split(r"[,，\n]+", kw_raw) if x.strip()]
        return {
            "limit": max(1, min(50, limit)),
            "min_year": min_year,
            "max_year": max_year,
            "min_vote": min_vote,
            "allow_unrated": allow_unrated,
            "exclude_terms": exclude_terms,
        }

    def _spawn_run_async(self, group_key: Optional[str] = None, dry_run_override: Optional[bool] = None):
        t = threading.Thread(
            target=self.run_once,
            kwargs={"group_key": group_key, "dry_run_override": dry_run_override},
            daemon=True,
        )
        t.start()

    def run_once(self, group_key: Optional[str] = None, dry_run_override: Optional[bool] = None):
        if not self._run_lock.acquire(blocking=False):
            logger.warning("【热播自动订阅】上一次巡检尚未完成，跳过本次触发")
            return
        self._running_group = group_key or "all"
        try:
            self._run_once_inner(group_key=group_key, dry_run_override=dry_run_override)
        finally:
            self._running_group = None
            self._run_lock.release()

    def _run_once_inner(self, group_key: Optional[str] = None, dry_run_override: Optional[bool] = None):
        target_sources: List[str] = []
        if group_key and group_key in GROUP_MAP:
            gc = self._group_configs.get(group_key) or {}
            chosen = [k for k in (gc.get("sources") or []) if k in SOURCE_MAP]
            target_sources = chosen or [s["key"] for s in GROUP_MAP[group_key]["sources"]]
        else:
            target_sources = list(self._sources)

        if not target_sources:
            logger.info("【热播自动订阅】未勾选任何榜单，跳过执行")
            return

        is_dry = self._dry_run if dry_run_override is None else bool(dry_run_override)
        logger.info(f"【热播自动订阅】开始巡检 {len(target_sources)} 个榜单 (group={group_key or 'all'}, dry_run={is_dry})")

        media_chain = MediaChain()
        sub_chain = SubscribeChain()
        now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        stats = {
            "time": now_str,
            "scanned": 0,
            "subscribed": 0,
            "dry_run": 0,
            "emby_exists": 0,
            "sub_exists": 0,
            "filtered": 0,
            "unrecognized": 0,
            "failed": 0,
        }
        new_records: List[Dict[str, Any]] = []
        added_titles: List[str] = []
        seen_batch = set()

        for key in target_sources:
            src = SOURCE_MAP[key]
            gkey = src["group"]
            src_title = src["full_title"]
            rules = self._effective_group_rules(gkey)
            try:
                candidates = self._fetch_source(key, rules["limit"], rules["min_year"])
                logger.info(f"【热播自动订阅】[{src_title}] 获取 {len(candidates)} 条")
            except Exception as exc:
                logger.warning(f"【热播自动订阅】[{src_title}] 拉取失败：{exc}")
                continue

            for cand in candidates:
                stats["scanned"] += 1
                title = cand["title"]
                low_title = title.lower()
                mtype_str = cand["mtype"]
                mtype = MediaType.MOVIE if mtype_str == "movie" else MediaType.TV
                base_poster = cand.get("poster") or ""

                # Keyword exclude check
                hit_kw = next((kw for kw in rules["exclude_terms"] if kw in low_title), None)
                if hit_kw:
                    stats["filtered"] += 1
                    new_records.append(
                        {
                            "uid": f"kw:{key}:{title}",
                            "time": now_str,
                            "group": gkey,
                            "source_key": key,
                            "source": src_title,
                            "title": title,
                            "display_title": title,
                            "mtype": mtype_str,
                            "year": str(cand.get("year") or ""),
                            "vote": cand.get("vote") or "",
                            "poster": base_poster,
                            "tmdb_id": cand.get("tmdb_id"),
                            "season": cand.get("season"),
                            "status": "filtered",
                            "reason": f"命中排除词：{hit_kw}",
                        }
                    )
                    continue

                if self._is_blocked(title, cand.get("tmdb_id")):
                    stats["filtered"] += 1
                    new_records.append(
                        {
                            "uid": f"blk:{key}:{title}",
                            "time": now_str,
                            "group": gkey,
                            "source_key": key,
                            "source": src_title,
                            "title": title,
                            "display_title": title,
                            "mtype": mtype_str,
                            "year": str(cand.get("year") or ""),
                            "vote": cand.get("vote") or "",
                            "poster": base_poster,
                            "tmdb_id": cand.get("tmdb_id"),
                            "season": cand.get("season"),
                            "status": "filtered",
                            "reason": "已在屏蔽名单中",
                        }
                    )
                    continue

                mediainfo = self._recognize_candidate(media_chain, cand, mtype)
                if not mediainfo or not getattr(mediainfo, "tmdb_id", None):
                    stats["unrecognized"] += 1
                    new_records.append(
                        {
                            "uid": f"unrec:{key}:{title}",
                            "time": now_str,
                            "group": gkey,
                            "source_key": key,
                            "source": src_title,
                            "title": title,
                            "display_title": title,
                            "mtype": mtype_str,
                            "year": str(cand.get("year") or ""),
                            "vote": cand.get("vote") or "",
                            "poster": base_poster,
                            "tmdb_id": None,
                            "season": cand.get("season"),
                            "status": "unrecognized",
                            "reason": "未识别到 TMDB 媒体信息",
                        }
                    )
                    continue

                target_season = self._resolve_latest_season(mediainfo, cand.get("season")) if mtype == MediaType.TV else None
                dedup_key = (mtype.value, int(mediainfo.tmdb_id), target_season)
                if dedup_key in seen_batch:
                    continue
                seen_batch.add(dedup_key)

                if self._is_blocked(mediainfo.title, mediainfo.tmdb_id):
                    stats["filtered"] += 1
                    continue

                poster_url = _normalize_poster(
                    (mediainfo.get_poster_image() if hasattr(mediainfo, "get_poster_image") else None)
                    or getattr(mediainfo, "poster_path", "")
                    or base_poster
                )

                season_years = getattr(mediainfo, "season_years", None) or {}
                first_year = _extract_year(getattr(mediainfo, "year", "") or "")
                season_year = (
                    _extract_year(season_years.get(target_season) or season_years.get(str(target_season)) or "")
                    if target_season
                    else None
                )
                cand_year = cand.get("year")
                if mtype == MediaType.TV:
                    year_cands = [y for y in (season_year, cand_year) if y]
                    # Also check TMDB last_air_date for continuous-season / multi-season shows
                    # (e.g. S01 in 2025, S02 airing in 2026), while keeping decades-old classics filtered
                    last_air_y = _extract_year((getattr(mediainfo, "tmdb_info", None) or {}).get("last_air_date") or "")
                    if last_air_y and (
                        not rules["min_year"]
                        or not first_year
                        or first_year >= (rules["min_year"] - 6)
                    ):
                        year_cands.append(last_air_y)
                    eff_year = max(year_cands) if year_cands else first_year
                else:
                    eff_year = cand_year or first_year

                eff_vote = float(cand.get("vote") or 0)
                if eff_vote <= 0:
                    eff_vote = round(float(getattr(mediainfo, "vote_average", 0) or 0), 1)

                disp = (
                    f"{mediainfo.title} · S{str(target_season).zfill(2)}"
                    if mtype == MediaType.TV and target_season
                    else mediainfo.title
                )
                uid = f"{mtype_str}:{int(mediainfo.tmdb_id)}:{target_season or 0}"

                def _make_rec(st: str, reason: str) -> Dict[str, Any]:
                    return {
                        "uid": uid,
                        "time": now_str,
                        "group": gkey,
                        "source_key": key,
                        "source": src_title,
                        "title": mediainfo.title,
                        "display_title": disp,
                        "mtype": mtype_str,
                        "year": str(eff_year or ""),
                        "vote": eff_vote or "",
                        "poster": poster_url,
                        "tmdb_id": int(mediainfo.tmdb_id),
                        "season": target_season,
                        "status": st,
                        "reason": reason,
                    }

                # Year filter
                if rules["min_year"] and eff_year and eff_year < rules["min_year"]:
                    stats["filtered"] += 1
                    new_records.append(_make_rec("filtered", f"年份 {eff_year} < {rules['min_year']}"))
                    continue
                if rules["max_year"] and eff_year and eff_year > rules["max_year"]:
                    stats["filtered"] += 1
                    new_records.append(_make_rec("filtered", f"年份 {eff_year} > {rules['max_year']}"))
                    continue

                # Vote filter
                if rules["min_vote"] > 0:
                    if eff_vote <= 0 and not rules["allow_unrated"]:
                        stats["filtered"] += 1
                        new_records.append(_make_rec("filtered", "无评分（未开启放行无评分新剧）"))
                        continue
                    if 0 < eff_vote < rules["min_vote"]:
                        stats["filtered"] += 1
                        new_records.append(_make_rec("filtered", f"评分 {eff_vote} < {rules['min_vote']}"))
                        continue

                # Emby existence check
                if (not self._allow_emby_exists) and self._is_in_emby(mediainfo, target_season):
                    stats["emby_exists"] += 1
                    new_records.append(_make_rec("emby_exists", "Emby 媒体库已存在"))
                    continue

                # NEO active + history subscription check
                if self._is_already_subscribed(mediainfo, target_season):
                    stats["sub_exists"] += 1
                    new_records.append(_make_rec("sub_exists", "已在订阅列表或订阅历史中"))
                    continue

                if is_dry:
                    stats["dry_run"] += 1
                    new_records.append(_make_rec("dry_run", "试跑命中，未实际建单"))
                    continue

                try:
                    extra_kw: Dict[str, Any] = {}
                    ep_note = ""
                    if mtype == MediaType.TV:
                        best_ep, ep_src = self._resolve_tv_total_episode(mediainfo, target_season, eff_year, cand)
                        if best_ep:
                            extra_kw["total_episode"] = best_ep
                            ep_note = f"（{ep_src}补全 {best_ep} 集）"
                    sid, msg = sub_chain.add(
                        title=mediainfo.title,
                        year=str(getattr(mediainfo, "year", "") or eff_year or ""),
                        mtype=mtype,
                        tmdbid=mediainfo.tmdb_id,
                        season=target_season,
                        exist_ok=False,
                        username=self._username,
                        **extra_kw,
                    )
                    if sid:
                        stats["subscribed"] += 1
                        added_titles.append(f"[{src_title}] {disp}{ep_note}")
                        new_records.append(_make_rec("subscribed", f"已订阅 #{sid}{ep_note}"))
                    else:
                        reason = str(msg or "已存在或未满足条件")
                        if "存在" in reason or "已" in reason:
                            stats["sub_exists"] += 1
                            new_records.append(_make_rec("sub_exists", reason[:80]))
                        else:
                            stats["failed"] += 1
                            new_records.append(_make_rec("failed", reason[:80]))
                except Exception as exc:
                    stats["failed"] += 1
                    new_records.append(_make_rec("failed", str(exc)[:80]))
                time.sleep(0.15)

        # Merge history: replace same uid with latest record, newest first, keep 600
        prio = {"subscribed": 0, "dry_run": 1, "emby_exists": 2, "sub_exists": 3, "filtered": 4, "unrecognized": 5, "failed": 6}
        new_records.sort(key=lambda r: prio.get(r.get("status", ""), 9))
        new_uids = {r["uid"] for r in new_records if r.get("uid")}
        old_hist = [r for r in self._get_history_list() if r.get("uid") not in new_uids]
        merged = (new_records + old_hist)[:600]
        self.save_data("history", merged)
        self.save_data("last_summary", stats)

        logger.info(
            f"【热播自动订阅】巡检完成：扫描 {stats['scanned']}，新增订阅 {stats['subscribed']}，"
            f"试跑命中 {stats['dry_run']}，Emby已有 {stats['emby_exists']}，已在订阅 {stats['sub_exists']}，"
            f"条件过滤 {stats['filtered']}，未识别 {stats['unrecognized']}，异常 {stats['failed']}"
        )

        if self._notify and added_titles:
            preview = "\n".join(f"· {t}" for t in added_titles[:20])
            if len(added_titles) > 20:
                preview += f"\n…等共 {len(added_titles)} 部"
            self.post_message(
                mtype=NotificationType.Subscribe,
                title=f"热播自动订阅新增 {len(added_titles)} 部",
                text=preview,
            )

    def stop_service(self):
        pass
