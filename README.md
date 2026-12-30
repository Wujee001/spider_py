# 基于 Python 的三平台音乐排行榜爬虫与可视化分析系统

> 抓取 QQ 音乐 / 网易云音乐 / 酷狗 的公开榜单，清洗后沉淀为 SQLite 历史数据，
> 通过本地 Web 页面完成勾选抓取、榜单查看、Top10 柱状图、单曲趋势、跨平台同曲对比与 AI 榜单问答。

作者：@Wujee001 · 面向对象程序综合设计

## 功能特性

- **三平台多榜单**：QQ 音乐 23 个、网易云音乐 65 个、酷狗 55 个，共 **143 个榜单**，可自由勾选批量抓取
- **关键词筛选**：左侧勾选面板与顶部「查看榜单」下拉均支持输入关键词筛选，榜单多时快速定位
- **解耦适配器**：`backend/adapters/` 下每个平台一个独立适配器，统一继承 `RankAdapter`，新增平台只需加一个文件
- **抓取健壮性**：统一超时、重试、请求间隔与自定义 User-Agent；酷狗接口内置北京节点主域名 + 备用域名自动切换；单个榜单失败不影响其他榜单，错误汇总返回
- **多线程并发抓取**：按平台限并发（QQ/网易云各 8、酷狗 4，总线程 16），实测全量 143 榜约 6 秒完成
- **后台静默更新**：后台调度线程每 15 秒按用户当前勾选的榜单静默抓取，前端点「更新数据」直接从后端读取最新数据（不自动刷新干扰查看）；同一天内抓取结果与库中最新快照一致时跳过写库，跨日时即使榜单无变化也会补写一条当天快照（保证趋势图显示今天且避免 SQLite 膨胀）；AI 问答始终读最新库数据
- **清洗与去重**：空白规整、空标题丢弃、同榜同名去重、按名次稳定排序并连续重编号
- **SQLite 历史数据**：每次抓取追加写入 `data/rankings.db` 的 `rankings` 表（平台、榜单、名次、歌曲、歌手、分数、抓取时间、批次号），按 `(platform, chart_key, fetched_at)` 建索引
- **可视化分析**：ECharts 绘制 Top10 柱状图、单曲近 7/14/30 天按日名次趋势折线（QQ/酷狗缺失日期按需抓平台历史，网易云仅本地快照，缺失日期留空）、三平台同曲对比柱状图
- **AI 榜单问答**：基于当前榜单 + 三平台全库检索（按问题匹配歌手/歌名命中的榜单名次，并附各榜榜首速览与各榜收录歌曲数）与用户多轮对话，可问榜首、歌曲名次、某位歌手在哪些榜单上榜、各平台榜首对比、每个榜有几首歌，以及查询命中歌曲近 7 天本地快照名次变化；未配置密钥返回 402，不做本地兜底
- **统一日志**：项目自研分级日志模块 `logs/mlnlog.py`，支持彩色控制台输出与文件持久化

## 技术栈

| 层次 | 技术 |
|---|---|
| 后端 | Python 3.12、Flask、requests、pandas、PyYAML |
| 前端 | Vue 3、Vite、ECharts、axios、marked、DOMPurify |
| 数据存储 | SQLite 数据库（`data/rankings.db`，Python 标准库 `sqlite3`） |
| 日志 | 自研分级日志 `logs/mlnlog.py` |
| 大模型 | OpenAI 兼容 `/chat/completions`（默认 xKiro，可替换） |
| 测试 | pytest |

## 系统架构

```mermaid
flowchart LR
    U[浏览器页面<br/>Vue3 + ECharts] -->|/api/*| F[Flask 蓝图<br/>backend/api/routes.py]
    F --> R[registry<br/>适配器注册表]
    R --> A1[QQ 适配器]
    R --> A2[网易云适配器]
    R --> A3[酷狗适配器]
    A1 & A2 & A3 --> B[带重试的 JSON 请求<br/>adapters/base.py]
    F --> C[crawler<br/>并发抓取编排]
    SC[scheduler<br/>每 15 秒静默更新] --> C
    C --> D[cleaner<br/>清洗去重]
    D --> S[storage<br/>SQLite 写入 / 查询]
    F --> AN[analysis<br/>统计 / 对比 / 趋势]
    F --> I[chat<br/>大模型榜单问答]
    AN --> S
    I --> S
```

