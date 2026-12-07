# Shadowverse: Worlds Beyond 网页版免费部署指南（Google Cloud Run + Cloudflare R2）

本方案把 `xuangallery.me` 的托管成本从 Namecheap 的 **\$102.88/年** 降到 **约 \$0/月**（在 Google Cloud Run 与 Cloudflare R2 免费额度内），并彻底解决 SSL 证书过期问题：

- **后端游戏与牌组编辑器**：Google Cloud Run（纯 Python 零外部依赖容器，打包体积 < 7 MB，空闲自动缩容到 0）
- **4,501 张高清中文卡图**：Cloudflare R2（10 GB 免费存储 + 出口流量永久 \$0），前端直连拉取，不消耗 Cloud Run 流量
- **域名与自动 HTTPS**：Cloudflare 免费 DNS + 自动续期 SSL（Namecheap 只需续费域名本身，取消 Stellar 主机）
- **多房间与个人牌组**：每位访问者自动分配独立房间（支持复制房间链接给好友联机），自建牌组永久存在浏览器 `localStorage` 中，并支持 4 位码 / `BYD1-...` 便携码跨设备互导。

---

## 第一步：把 1.57 GB 原始 PNG 卡图压缩为 WebP

在 `d:\shadowverse-reverse\shadowverse-byd` 目录执行：

```powershell
python scripts/export_r2_assets.py
```

执行完成后会在 `deploy/r2_assets/` 下生成 `card/*.webp` 与 `list/*.webp`（总体积从 **1.57 GB** 降到约 **200–300 MB**，网页与手机加载快 5 倍）。

---

## 第二步：配置 Cloudflare DNS 与 R2 图床（免费）

1. 登录 [Cloudflare Dashboard](https://dash.cloudflare.com/)，添加站点 `xuangallery.me`（选择 **Free 计划**）。
2. 按 Cloudflare 提示，回到 Namecheap → `Domain List` → `xuangallery.me` → `NAMESERVERS` 改为 `Custom DNS`，填入 Cloudflare 给出的 2 条 Nameserver（通常 5–15 分钟生效）。
   > 提醒：Namecheap 的旧 `Stellar` 主机将于 **2026-12-23** 到期，切走前若旧站还有画廊文件请先从 cPanel 备份。
3. 在 Cloudflare 左侧进入 **R2 Object Storage**：
   - 创建一个存储桶（例如 `byd-card-assets`）。
   - 进入存储桶的 **Settings → Public Access → Custom Domains**，绑定子域名 `img.xuangallery.me`（Cloudflare 会自动添加 DNS 与 HTTPS）。
   - 将本地 `deploy/r2_assets/card/` 和 `deploy/r2_assets/list/` 两个文件夹上传到存储桶根目录（使文件地址形如 `https://img.xuangallery.me/card/<hash>.webp`）。
     - 批量上传推荐使用 `rclone copy deploy/r2_assets r2:byd-card-assets --transfers 32`（因为有 4,501 个文件，用 `rclone` 约 1 分钟传完）。

---

## 第三步：在 Google Cloud Run 网页一键部署（零命令行）

1. 将 `shadowverse-byd/` 推送到你自己的 **GitHub 私有仓库**（`.dockerignore` 与 `.gcloudignore` 已自动排除 1.57 GB 图片和解包数据，只上传约 7 MB 源码与 JSON）。
2. 登录 [Google Cloud Console](https://console.cloud.google.com/run)，创建或选择一个项目并绑定结算账号。
3. 点击 **创建服务（Create Service）** → 选择 **从代码库持续部署（Continuously deploy from a repository）** → 关联刚才的 GitHub 仓库：
   - **构建类型**：Dockerfile（会自动识别根目录的 `Dockerfile`）
   - **区域**：建议 `asia-east1`（台湾）或 `us-central1`（免费额度区域）
   - **身份验证**：允许公开访问（Allow public access）
   - **容器资源与防超额上限**：
     - 内存：`512 MiB`、CPU：`1`
     - **最小实例数：`0`**（没人玩时不扣费）
     - **最大实例数：`2`**（硬上限保护，避免异常流量超额）
   - **环境变量（Variables & Secrets）**：
     - `CARD_IMG_BASE_URL` = `https://img.xuangallery.me`
     - `CARD_IMG_EXT` = `webp`
     - `ACCESS_PASSWORD` = `你自己设的访问口令`（**强烈建议设置**，小圈子口令进入，避免官方卡图被公开搜索引擎收录）
4. 点击 **创建**，等待约 2 分钟即部署完成，先打开系统分配的 `https://xxx.run.app` 验证游戏和 `/deck` 牌组编辑器正常加载。

---

## 第四步：绑定 `xuangallery.me` 自定义域名

1. 在 Google Cloud Run 控制台左侧点击 **域名映射（Domain Mappings）** → **添加映射** → 选择刚才的服务，填入 `xuangallery.me`（如需 `www.xuangallery.me` 可一并添加）。
2. 首次绑定需完成 Google Search Console 的域名 TXT 验证（复制 TXT 记录贴进 Cloudflare DNS 即可秒过）。
3. 把 Cloud Run 给出的 DNS 记录（A / AAAA 或 CNAME）填入 Cloudflare DNS（建议先设为 **仅 DNS / 灰云** 等 Cloud Run 签发完 SSL 证书后再按需开启橙云代理）。
4. 几分钟后访问 `https://xuangallery.me/`（牌桌）和 `https://xuangallery.me/deck`（牌组编辑器）即可永久免费 HTTPS 访问！

---

## 第五步：设置预算告警防意外扣费（推荐）

在 Google Cloud Console → **结算（Billing）→ 预算与提醒** 中新建每月 **\$1** 的预算提醒，也可参考官方自动停账指南：
https://docs.cloud.google.com/billing/docs/how-to/disable-billing-with-notifications
