# -*- coding: utf-8 -*-
"""
存储模块

负责 SQLite 数据库 data/rankings.db 的初始化、追加写、最新批次查询、历史趋势查询与最后更新时间读取。
被 crawler.py / analysis.py / api/routes.py 调用；rankings 表只追加不覆盖。

作者：
    @Wujee001

创建日期：2026-12-28
版本：1.0.0

许可证：内部使用，未经许可不得传播。

"""

import sqlite3
import threading
from pathlib import Path
from typing import Optional

import pandas as pd
from mlnlog import MLN_LOG_ERROR, MLN_LOG_INFO

from backend.models import SongRecord

# 追加写锁：Flask 多线程环境下防止并发写入冲突
_WRITE_LOCK = threading.Lock()


# ==============================================================================
# 常量
# ==============================================================================
DB_COLUMNS = [
    "platform",
    "chart_key",
    "chart_name",
    "rank",
    "title",
    "artist",
    "score",
    "fetched_at",
    "batch_id",
]

# 查询语句里用到的列名（每个列名都加双引号，避免 rank 等词与 SQL 关键字冲突）
_COLUMNS_SQL = ", ".join('"%s"' % col for col in DB_COLUMNS)

_CREATE_TABLE_SQL = """
CREATE TABLE IF NOT EXISTS rankings (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    platform TEXT NOT NULL,
    chart_key TEXT NOT NULL,
    chart_name TEXT NOT NULL,
    rank INTEGER NOT NULL,
    title TEXT NOT NULL,
    artist TEXT NOT NULL DEFAULT '',
    score REAL,
    fetched_at TEXT NOT NULL,
    batch_id TEXT NOT NULL
)
"""

_CREATE_INDEX_SQL = (
    "CREATE INDEX IF NOT EXISTS idx_rankings_chart_time "
    'ON rankings("platform", "chart_key", "fetched_at")'
)


# ==============================================================================
# 内部函数
# ==============================================================================
def _empty_frame() -> pd.DataFrame:
    """返回列与 rankings 表字段一致的 9 列空 DataFrame。"""
    return pd.DataFrame(columns=DB_COLUMNS)


def _connect(path: str) -> sqlite3.Connection:
    """连接 SQLite 数据库（10 秒忙等待，减少并发读写时报 locked 的概率）。"""
    return sqlite3.connect(path, timeout=10.0)


def _table_exists(conn: sqlite3.Connection) -> bool:
    """判断 rankings 表是否已存在。"""
    row = conn.execute(
        "SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = ?",
        ("rankings",),
    ).fetchone()
    return row is not None


def _query(path: str, sql: str, params: tuple = ()) -> pd.DataFrame:
    """执行 SELECT 并把结果读成 DataFrame；数据库文件或 rankings 表不存在时返回空 DataFrame。"""
    file_path = Path(path)
    if not file_path.is_file() or file_path.stat().st_size == 0:
        return _empty_frame()

    conn = _connect(str(file_path))
    try:
        if not _table_exists(conn):
            return _empty_frame()
        return pd.read_sql_query(sql, conn, params=params)
    finally:
        conn.close()


# ==============================================================================
# 对外函数
# ==============================================================================
def ensure_data_file(path: str) -> None:
    """确保 SQLite 数据库与 rankings 表存在且字段完整。

    调用者: append_records, 服务启动时
    说明: 父目录不存在自动创建；表不存在则建表；始终确保索引存在；
          表已存在时核对字段名与顺序，不一致打 ERROR 并抛 ValueError（不覆盖已有数据）。
    副作用: 可能创建目录、数据库文件、表与索引；异常时打 ERROR 并抛 ValueError。
    """
    file_path = Path(path)
    file_path.parent.mkdir(parents=True, exist_ok=True)

    conn = _connect(str(file_path))
    try:
        if _table_exists(conn):
            rows = conn.execute("PRAGMA table_info(rankings)").fetchall()
            # 跳过自增主键 id，只核对 9 个业务字段
            actual = [row[1] for row in rows if row[1] != "id"]
            if actual != DB_COLUMNS:
                MLN_LOG_ERROR(
                    "数据表字段异常：%s，期望 %s，实际 %s；请检查或备份后处理该数据库",
                    str(file_path),
                    DB_COLUMNS,
                    actual,
                )
                raise ValueError(
                    "数据表字段异常：%s（期望 %s，实际 %s）"
                    % (str(file_path), DB_COLUMNS, actual)
                )
        conn.execute(_CREATE_TABLE_SQL)
        conn.execute(_CREATE_INDEX_SQL)
        conn.commit()
    finally:
        conn.close()


def append_records(records: list[SongRecord], path: str) -> int:
    """把记录追加写入 SQLite 的 rankings 表，返回写入条数。

    调用者: services/crawler.py :: crawl_charts
    说明: 空列表直接返回 0；先 ensure_data_file；加 _WRITE_LOCK 串行写入；
          每行按 DB_COLUMNS 顺序参数化插入，score=None 存为 NULL。
    日志: INFO 写入条数。
    """
    if not records:
        return 0

    insert_sql = "INSERT INTO rankings (%s) VALUES (%s)" % (
        _COLUMNS_SQL,
        ", ".join(["?"] * len(DB_COLUMNS)),
    )
    rows = []
    for record in records:
        data = record.to_dict()
        rows.append(tuple(data.get(col) for col in DB_COLUMNS))

    with _WRITE_LOCK:
        ensure_data_file(path)
        conn = _connect(path)
        try:
            conn.executemany(insert_sql, rows)
            conn.commit()
        finally:
            conn.close()

    MLN_LOG_INFO("写入 SQLite %d 条 → %s", len(rows), path)
    return len(rows)


