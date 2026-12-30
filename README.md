# マテ葉椎

水辺、街の隙間。観察と実験の個人アーカイブ。
https://matebashii.github.io/

## 記事の書き方

`articles/` の中にMarkdownファイルを作るだけです。ファイル名がそのままURLになります（例: `articles/2027-01-26-banshu.md` → `2027-01-26-banshu.html`）。

```markdown
---
title: 盤洲干潟、冬
date: 2027-01-26
category: 雑識
tags: 干潟, 輪行
place: 盤洲干潟（木更津市）
---

干潟に着いたのは昼前だった。

本文をここに書く。段落は空行で分ける。
```

- `category` は 雑識 / 断片 / 試作 のいずれか
- `tags` はカンマ区切り（省略可）
- `place` は記事末尾の「参照・メモ」に表示（省略可）
- `description` を書くと検索・共有時の説明文になる（省略時は本文冒頭から自動生成）
- 見出しは `##`、リストは `- `、強調は `**太字**`、リンクは `[文字](URL)`、画像は `![説明](画像ファイル名)`、引用は `> `

## 更新（生成）

```bash
python3 build.py
```

記事ページ・トップ（index.html）・タグ索引（tags.html）・RSS（feed.xml）が自動生成されます。追加のインストールは不要です（Python標準ライブラリのみ）。

## 公開

生成されたファイルと記事ファイル（articles/*.md）をGitHubにpushすると、GitHub Pagesに反映されます。

```bash
git add -A
git commit -m "記事を追加"
git push
```

Museに「記事を公開して」と頼む形でも構いません。
