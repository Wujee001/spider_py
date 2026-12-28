# -*- coding: utf-8 -*-
"""
网易云音乐榜单适配器

调用网易云音乐榜单公开接口（api/toplist、api/playlist/detail），把返回数据映射成 SongRecord。
榜单清单写死在 NETEASE_CHARTS 常量，chart_key 直接用 playlist id；实测无需加密参数。

作者：
    @Wujee001

创建日期：2026-12-28
版本：1.0.0

许可证：内部使用，未经许可不得传播。

"""

from typing import Optional

from mlnlog import MLN_LOG_ERROR, MLN_LOG_INFO, MLN_LOG_WARN

from backend.adapters.base import AdapterError, RankAdapter, default_headers, fetch_json
from backend.config import RequestConfig
from backend.models import ChartInfo, SongRecord

# ==============================================================================
# 接口常量（实测 2026-12-28）
# ==============================================================================
DETAIL_URL = "https://music.163.com/api/playlist/detail"
REFERER = "https://music.163.com/"

# ==============================================================================
# 榜单清单（实测自 api/toplist，写死；变更时只改这里）
# (playlist_id, chart_name) —— chart_key 即 playlist_id 的字符串形式
# ==============================================================================
NETEASE_CHARTS: tuple[tuple[int, str], ...] = (
    (19723756, "飙升榜"),
    (3779629, "新歌榜"),
    (2884035, "原创榜"),
    (3778678, "热歌榜"),
    (71384707, "网易云古典榜"),
    (1978921795, "网易云电音榜"),
    (991319590, "网易云中文说唱榜"),
    (18663724097, "原创潜力榜"),
    (18512097939, "荣耀音乐热歌榜"),
    (18478568150, "小天才热歌榜"),
    (18176153161, "实时分享榜"),
    (14028249541, "网易云全球说唱榜"),
    (13372522766, "潮流风向榜"),
    (12911403728, "音乐合伙人推荐榜"),
    (12911589513, "音乐合伙人热歌榜"),
    (12911619970, "音乐合伙人留名榜"),
    (12911379734, "音乐合伙人高分新歌榜"),
    (12768855486, "音乐合伙人高分榜"),
    (5453912201, "黑胶VIP爱听榜"),
    (71385702, "网易云ACG榜"),
    (745956260, "网易云韩语榜"),
    (180106, "UK排行榜周榜"),
    (60198, "美国Billboard榜"),
    (3812895, "Beatport全球电子舞曲榜"),
    (21845217, "KTV唛榜"),
    (60131, "日本Oricon榜"),
    (2809513713, "网易云欧美热歌榜"),
    (2809577409, "网易云欧美新歌榜"),
    (27135204, "法国 NRJ Vos Hits 周榜"),
    (3001835560, "网易云ACG动画榜"),
    (3001795926, "网易云ACG游戏榜"),
    (3001890046, "网易云ACG VOCALOID榜"),
    (5059644681, "网易云日语榜"),
    (5059633707, "网易云摇滚榜"),
    (5059642708, "网易云国风榜"),
    (5338990334, "潜力爆款榜"),
    (5059661515, "网易云民谣榜"),
    (6688069460, "听歌识曲榜"),
    (6723173524, "网络热歌榜"),
    (6732051320, "俄语榜"),
    (6732014811, "越南语榜"),
    (6886768100, "中文慢摇DJ榜"),
    (6939992364, "俄罗斯top hit流行音乐榜"),
    (7095271308, "泰语榜"),
    (7356827205, "BEAT排行榜"),
    (7325478166, "星云榜VOL.31 翁杰新专来袭，愿我们拥有广阔的天地！"),
    (7603212484, "LOOK直播歌曲榜"),
    (7775163417, "赏音榜"),
    (7785123708, "黑胶VIP新歌榜"),
    (7785066739, "黑胶VIP热歌榜"),
    (7785091694, "黑胶VIP爱搜榜"),
    (8246775932, "实时热度榜"),
    (8661209031, "乐夏榜"),
    (8703179781, "特斯拉车友爱听榜"),
    (8703052295, "理想车友爱听榜"),
    (8702582160, "比亚迪车友爱听榜"),
    (8703220480, "蔚来车友爱听榜"),
    (8702982391, "极氪车友爱听榜"),
    (8532443277, "蛋仔派对听歌榜"),
    (9651277674, "AI歌曲榜"),
    (10131772880, "昊铂车友爱听榜"),
    (10162841534, "埃安车友爱听榜"),
    (12225155968, "欧美R&B榜"),
    (12344472377, "黑胶VIP限免榜"),
    (12717025277, "吉利车友爱听榜"),
)


