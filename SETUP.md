# my-ltx-hub 一键推送脚本（Windows PowerShell）

你只需提供 GitHub Personal Access Token（PAT），脚本自动完成：配置 origin → 推送 main → 触发 workflow（可选）→ 输出 Cloudflare Pages 绑定信息。

## 获取 PAT（1 分钟）

1. 打开 https://github.com/settings/tokens/new
2. Note 填 `my-ltx-hub`，Expiration 选 `90 days` 或 `No expiration`
3. 勾选 **repo**（全部子项）与 **workflow**（如需手动同步按钮）
4. 点 `Generate token`，复制那串 `ghp_...`

## 推送

在 PowerShell 中执行（把 `粘贴你的TOKEN` 换掉）：

```powershell
$env:GH_TOKEN = '粘贴你的TOKEN'
cd 'C:\Users\Administrator\Desktop\D老师\my-ltx-hub'
git remote remove origin 2>$null
git remote add origin "https://lanlande:$env:GH_TOKEN@github.com/ilanlande/my-ltx-hub.git"
git push -u origin main
git remote set-url origin https://github.com/ilanlande/my-ltx-hub.git
```

推送成功后去 Cloudflare Pages 绑定仓库，见 README.md 第 2-3 步。

## 可选：给 Pages 的手动同步按钮配 token

```powershell
$body = @{name='GITHUB_TOKEN'; value=$env:GH_TOKEN} | ConvertTo-Json
Invoke-RestMethod -Method Post -Uri "https://api.github.com/repos/ilanlande/my-ltx-hub/actions/workflows/sync.yml/dispatches" -Headers @{Authorization="Bearer $env:GH_TOKEN"; 'User-Agent'='my-ltx-hub'; Accept='application/vnd.github+json'} -Body $body
```
