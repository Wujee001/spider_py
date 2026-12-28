# music_rank · 三平台音乐排行榜爬虫

抓取 QQ音乐 / 网易云音乐 / 酷狗 的榜单数据，清洗后存 CSV，本地网页上勾选榜单、点按钮更新、看表格和 ECharts 图表。

## 形态

- 后端：Flask（`backend/`），REST 接口 `/api/*`
- 前端：Vue3 + Vite + ECharts（`frontend/`），背景图 `frontend/src/assets/bg.png`
- 入口：根目录 `run.py`，启动 Flask 并自动打开 `http://127.0.0.1:5000`
- 存储：`data/rankings.csv`（追加写，历史趋势靠多次抓取累积）

## 环境

- conda 环境 `spider`（Python 3.12.16）
- node v22.23.2 / npm 10.9.8

## 安装

```cmd
conda activate spider
pip install -r requirements.txt

cd frontend
npm install
npm run build
```

## 运行

```cmd
conda activate spider
python run.py
```

开发前端时可另开终端 `cd frontend && npm run dev`（vite 代理 /api 到 5000）。

## 目录说明

| 路径 | 作用 |
|---|---|
| `run.py` | 启动入口 |
| `backend/` | Flask 应用、适配器、服务层 |
| `frontend/` | Vue3 前端工程 |
| `config/` | 配置模板（`config.yaml` 本地生成，不入库） |
| `data/` | `rankings.csv` 历史数据（不入库） |
| `logs/` | `mlnlog.py`（项目分级日志模块，原样使用）+ 运行日志 |
| `docs/` | `ARCHITECTURE.txt` / `functions.txt` |
| `tests/` | pytest 测试 |

## 接口

| 方法 | 路径 | 作用 |
|---|---|---|
| GET | `/api/charts` | 三家可抓榜单列表 |
| POST | `/api/crawl` | 按勾选榜单抓取，返回 batch_id / fetched_at |
| GET | `/api/rankings` | 最新一批榜单数据 |
| GET | `/api/trend` | 单曲历史名次 |
| GET | `/api/compare` | 跨平台同曲对比 |
| GET | `/api/status` | 最新更新时间 |

## 进度

当前为骨架阶段：函数全部是占位（`raise NotImplementedError`），待逐函数商谈后实现。