# -*- coding: utf-8 -*-
"""
酷狗音乐榜单适配器

调用酷狗音乐榜单公开接口，把返回数据映射成 SongRecord。
被 services/registry.py 注册、services/crawler.py 调用；接口方式与榜单清单已实测确认。

作者：
    @Wujee001

创建日期：2026-12-28
版本：1.0.0

许可证：内部使用，未经许可不得传播。

"""

from typing import Optional

from mlnlog import MLN_LOG_ERROR, MLN_LOG_INFO, MLN_LOG_WARN

from backend.adapters.base import (
    AdapterError,
    RankAdapter,
    default_headers,
    fetch_json,
)
from backend.config import RequestConfig
from backend.models import ChartInfo, SongRecord

# ==============================================================================
# 接口常量（实测 2026-12-28）
# ==============================================================================
SONG_URL = "http://mobilecdn.kugou.com/api/v3/rank/song"
PAGE_SIZE = 100
MAX_PAGES = 10

# ==============================================================================
# 榜单常量（实测 2026-12-28，来自 mobilecdn.kugou.com/api/v3/rank/list，共 55 个）
# 元组：(rankid, 榜单名)；chart_key 即 rankid 字符串。
# 若接口失效或返回 0 条，fetch_chart 会打日志提醒，届时回来改这里。
# ==============================================================================
KUGOU_CHARTS: list[tuple[int, str]] = [
    (8888, "TOP500"),
    (31308, "内地榜"),
    (6666, "飙升榜"),
    (74534, "新歌榜"),
    (85897, "国潮音乐榜"),
    (100530, "视频号热歌榜"),
    (51341, "民谣榜"),
    (59900, "纯音乐榜"),
    (33160, "电音榜"),
    (82831, "网络热歌榜"),
    (52144, "短视频热歌榜"),
    (59896, "摇滚榜"),
    (24971, "DJ热歌榜"),
    (80025, "国乐榜"),
    (85432, "百万收藏榜"),
    (52767, "短视频收藏人气榜"),
    (84235, "名品堂"),
    (33165, "粤语金曲榜"),
    (31310, "欧美榜"),
    (51340, "伤感榜"),
    (31311, "韩国榜"),
    (31312, "日本榜"),
    (31313, "香港地区榜"),
    (42807, "JOOX香港热歌榜"),
    (49225, "80后热歌榜"),
    (54848, "台湾地区榜"),
    (59895, "R&B榜"),
    (44412, "说唱先锋榜"),
    (49223, "90后热歌榜"),
    (42808, "KKBOX风云榜"),
    (49224, "00后热歌榜"),
    (33162, "ACG新歌榜"),
    (35811, "会员热歌榜"),
    (33166, "欧美金曲榜"),
    (33163, "影视金曲榜"),
    (59897, "爵士榜"),
    (59898, "乡村音乐榜"),
    (65234, "儿歌榜"),
    (60170, "闽南语榜"),
    (46910, "综艺新歌榜"),
    (30972, "酷狗音乐人原创榜"),
    (37361, "酷狗识曲榜"),
    (59899, "古典榜"),
    (4681, "美国BillBoard榜"),
    (108332, "粤剧榜"),
    (25028, "Beatport电子舞曲榜"),
    (108333, "京剧榜"),
    (4680, "英国单曲榜"),
    (108335, "南音榜"),
    (38623, "韩国Melon音乐榜"),
    (4673, "日本公信榜"),
    (46868, "日本SS榜"),
    (36107, "小语种热歌榜"),
    (60171, "越南语榜"),
    (60172, "泰语榜"),
]