class NeteaseAdapter(RankAdapter):
    """网易云音乐适配器。"""

    platform = "netease"

    def __init__(self, request_config: Optional[RequestConfig] = None) -> None:
        """保存请求配置（UA / 超时 / 重试 / 间隔），不传则用默认值。

        调用者: services/registry.py :: get_adapters
        """
        self._req = request_config or RequestConfig()

    def list_charts(self) -> list[ChartInfo]:
        """返回网易云音乐全部可抓榜单（65 个，来自写死的 NETEASE_CHARTS，不联网）。

        调用者: services/registry.py :: list_all_charts
        key 规则: chart_key 即 playlist_id 的字符串形式（纯数字）。

        返回:
            list[ChartInfo]: 每项 platform="netease"，每次返回新列表。
        """
        return [
            ChartInfo(
                platform=self.platform,
                chart_key=str(playlist_id),
                chart_name=chart_name,
            )
            for playlist_id, chart_name in NETEASE_CHARTS
        ]

    def fetch_chart(self, chart_key: str) -> list[SongRecord]:
        """抓取网易云音乐指定榜单（api/playlist/detail?id=，一次返回整榜），返回 SongRecord 列表。

        调用者: services/crawler.py :: crawl_one
        映射: rank=数组下标+1；title=track.name；artist=artists[].name 拼 "/"；score=track.score（0–100）。
        日志: 未知 chart_key / 请求失败 / 返回异常或 code!=200 打 ERROR 提示核对 NETEASE_CHARTS；
              榜名不一致或 0 条打 WARN。

        参数:
            chart_key: NETEASE_CHARTS 中的 playlist id 字符串。

        返回:
            list[SongRecord]: fetched_at / batch_id 留空，由 crawler 统一补。

        抛出:
            AdapterError: chart_key 未知、请求失败或返回结构异常时。
        """
        entry = next(
            (item for item in NETEASE_CHARTS if str(item[0]) == str(chart_key)), None
        )
        if entry is None:
            MLN_LOG_ERROR(
                "网易云未知榜单 chart_key=%s，请核对 NETEASE_CHARTS 常量（榜单可能已改名或下架）",
                chart_key,
            )
            raise AdapterError("网易云未知榜单：%s" % chart_key)

        playlist_id, name = entry
        key = str(playlist_id)
        headers = default_headers(self._req.user_agent)
        headers["Referer"] = REFERER

        try:
            data = fetch_json(
                DETAIL_URL,
                params={"id": playlist_id},
                headers=headers,
                retries=self._req.retries,
                delay=self._req.delay,
                timeout=self._req.timeout,
            )
        except AdapterError as exc:
            MLN_LOG_ERROR(
                "网易云榜单 %s(id=%s) 请求失败，请核对 NETEASE_CHARTS 中的 playlist id 是否已变更：%s",
                key,
                playlist_id,
                exc,
            )
            raise

        if (
            not isinstance(data, dict)
            or data.get("code") != 200
            or not isinstance(data.get("result"), dict)
        ):
            MLN_LOG_ERROR(
                "网易云榜单 %s(id=%s) 返回异常（code=%s），请核对 NETEASE_CHARTS：%s",
                key,
                playlist_id,
                data.get("code") if isinstance(data, dict) else "?",
                str(data)[:200],
            )
            raise AdapterError("网易云榜单 %s 返回异常" % key)

        result = data["result"]

        remote_name = str(result.get("name") or "")
        if remote_name and " ".join(remote_name.split()) != " ".join(name.split()):
            MLN_LOG_WARN(
                "网易云榜单 %s 平台显示名为「%s」，与常量「%s」不一致，请更新 NETEASE_CHARTS",
                key,
                remote_name,
                name,
            )

        tracks = result.get("tracks") or []
        records: list[SongRecord] = []
        for index, track in enumerate(tracks):
            if not isinstance(track, dict):
                continue
            artists = [
                str(artist.get("name") or "")
                for artist in (track.get("artists") or track.get("ar") or [])
                if isinstance(artist, dict)
            ]
            score: Optional[float] = None
            raw_score = track.get("score")
            if raw_score is not None and raw_score != "":
                try:
                    score = float(raw_score)
                except (TypeError, ValueError):
                    score = None

            records.append(
                SongRecord(
                    platform=self.platform,
                    chart_key=key,
                    chart_name=name,
                    rank=index + 1,
                    title=str(track.get("name") or ""),
                    artist="/".join(name_ for name_ in artists if name_),
                    score=score,
                )
            )

        if not records:
            MLN_LOG_WARN(
                "网易云榜单 %s(id=%s) 返回 0 条，请核对 NETEASE_CHARTS 中的 playlist id 是否已变更",
                key,
                playlist_id,
            )
        MLN_LOG_INFO("网易云榜单 %s 抓取完成，共 %d 条", key, len(records))
        return records
