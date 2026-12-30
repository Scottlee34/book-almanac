# 书目年鉴交接说明

解压后直接打开 annual.html。其余四个 HTML（含 oxford.html）是兼容旧入口的副本。页面自带数据，访问外部来源才需要联网。

在解压目录运行 python build_oxford.py 可重新生成五个 HTML。请先备份修改，脚本会覆盖这些页面。请在源文件中修改以保留成果。

- awards-base.txt 包含原来的 12 个奖项数据与基础网页模板。
- build_oxford.py 合并数据、注入界面和筛选逻辑，另含少量手工补录的书籍。
- oxford-source.json 和 oxford-more.txt 保存牛津书目与中文摘要。
- oxford-notes.json 存放牛津年评文章的中文导读，页面已不再显示文章目录，仅作留存。
- pub-years.json 按原文书名记录奖项与年评书目的出版年。书评与研讨会书目的出版年直接写在 extra-books.json 的 pub_year。
- ywcct-meta.json 是 Crossref 元数据快照。脚本按排序后的文章序号和参考文献序号关联书目，更新快照前请先按 DOI 建立稳定映射并核对书名，防止错位。

当前网站共 1218 本书，1235 条记录，其中 624 条来自 extra-books.json（以 2024–2026 年期刊书评与书评研讨会为主）。牛津年评为综述选录，含 166 本，按综述卷年编排。页面不再单列年评目录，元数据中的 589 篇文章有 42 篇关联了书卡。仅有引用不代表获奖或得到推荐。早期 PROSE 数据仍不完整。

## 出版年

书卡作者名下方标“出版于 某年”，左上角的年份仍是获奖或书评年份，两者不要混用。

- 出版年取该书首版纸本的年份。网络版早于纸本时以纸本为准，译本取译本的出版年，不取原著的。
- 数值直接写年份。多卷本或再版书可写一句完整的说明，如“1930 年起分卷出版”，页面会照原文显示。
- 查不到时填 null，不要用获奖年份代替。
- 新书录入时漏填 pub_year，或与 pub-years.json 里的年份不一致，脚本会报错并停止。

## 来源分类与新书录入

页面可按来源筛选：奖项、书评与综述（含牛津年评）、研讨会。某一类没有书时，按钮不显示。

来自书评、综述或研讨会的书写进 extra-books.json，再运行 python build_oxford.py。每条格式如下，note、book_url、classic 可省略，其余必填（pub_year 查不到时填 null，书卡会显示“出版年待查”）：

```json
[{
  "topic": "科学哲学",
  "zh": "中文书名",
  "title": "原文书名",
  "author": "作者",
  "pub_year": 2025,
  "summary": "中文摘要",
  "note": "推荐理由",
  "book_url": "书籍资料网址",
  "fields": ["科学哲学", "哲学"],
  "classic": false,
  "sources": [
    {"kind": "研讨会", "source": "期刊名", "year": 2026, "url": "研讨会网址"},
    {"kind": "书评", "source": "期刊名", "year": 2025, "url": "书评网址"}
  ]
}]
```

一本书只写一条，多个来源都列在 sources 里，书卡按最近的来源年份归年。kind 只能是 书评、综述 或 研讨会。“研讨会”包括期刊的书评研讨专辑（Book Symposium）。year 是书评发表或研讨会举办的年份。fields 须使用页面上已有的领域名称。原文书名与已有记录完全一致时，各来源会一起显示在书卡左上角。

## 各来源的录入约定

- zbMATH Open 的评论不标发表日期，year 填 zbMATH 记录的书籍年份。
- Zeitschrift für philosophische Forschung 上由作者概要（Précis）加几篇评论组成的一组文章，算一次研讨会，链接指向作者概要。单篇书评仍记为书评。
- Phronesis 的 Book Notes，以及 Zeitschrift für philosophische Forschung 2024–2025 年合并刊出的 Buchbesprechungen，公开目录不列所评书名，因此没有收录。
- 日文书的 topic 以“日语 ·”开头，法、德、意文书同理。