class KugouAdapter(RankAdapter):
    """酷狗音乐适配器。"""

    platform = "kugou"

    def __init__(self, request_config: Optional[RequestConfig] = None) -> None:
        """保存请求配置（超时/重试/间隔/UA），默认用 RequestConfig()。"""
        self._req = request_config or RequestConfig()

    def list_charts(self) -> list[ChartInfo]:
        """返回酷狗音乐全部可抓榜单（55 个，来自写死的 KUGOU_CHARTS 常量）。

        调用者: services/registry.py :: list_all_charts
        副作用: 无（不联网、不打日志）。
        """
        return [
            ChartInfo(platform=self.platform, chart_key=str(rankid), chart_name=name)
            for rankid, name in KUGOU_CHARTS
        ]

    def fetch_chart(self, chart_key: str) -> list[SongRecord]:
        """抓取酷狗音乐指定榜单（/api/v3/rank/song，每页 100 条，按 total 翻页），返回 SongRecord 列表。

        调用者: services/crawler.py :: crawl_one
        映射: rank=累计序号+1（跨页连续）；title=songname（空则从 filename 拆）；
              artist=authors[].author_name 拼 "/"（空则从 filename 拆）；score=None。
        日志: 未知 chart_key / 请求失败 / errcode!=0 或结构异常打 ERROR 提示核对 KUGOU_CHARTS；
              0 条打 WARN。

        参数:
            chart_key: KUGOU_CHARTS 中的 rankid 字符串。

        返回:
            list[SongRecord]: fetched_at / batch_id 留空，由 crawler 统一补。

        抛出:
            AdapterError: chart_key 未知、请求失败或返回结构异常时。
        """
        entry = next(
            (item for item in KUGOU_CHARTS if str(item[0]) == str(chart_key)), None
        )
        if entry is None:
            MLN_LOG_ERROR(
                "酷狗未知榜单 chart_key=%s，请核对 KUGOU_CHARTS 常量（榜单可能已改名或下架）",
                chart_key,
            )
            raise AdapterError("酷狗未知榜单：%s" % chart_key)

        rankid, name = entry
        key = str(rankid)
        headers = default_headers(self._req.user_agent)

        records: list[SongRecord] = []
        total = 0
        pages = 0
        for page in range(1, MAX_PAGES + 1):
            try:
                data = fetch_json(
                    SONG_URL,
                    params={
                        "version": 8000,
                        "rankid": rankid,
                        "pagesize": PAGE_SIZE,
                        "page": page,
                        "area_code": 1,
                        "plat": 0,
                        "with_res_tag": 0,
                    },
                    headers=headers,
                    retries=self._req.retries,
                    delay=self._req.delay,
                    timeout=self._req.timeout,
                )
            except AdapterError as exc:
                MLN_LOG_ERROR(
                    "酷狗榜单 %s(rankid=%s) 第 %d 页请求失败，请核对 KUGOU_CHARTS 中的 rankid 是否已变更：%s",
                    key,
                    rankid,
                    page,
                    exc,
                )
                raise

            page_data = data.get("data") if isinstance(data, dict) else None
            if (
                not isinstance(data, dict)
                or data.get("errcode") != 0
                or not isinstance(page_data, dict)
                or not isinstance(page_data.get("info"), list)
            ):
                MLN_LOG_ERROR(
                    "酷狗榜单 %s(rankid=%s) 第 %d 页返回异常（errcode=%s），请核对 KUGOU_CHARTS：%s",
                    key,
                    rankid,
                    page,
                    data.get("errcode") if isinstance(data, dict) else "?",
                    str(data)[:200],
                )
                raise AdapterError("酷狗榜单 %s 返回异常" % key)

            pages = page
            try:
                total = int(page_data.get("total") or 0)
            except (TypeError, ValueError):
                total = 0

            info = page_data["info"]
            if not info:
                break

            for item in info:
                if not isinstance(item, dict):
                    continue
                title = str(item.get("songname") or "").strip()
                artists = [
                    str(author.get("author_name") or "").strip()
                    for author in (item.get("authors") or [])
                    if isinstance(author, dict)
                ]
                artist = "/".join(a for a in artists if a)
                filename = str(item.get("filename") or "").strip()
                if (not title or not artist) and " - " in filename:
                    parts = filename.split(" - ", 1)
                    if not artist:
                        artist = parts[0].strip()
                    if not title:
                        title = parts[1].strip()

                records.append(
                    SongRecord(
                        platform=self.platform,
                        chart_key=key,
                        chart_name=name,
                        rank=len(records) + 1,
                        title=title,
                        artist=artist,
                        score=None,
                    )
                )

            if len(records) >= total:
                break

        if not records:
            MLN_LOG_WARN(
                "酷狗榜单 %s(rankid=%s) 返回 0 条，请核对 KUGOU_CHARTS 中的 rankid 是否已变更",
                key,
                rankid,
            )
        MLN_LOG_INFO(
            "酷狗榜单 %s 抓取完成，共 %d 条（%d 页，total=%d）",
            key,
            len(records),
            pages,
            total,
        )
        return records