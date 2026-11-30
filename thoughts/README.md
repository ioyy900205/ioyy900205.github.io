# liuliang 的个人主页

整站由 `thoughts/build.py` 生成（仅依赖 Python 3 标准库）。在仓库根目录执行：

    python3 thoughts/build.py

然后提交到 main，GitHub Pages 会自动部署。脚本可重复运行，结果一致。**不要手工修改生成出来的 HTML**，改动会在下次构建时被覆盖。

## 每天写一点

直接在 GitHub 网页上打开 `thoughts/content/` 里的文章，点铅笔图标编辑，写完点 Commit changes。
`.github/workflows/build.yml` 会自动运行构建脚本并发布，大约 2 分钟后网站更新，不需要本地环境。

正文写法：段落之间空一行；`## 小标题`；`- 列表项`。
写成熟后把 `"status"` 从 `"种子"` 改成 `"笔记"` 或 `"文章"`，页面上的"AI 协助整理"提示会自动消失。
标了 `"draft": true` 的文章不会发布，写好后删掉这一行即可上线。

## 内容来源

- **个人信息、论文、项目**：`build.py` 顶部的 `ROLE`、`INTRO`、`PAPER`、`PROJECTS`、`TECH_PICKS`（首页精选的技术笔记）。
- **随想**：`thoughts/content/*.md`。每篇用 `---` 包围的 JSON 元数据（title、summary、category、date、status、order）。category 为 thoughts / reading / research / business；status 为「种子」「笔记」「文章」，页面上「种子」显示为「待展开」；可选 `"draft": true` 表示暂不发布。
- **技术笔记**：`thoughts/ai/articles/<slug>/index.html` 是正文的唯一来源。构建脚本从中读取标题（`<h1>`）、初稿日期（`technical-date`）和分组（返回链接的锚点），只刷新页眉、页脚、样式表与标题后缀，不改动正文。

## 生成的页面

`/`（首页）、`/thoughts/research/`、`/thoughts/ai/`、`/thoughts/notes/`（随想及各篇）、`/thoughts/about/`、`/thoughts/feed.xml`、`/sitemap.xml`。
旧地址 `/about/`、`/thoughts/thoughts/`、`/thoughts/reading/`、`/thoughts/business/` 生成为跳转页。旧 Hugo 文章（`/post/` 等）保持原样。

样式只有一个文件：`thoughts/style.css`。修改后把 `build.py` 里 `CSS` 的版本号加一，避免浏览器缓存。