**数据流**：前端勾选榜单 → `POST /api/selection` 同步给后台调度器 → 调度器按勾选并发抓取（`ThreadPoolExecutor` + 分平台限流）→ `cleaner` 清洗 → 与库中最新快照比较：同一天内数据未变化则跳过写库，跨日时即使无变化也补写当天快照 → 前端点「更新数据」时 `GET /api/status` + `GET /api/rankings` 读取最新数据；AI 问答直接读取最新库数据。`POST /api/crawl` 仍保留为手动立即抓取接口。

趋势图通过 `GET /api/trend` 读取按歌名+歌手过滤的本地快照；QQ/酷狗在近 30 天内缺失日期按需查询平台历史榜单并合并返回，网易云仅展示本地快照。

## 目录结构

```text
spider_py/
├─ run.py                       # 启动入口：创建 Flask 应用、启动后台调度线程、打开浏览器
├─ requirements.txt             # Python 依赖
├─ .env.example                 # 大模型配置模板（真实密钥写在本机 .env）
├─ backend/
│  ├─ app.py                    # create_app()：配置、日志、蓝图、静态页托管
│  ├─ config.py                 # 配置加载（默认值 + YAML + .env/环境变量）
│  ├─ models.py                 # ChartInfo / SongRecord / CrawlResult
│  ├─ adapters/                 # base + qq / netease / kugou 三个平台适配器
│  ├─ api/routes.py             # 8 个 REST 接口
│  └─ services/                 # registry / crawler / scheduler / cleaner / storage / analysis / chat
├─ frontend/
│  └─ src/
│     ├─ App.vue                # 页面骨架与状态调度
│     ├─ api/client.js          # 接口请求封装
│     └─ components/            # 更新栏、榜单选择、表格、柱状图、趋势、对比、AI 问答
├─ config/config.example.yaml   # 配置模板（复制为 config/config.yaml 本地使用）
├─ data/rankings.db             # SQLite 数据库（不入库）
├─ logs/mlnlog.py               # 分级日志模块 + 运行日志（日志文件不入库）
├─ docs/                        # 架构说明与函数清单
└─ tests/                       # pytest 测试
```

## 快速开始

环境要求：conda 环境 `spider`（Python 3.12）、Node.js 22 / npm 10。

```cmd
conda activate spider
pip install -r requirements.txt

cd frontend
npm install
npm run build
cd ..

python run.py
```

启动后自动打开 <http://127.0.0.1:5000>。前端开发时也可另开终端执行 `cd frontend && npm run dev`（Vite 已代理 `/api` 到 5000 端口）。

运行测试：

```cmd
conda activate spider
pytest -q
```

## 配置说明

配置优先级：**系统环境变量 / `.env` > `config/config.yaml` > 内置默认值**。

| 配置项 | 默认值 | 说明 |
|---|---|---|
| `server.host` / `server.port` | `127.0.0.1` / `5000` | 本地监听地址与端口 |
| `server.auto_open` | `true` | 启动后自动打开浏览器 |
| `storage.data_file` | `data/rankings.db` | SQLite 数据库文件路径 |
| `log.level` / `log.file` | `INFO` / `logs/mln_spider.log` | 日志级别与文件 |
| `scheduler.enabled` / `scheduler.interval` | `true` / `15` | 是否启用后台静默更新，以及每轮抓取结束后的等待秒数 |
| `request.timeout` / `retries` / `delay` | `10` / `3` / `0.5` | 请求超时、重试次数、请求间隔（秒） |
| `llm.api_key` / `llm.base_url` / `llm.model` | 空 / xKiro / `qwen/qwen3.7-flash:free` | 大模型接口配置 |

### 大模型密钥安全配置

真实 API Key **不要**写进 `config/config.yaml`、`.env.example` 或任何源码，只放在项目根目录的本地 `.env` 文件（已被 `.gitignore` 忽略）：

```cmd
copy .env.example .env
```

