# Shadowverse: Worlds Beyond Online — 云端部署说明（`shadowverse-wb-online.com`）

本项目已全面迁移并部署至 **`https://shadowverse-wb-online.com/`**，支持两种无服务器全栈架构：

## 方案 A（当前生产环境）：Cloudflare Workers + Static Assets + Durable Objects + D1 + WebAssembly

在 Cloudflare Free 计划内即可 **\$0/月** 完整托管前后端、全部 982 卡 Rust 规则与 AI 引擎、联机房间状态与全量 3 语卡图：

- **前端页面与 13,503 张 3 语 WebP 卡图（chs / eng / jpn）**：Cloudflare **Workers Static Assets**（自动全球 CDN 分发与 HTTPS）。
- **规则与 AI 引擎（`swb_core.wasm`）**：将 `vendor/swb-core`（含内嵌压缩 `bundle.json`）编译为 `wasm32-unknown-unknown`，在 Worker 启动阶段同步实例化，0 ms 规则加载延迟。
- **实时对战与 6 位 PIN 联机房间**：Cloudflare **Durable Objects (`GameRoomDO`)** 自带 SQLite 持久化与强一致性单房间锁，完整支持 `MULLIGAN`、`AWAITING_CHOICE`、融合 `FUSE`、人机 `VS AI` 与 `Undo`。
- **牌组存档与 6 位 PIN 大厅**：Cloudflare **D1 (`shadowverse-wb-db`)**（结构见 [`cloudflare/schema.sql`](./cloudflare/schema.sql)），已完整迁移原 `xuangallery.me` 自定义皇家牌组 `usr_8baa0c7a66`（4 位代码 `BCCT`）。
- **自定义域名**：Cloudflare Worker Domains 直连 `shadowverse-wb-online.com` 与 `www.shadowverse-wb-online.com`（自动 HTTPS）。

### Cloudflare 本地构建与测试

```powershell
cd vendor\swb-core
cargo build --target wasm32-unknown-unknown --profile wasm-release --features wasm
cd ..\..
python scripts/build_cloudflare_site.py
node scripts/test_cf_worker_local.mjs
```

---

## 方案 B（备选容器部署）：Google Cloud Run（两阶段 Rust + Python 镜像）

仓库根目录的 [`Dockerfile`](./Dockerfile) 采用两阶段构建（`rust:1.85-slim` 编译 `libswb_core.so` → `python:3.12-slim` 运行 `byd_sim.server`），可通过 Cloud Run 从 GitHub 持续部署，并搭配环境变量：

- `CLOUD_MODE=1`
- `CARD_IMG_BASE_URL=https://shadowverse-wb-online.com/card_assets`
- `CARD_IMG_EXT=webp`
