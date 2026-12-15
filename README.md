# AI Skills Radar V0.3 · AI 生态园 / Public Edition

公开 AI 技术情报与科普平台。直接打开 `index.html` 即可离线查看内置快照；GitHub Pages 优先加载 `data/snapshot.json`。

## 数据说明
- 最新榜单核对日期 2026-12-15：Skills.sh 首页 https://www.skills.sh/ ，审计 https://www.skills.sh/audits ，Matt Pocock 仓库页 https://www.skills.sh/mattpocock/skills 。77 个可核对名次，部分安装量缺失（显示 —），第48名起审计页和首页部分名次不一致，以首页可见名次为准；不补造隐藏名次。安装量保留原显示精度；不是唯一用户数或全平台使用量。
- 完整 TOP 100 历史归档日期 2026-10-18：SkillSignal https://skill-signal.org/rankings/all-time ，原始数据 Best Skills by Linkly AI 的 Skills.sh 社区导出，CC BY 4.0 https://creativecommons.org/licenses/by/4.0/ 。本项目保留名次、名称、来源、安装量，增加编辑分类与资源链接；未复制其评述。不是今日榜单。
- 38 篇原创中文入门课程，覆盖 8 大知识领域，附实践练习与参考链接；目录为精选而非所有 AI 技术或产品。Agent、模型、工具和 MCP 均为候选目录，能力、价格与兼容性待实测。
- 公开审计标签不是本站安全认证。禁止自动运行第三方 Skill 脚本。

## 发布 GitHub Pages
1. 创建独立公开仓库 `ai-skills-radar`，默认分支 `main`，只上传本公开脱密包中的文件（包括隐藏的 `.github`）。
2. Settings → Pages → Build and deployment → Source 选择 GitHub Actions；确认工作流允许写入仓库。
3. Actions → Refresh public Skills Radar snapshot → Run workflow。每6小时计划尝试更新。工作流会在采集失败时保留旧数据，标记失败并尝试部署有效快照。
4. 默认使用公开网页，只有能核对完整100名时才替换最新快照。Skills.sh 官方 API 需要 Vercel OIDC 认证（https://www.skills.sh/docs/api）；`scripts/update.py` 支持从授权运行环境读取短期 `VERCEL_OIDC_TOKEN`，不内置凭据，也不假设 GitHub Actions 自动获得此 token。正式自动认证集成尚未完成。
5. 上线后核验工作流、站点链接、来源使用条款与历史归档授权。没有部署时，所有内容均为离线快照。

## 本地测试
`python -m http.server 8000` 后访问 localhost:8000；`python scripts/update.py` 会尝试联网更新，失败不会覆盖有效榜单。

## 保密
不接入私人账户、实际工程、内部资料、私人链接或密钥。仅使用公开资料与合成数据；参阅 PUBLIC_DATA_POLICY.md。发布前审查仓库历史及所有文件。