def load_latest(
    path: str,
    platform: Optional[str] = None,
    chart_key: Optional[str] = None,
) -> pd.DataFrame:
    """读取指定平台/榜单最新一批（最大 fetched_at 对应批次）的数据。

    调用者: api/routes.py :: get_rankings / post_chat
    说明: 数据库不存在/无数据/过滤后无数据 → 返回列同 DB_COLUMNS 的空 DataFrame；
          取过滤范围内 fetched_at 最大值对应的全部行，按 rank 升序后重置索引。
    副作用: 只读数据库，不打日志。
    """
    conditions: list[str] = []
    params: list[str] = []
    if platform is not None:
        conditions.append('"platform" = ?')
        params.append(platform)
    if chart_key is not None:
        conditions.append('"chart_key" = ?')
        params.append(str(chart_key))

    filter_sql = (" WHERE " + " AND ".join(conditions)) if conditions else ""
    if filter_sql:
        where_sql = (
            '%s AND "fetched_at" = (SELECT MAX("fetched_at") FROM rankings%s)'
            % (filter_sql, filter_sql)
        )
        all_params = params + params
    else:
        where_sql = ' WHERE "fetched_at" = (SELECT MAX("fetched_at") FROM rankings)'
        all_params = []

    sql = 'SELECT %s FROM rankings%s ORDER BY "rank", id' % (_COLUMNS_SQL, where_sql)
    df = _query(path, sql, tuple(all_params))
    if df.empty:
        return _empty_frame()
    return df.reset_index(drop=True)


def load_all_latest(path: str) -> pd.DataFrame:
    """读取全库每个 (platform, chart_key) 各自最新一批的数据。

    调用者: api/routes.py :: post_chat、services/crawler.py :: _latest_signatures（跨榜单检索/快照比较用）
    说明: 数据库不存在/无数据/异常 → 返回列同 DB_COLUMNS 的空 DataFrame；
          同一榜单取 fetched_at 最大值的行，按 platform / chart_key / rank 稳定排序。
    副作用: 只读数据库，不打日志。
    """
    sql = (
        'SELECT %s FROM rankings AS r '
        'WHERE "fetched_at" = ('
        'SELECT MAX(r2."fetched_at") FROM rankings AS r2 '
        'WHERE r2."platform" = r."platform" AND r2."chart_key" = r."chart_key") '
        'ORDER BY r."platform", r."chart_key", r."rank", r.id'
    ) % _COLUMNS_SQL
    df = _query(path, sql)
    if df.empty:
        return _empty_frame()
    return df.reset_index(drop=True)


def load_history(
    path: str,
    platform: str,
    chart_key: str,
    title: Optional[str] = None,
) -> pd.DataFrame:
    """读取某平台某榜的历史快照（可按歌名过滤），用于趋势图。

    调用者: services/analysis.py :: song_trend
    说明: 数据库不存在/无数据/异常 → 返回列同 DB_COLUMNS 的空 DataFrame；
          过滤 platform、chart_key（转 str），title 非空时按 title 精确匹配；
          按 fetched_at 升序稳定排序后重置索引。
    副作用: 只读数据库，不打日志。
    """
    sql = 'SELECT %s FROM rankings WHERE "platform" = ? AND "chart_key" = ?' % _COLUMNS_SQL
    params: list[str] = [platform, str(chart_key)]
    if title is not None:
        sql += ' AND "title" = ?'
        params.append(title)
    sql += ' ORDER BY "fetched_at", id'

    df = _query(path, sql, tuple(params))
    if df.empty:
        return _empty_frame()
    return df.reset_index(drop=True)


def load_all(path: str, batch_id: Optional[str] = None) -> pd.DataFrame:
    """读取全表数据（可按 batch_id 过滤），用于跨平台同曲对比。

    调用者: services/analysis.py :: cross_platform_compare
    说明: 数据库不存在/无数据 → 返回列同 DB_COLUMNS 的空 DataFrame；按 id 升序。
    副作用: 只读数据库，不打日志。
    """
    if batch_id is not None:
        sql = 'SELECT %s FROM rankings WHERE "batch_id" = ? ORDER BY id' % _COLUMNS_SQL
        df = _query(path, sql, (str(batch_id),))
    else:
        sql = "SELECT %s FROM rankings ORDER BY id" % _COLUMNS_SQL
        df = _query(path, sql)
    if df.empty:
        return _empty_frame()
    return df.reset_index(drop=True)


def get_last_updated(path: str) -> Optional[str]:
    """返回全表最新的 fetched_at；数据库不存在或无数据时返回 None。

    调用者: api/routes.py :: get_status
    说明: 只查 MAX(fetched_at)；返回字符串形式（YYYY-MM-DD HH:MM:SS）。
    副作用: 只读数据库，不打日志。
    """
    df = _query(path, 'SELECT MAX("fetched_at") AS "fetched_at" FROM rankings')
    if df.empty:
        return None
    value = df.iloc[0]["fetched_at"]
    if value is None or pd.isna(value) or str(value) == "":
        return None
    return str(value)
