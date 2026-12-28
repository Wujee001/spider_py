# -*- coding: utf-8 -*-
"""
QQ音乐榜单适配器

调用 QQ音乐榜单公开接口（fcg_v8_toplist_cp.fcg），把返回数据映射成 SongRecord。
榜单清单写死在 QQ_CHARTS 常量；接口参数/字段已实测，平台改榜时按日志提示更新常量。

作者：
    @Wujee001

创建日期：2026-12-28
版本：1.0.0

许可证：内部使用，未经许可不得传播。

"""

from datetime import date, timedelta
from typing import Optional

from mlnlog import MLN_LOG_ERROR, MLN_LOG_INFO, MLN_LOG_WARN

from backend.adapters.base import AdapterError, RankAdapter, default_headers, fetch_json
from backend.config import RequestConfig
from backend.models import ChartInfo, SongRecord
from backend.services.cleaner import normalize_text

# ==============================================================================
# 接口常量（实测 2026-12-28）
# ==============================================================================
LIST_URL = "https://c.y.qq.com/v8/fcg-bin/fcg_v8_toplist_cp.fcg"
REFERER = "https://y.qq.com/"
PAGE_SIZE = 50
MAX_PAGES = 10

# 榜单清单（实测自 fcg_myqq_toplist.fcg，写死；变更时只改这里）
# topId=201(MV)/75(有声) 在该接口无有效歌曲明细，已剔除，避免空榜/占位数据
# (topId, chart_key, chart_name)
QQ_CHARTS: tuple[tuple[int, str, str], ...] = (
    (4, "pop_index", "流行指数"),
    (26, "hot", "热歌"),
    (78, "guoyue", "国乐"),
    (27, "new", "新歌"),
    (62, "rising", "飙升"),
    (58, "rap", "说唱"),
    (57, "edm", "电音"),
    (28, "internet", "网络歌曲"),
    (5, "mainland", "内地"),
    (3, "western", "欧美"),
    (59, "hongkong", "香港地区"),
    (16, "korea", "韩国"),
    (60, "douyin", "抖音热歌"),
    (29, "soundtrack", "影视金曲"),
    (17, "japan", "日本"),
    (36, "ktv", "K歌金曲"),
    (61, "taiwan", "台湾地区"),
    (63, "dj", "DJ舞曲"),
    (64, "variety", "综艺新歌"),
    (65, "guofeng", "国风热歌"),
    (67, "song_recognize", "听歌识曲"),
    (72, "anime", "动漫音乐"),
    (73, "game", "游戏音乐"),
)