然后编辑 `.env`：

```dotenv
LLM_API_KEY=你的真实密钥
LLM_BASE_URL=https://api.xkiro.com/v1
LLM_MODEL=qwen/qwen3.7-flash:free
LLM_TIMEOUT=30
```

- 后端读取 `.env` 后在服务端调用大模型，前端与接口响应都不会接触或返回密钥
- 未配置 `LLM_API_KEY` 时问答接口直接返回 `402` 错误（`{"error": "未配置大模型密钥…"}`），不降级、不编造回答
- 接口为 OpenAI 兼容格式，更换服务商只需改 `.env` 中的 `LLM_BASE_URL` 与 `LLM_MODEL`；上游鉴权/额度/限流错误会原样映射状态码并返回错误信息

## 接口一览

| 方法 | 路径 | 参数 | 作用 |
|---|---|---|---|
| GET | `/api/charts` | 无 | 三平台全部榜单列表 `{charts, total}` |
| POST | `/api/selection` | `{"charts": ["qq:hot"]}` | 同步当前勾选给后台调度器，勾选变化时立即按新勾选抓取一轮 |
| POST | `/api/crawl` | `{"charts": ["qq:hot"]}` | 手动立即抓取所选榜单并写入 SQLite（保留接口） |
| GET | `/api/rankings` | `platform`, `chart_key` | 某榜最新一批数据与统计摘要 |
| GET | `/api/trend` | `platform`, `chart_key`, `title`, `artist?`, `days?` | 单曲近 days 天（默认 7）按日名次序列；传 `artist` 时按歌名+歌手匹配避免同名串数据；QQ/酷狗近 30 天缺失日期按需抓平台历史，网易云仅本地快照；返回 `note` 与每点 `source`（local/history/null） |
| GET | `/api/compare` | `batch_id?`, `min_platforms?` | 跨平台同曲对比（默认至少 2 个平台） |
| GET | `/api/status` | 无 | 最新数据更新时间 + 后台调度状态 `{last_updated, scheduler}` |
| POST | `/api/chat` | `{"platform","chart_key","messages":[{"role":"user","content":"..."}]}` | 当前榜单 + 全库检索的多轮问答 |

示例：

```cmd
curl "http://127.0.0.1:5000/api/charts"
curl "http://127.0.0.1:5000/api/rankings?platform=qq&chart_key=hot"
curl "http://127.0.0.1:5000/api/trend?platform=qq&chart_key=hot&title=%E6%88%91%E4%B8%8D%E9%9A%BE%E8%BF%87&artist=%E5%AD%99%E7%87%95%E5%A7%BF&days=7"
curl -X POST "http://127.0.0.1:5000/api/chat" -H "Content-Type: application/json" -d "{\"platform\":\"qq\",\"chart_key\":\"hot\",\"messages\":[{\"role\":\"user\",\"content\":\"榜首是谁？\"}]}"
curl -X POST "http://127.0.0.1:5000/api/crawl" -H "Content-Type: application/json" -d "{\"charts\":[\"qq:hot\"]}"
```

## 数据、日志与测试

- **数据表字段**：`rankings` 表含自增主键 `id` 与业务字段 `platform, chart_key, chart_name, rank, title, artist, score, fetched_at, batch_id`
- **日志**：`logs/mln_spider.log`，记录抓取开始/结束、单榜失败、清洗结果、写入条数、问答调用情况
- **测试**：`tests/` 覆盖清洗、存储、分析、历史回填、全库检索、问答、接口层与调度器状态，共 22 个用例

## 说明与边界

- 仅抓取各平台公开榜单接口，不做登录态、付费曲目或代理池
- 网易云无公开历史榜单接口，其趋势图只基于本地历史快照；QQ 周榜按周更新，近 7 天通常只落到 1 个更新日
- 仅本机运行（`127.0.0.1`），后台静默更新随 `python run.py` 进程启动，关闭程序即停止
- 可视化全部使用 ECharts，未使用 matplotlib

更多设计细节见 [`docs/ARCHITECTURE.txt`](docs/ARCHITECTURE.txt) 与 [`docs/functions.txt`](docs/functions.txt)。