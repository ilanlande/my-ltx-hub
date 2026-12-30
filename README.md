# my-ltx-hub

基于 [DowenAI/jasna-ltx-site](https://github.com/DowenAI/jasna-ltx-site) 搭建的个人独立资源站，静态站 + Cloudflare Pages Functions + GitHub Actions 定时同步。

## 目录结构

```
my-ltx-hub/
├── index.html                   # 纯前端单页应用（搜索/过滤/排序/下载联动/评论）
├── css/style.css                # 暗黑设计系统
├── js/app.js                    # 检索、交互与下载引擎
├── data/movies.json             # 核心作品数据库
├── data/subtitles.json          # 字幕数据
├── data/subtitle-checked.json   # 字幕已查记录
├── data/sync-health.json        # 抓取熔断/健康状态
├── scripts/sync_javdb.py        # GitHub Actions 实际运行的数据同步脚本
├── functions/api/               # Cloudflare Pages Functions（评论/投稿/反馈/图片代理/XDown 等）
├── .github/workflows/sync.yml   # 每 30 分钟自动巡检 + 熔断退避 + 自动提交
├── wrangler.toml.example        # Pages 项目名与 KV 绑定示例（不参与 Cloudflare 自动构建）
├── package.json.example         # 仅本地 wrangler 手动部署用示例（不参与 Cloudflare 自动构建）
├── _headers / _routes.json      # 缓存头与 /api/* 路由
├── xdown/ / tv/ / dl/           # 配套下载页、电视订阅、APK
└── README.md
```

## 部署步骤

### 1. 推送到 GitHub

```bash
git init
git add .
git commit -m "feat: init my-ltx-hub from jasna-ltx-site"
git branch -M main
git remote add origin https://github.com/ilanlande/my-ltx-hub.git
git push -u origin main
```

### 2. Cloudflare Pages 绑定（免费）

1. 打开 https://dash.cloudflare.com/ → **Workers 和 Pages** → **创建** → **Pages** → **连接到 Git**。
2. 选择 `ilanlande/my-ltx-hub`。
3. 构建配置（关键，别让 Cloudflare 自动跑 `npx wrangler deploy`）：
   - **框架预设**：`None`
   - **构建命令**：留空
   - **部署命令**：留空
   - **根目录（构建输出目录）**：`.`（一个点）
   - 仓库里**没有 `package.json`、没有 `wrangler.toml`**（只有 `package.json.example` 和 `wrangler.toml.example` 两个示例文件），Cloudflare Pages 按纯静态站 + Pages Functions 直接发布。
4. 点「保存并部署」，得到 `https://my-ltx-hub.pages.dev`（或带随机后缀）。

### 3. 绑定自己的 KV（评论/投稿/反馈功能需要）

1. Cloudflare 控制台 → **Workers 和 KV** → **KV** → **创建命名空间**，名字随意如 `my-ltx-hub-kv`。
2. 进入刚创建的 Pages 项目 → **设置** → **函数** → **KV 命名空间绑定**：
   - 变量名：`LTX_KV`
   - KV 命名空间：选刚创建的那个
3. 保存后重新部署一次；或在 Pages 设置里配置环境变量。

### 4. 手动同步按钮（可选）

设置 GitHub Actions secret `GITHUB_TOKEN`（fine-grained PAT，只给 `ilanlande/my-ltx-hub` 的 Actions: write 权限），再在 Pages → 设置 → 环境变量（Functions）添加同名 `GITHUB_TOKEN`，页面上的「立即同步」按钮即可触发 workflow。不配也能靠 `.github/workflows/sync.yml` 每 30 分钟自动同步。

## 已改成你自己的占位

- `functions/api/sync.js`：仓库改为 `ilanlande/my-ltx-hub`
- `wrangler.toml.example`：项目名 `my-ltx-hub`，KV ID 留空待填自己的（故意不叫 `wrangler.toml`，避免触发 Workers deploy）
- `package.json`：项目名与 deploy 脚本改为 `my-ltx-hub`
- `tv/all.json`：内链改为 `https://my-ltx-hub.pages.dev/...`
- `.github/workflows/sync.yml`：工作流名称改为 `自动更新 my-ltx-hub 数据`