class QQAdapter(RankAdapter):
    """QQ音乐适配器。"""

    platform = "qq"

    def __init__(self, request_config: Optional[RequestConfig] = None) -> None:
        """保存请求配置（UA / 超时 / 重试 / 间隔），不传则用默认值。

        调用者: services/registry.py :: get_adapters
        """
        self._req = request_config or RequestConfig()

    def list_charts(self) -> list[ChartInfo]:
        """返回 QQ音乐全部可抓榜单（23 个，来自写死的 QQ_CHARTS 常量，不联网）。

        调用者: services/registry.py :: list_all_charts

        返回:
            list[ChartInfo]: 每项 platform="qq"，每次返回新列表。
        """
        return [
            ChartInfo(platform=self.platform, chart_key=chart_key, chart_name=chart_name)
            for _top_id, chart_key, chart_name in QQ_CHARTS
        ]

    def _fetch_history_page(
        self,
        top_id: int,
        date_param: str,
        offset: int,
        headers: dict[str, str],
    ) -> dict:
        """请求指定日期/期数的 QQ 榜单页面（供历史趋势按需抓取使用）。"""
        params = {
            "topid": top_id,
            "format": "json",
            "inCharset": "utf8",
            "outCharset": "utf-8",
            "notice": 0,
            "platform": "yqq.json",
            "needNewCode": 0,
            "uin": 0,
            "tpl": 3,
            "page": "detail",
            "type": "top",
            "song_begin": offset,
            "song_num": PAGE_SIZE,
            "g_tk": 5381,
            "date": date_param,
        }
        return fetch_json(
            LIST_URL,
            params=params,
            headers=headers,
            retries=self._req.retries,
            delay=self._req.delay,
            timeout=self._req.timeout,
        )

    def _find_history_rank(
        self,
        top_id: int,
        date_param: str,
        headers: dict[str, str],
        target_title: str,
        target_artist: Optional[str] = None,
    ) -> tuple[Optional[int], Optional[str]]:
        """在指定日期/期数榜单中按歌名（及可选歌手）查排名，返回 (rank, update_time)。"""
        offset = 0
        total = 0
        for _ in range(MAX_PAGES):
            data = self._fetch_history_page(top_id, date_param, offset, headers)
            if (
                not isinstance(data, dict)
                or data.get("code") != 0
                or not isinstance(data.get("songlist"), list)
            ):
                return None, None
            if offset == 0:
                try:
                    total = int(data.get("total_song_num") or 0)
                except (TypeError, ValueError):
                    total = 0
            update_time = str(data.get("update_time") or "")[:10] or None
            items = data.get("songlist") or []
            if not items:
                return None, update_time
            for index, item in enumerate(items):
                song = item.get("data") if isinstance(item, dict) else None
                if not isinstance(song, dict):
                    continue
                name = normalize_text(str(song.get("songname") or ""))
                if name.lower() != target_title:
                    continue
                if target_artist:
                    singers = [
                        normalize_text(str(s.get("name") or ""))
                        for s in (song.get("singer") or [])
                        if isinstance(s, dict)
                    ]
                    artist = "/".join(s for s in singers if s).lower()
                    if artist != target_artist:
                        continue
                return offset + index + 1, update_time
            offset += len(items)
            if len(items) < PAGE_SIZE or not total or offset >= total:
                break
        return None, None

    def fetch_song_history(
        self,
        chart_key: str,
        title: str,
        days: int = 7,
        skip_dates: Optional[set[str]] = None,
        artist: Optional[str] = None,
    ) -> dict[str, int]:
        """按需抓取 QQ 音乐某首歌近 days 天的历史榜单名次。

        调用者: api/routes.py :: get_trend
        说明: 日榜传 YYYY-MM-DD；周榜传 YYYY_WW（如 2026_52），周榜按 update_time 落到自然日；
              已有本地快照的日期通过 skip_dates 跳过；单次最多处理 30 天；
              artist 非空时同时匹配歌手，避免同名歌曲串数据。
        """
        entry = next((item for item in QQ_CHARTS if item[1] == chart_key), None)
        if entry is None:
            return {}
        top_id, key, _name = entry
        target_title = normalize_text(title).lower()
        target_artist = normalize_text(artist).lower() if artist else None
        if not target_title:
            return {}

        days = max(1, min(int(days), 30))
        today = date.today()
        target_dates = [today - timedelta(days=offset) for offset in range(days - 1, -1, -1)]
        skipped = set(skip_dates or set())
        pending = [day for day in target_dates if day.isoformat() not in skipped]
        if not pending:
            return {}

        headers = default_headers(self._req.user_agent)
        headers["Referer"] = REFERER

        first_day = pending[0]
        probe = self._fetch_history_page(top_id, first_day.isoformat(), 0, headers)
        if (
            isinstance(probe, dict)
            and probe.get("code") == 0
            and isinstance(probe.get("songlist"), list)
        ):
            mode = "daily"
        else:
            week_param = "%d_%02d" % first_day.isocalendar()[:2]
            probe = self._fetch_history_page(top_id, week_param, 0, headers)
            if (
                isinstance(probe, dict)
                and probe.get("code") == 0
                and isinstance(probe.get("songlist"), list)
            ):
                mode = "weekly"
            else:
                MLN_LOG_WARN(
                    "QQ音乐榜单 %s(topid=%s) 不支持历史日期查询，跳过平台历史回填",
                    key,
                    top_id,
                )
                return {}

        result: dict[str, int] = {}
        if mode == "daily":
            for day in pending:
                day_str = day.isoformat()
                rank, _update = self._find_history_rank(
                    top_id, day_str, headers, target_title, target_artist
                )
                if rank is not None:
                    result[day_str] = rank
            return result

        target_set = {day.isoformat() for day in pending}
        seen_weeks: set[tuple[int, int]] = set()
        for day in pending:
            iso = day.isocalendar()
            week_key = (iso[0], iso[1])
            if week_key in seen_weeks:
                continue
            seen_weeks.add(week_key)
            week_param = "%d_%02d" % week_key
            rank, update_time = self._find_history_rank(
                top_id, week_param, headers, target_title, target_artist
            )
            if rank is not None and update_time in target_set:
                result[update_time] = rank
        return result

    def fetch_chart(self, chart_key: str) -> list[SongRecord]:
        """抓取 QQ音乐指定榜单（翻页 50 条/页，最多 10 页），返回 SongRecord 列表。

        调用者: services/crawler.py :: crawl_one
        映射: rank=全局序号+1；title=data.songname；artist=singer[].name 拼 "/"；
              score=cur_count（仅当大于 total_song_num 时视为热度值，否则 None）。
        日志: 未知 chart_key / 请求失败 / 结构异常打 ERROR 提示核对 QQ_CHARTS；
              返回榜名与常量不一致或 0 条打 WARN。

        参数:
            chart_key: QQ_CHARTS 中的榜单 key。

        返回:
            list[SongRecord]: fetched_at / batch_id 留空，由 crawler 统一补。

        抛出:
            AdapterError: chart_key 未知、请求失败或返回结构异常时。
        """
        entry = next((item for item in QQ_CHARTS if item[1] == chart_key), None)
        if entry is None:
            MLN_LOG_ERROR(
                "QQ音乐未知榜单 chart_key=%s，请核对 QQ_CHARTS 常量（榜单可能已改名或下架）",
                chart_key,
            )
            raise AdapterError("QQ音乐未知榜单：%s" % chart_key)

        top_id, key, name = entry
        headers = default_headers(self._req.user_agent)
        headers["Referer"] = REFERER

        records: list[SongRecord] = []
        total = 0
        offset = 0

        for _page in range(MAX_PAGES):
            params = {
                "topid": top_id,
                "format": "json",
                "inCharset": "utf8",
                "outCharset": "utf-8",
                "notice": 0,
                "platform": "yqq.json",
                "needNewCode": 0,
                "uin": 0,
                "tpl": 3,
                "page": "detail",
                "type": "top",
                "song_begin": offset,
                "song_num": PAGE_SIZE,
                "g_tk": 5381,
            }
            try:
                data = fetch_json(
                    LIST_URL,
                    params=params,
                    headers=headers,
                    retries=self._req.retries,
                    delay=self._req.delay,
                    timeout=self._req.timeout,
                )
            except AdapterError as exc:
                MLN_LOG_ERROR(
                    "QQ音乐榜单 %s(topid=%s) 请求失败，请核对 QQ_CHARTS 中的 topId 是否已变更：%s",
                    key,
                    top_id,
                    exc,
                )
                raise

            if not isinstance(data, dict) or "songlist" not in data:
                MLN_LOG_ERROR(
                    "QQ音乐榜单 %s(topid=%s) 返回结构异常（无 songlist），请核对 QQ_CHARTS 与接口参数：%s",
                    key,
                    top_id,
                    str(data)[:200],
                )
                raise AdapterError("QQ音乐榜单 %s 返回结构异常" % key)

            if offset == 0:
                total = int(data.get("total_song_num") or 0)
                remote_name = (data.get("topinfo") or {}).get("ListName") or ""
                if remote_name and name not in remote_name:
                    MLN_LOG_WARN(
                        "QQ音乐榜单 %s 平台显示名为「%s」，与常量「%s」不一致，请更新 QQ_CHARTS",
                        key,
                        remote_name,
                        name,
                    )

            items = data.get("songlist") or []
            for index, item in enumerate(items):
                song = item.get("data") if isinstance(item, dict) else None
                if not isinstance(song, dict):
                    continue
                singers = [
                    str(s.get("name") or "")
                    for s in (song.get("singer") or [])
                    if isinstance(s, dict)
                ]
                score: Optional[float] = None
                try:
                    count_value = float(item.get("cur_count"))
                    if total and count_value > total:
                        score = count_value
                except (TypeError, ValueError):
                    pass

                records.append(
                    SongRecord(
                        platform=self.platform,
                        chart_key=key,
                        chart_name=name,
                        rank=offset + index + 1,
                        title=str(song.get("songname") or ""),
                        artist="/".join(name_ for name_ in singers if name_),
                        score=score,
                    )
                )

            offset += len(items)
            if len(items) < PAGE_SIZE or offset >= total or not items:
                break

        if not records:
            MLN_LOG_WARN(
                "QQ音乐榜单 %s(topid=%s) 返回 0 条，请核对 QQ_CHARTS 中的 topId 是否已变更",
                key,
                top_id,
            )
        MLN_LOG_INFO("QQ音乐榜单 %s 抓取完成，共 %d 条", key, len(records))
        return records