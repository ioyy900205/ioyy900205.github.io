# 思考的痕迹

内容以 `content/*.md` 保存。每篇 Markdown 使用 `---` 包围的 JSON 元数据（title、summary、category、date、status、order）。category 可选 thoughts、reading、research、business。status 可以是「种子」「笔记」「文章」。

在仓库根目录执行 `python3 thoughts/build.py`，重新生成首页、栏目、文章与 RSS。然后提交内容及生成文件到 main，GitHub Pages 会自动部署。旧 Hugo 文章及路径保留，旧首页为 `legacy.html`。

初版文章均为 AI 协助整理的待展开问题种子，等待作者修订。

AI 技术索引从旧站 index.xml 读取文章标题、链接与日期，按主题分类。旧文章不改写、不迁移；新增公开项目在 build.py 的 PROJECTS 中维护。
