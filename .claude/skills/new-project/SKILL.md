---
name: new-project
description: 建立新專案的標準流程。當使用者要開新專案、初始化 repo、或說「開一個新的 X 專案」時使用。涵蓋資料夾命名、uv 初始化、git 與 GitHub（預設 private repo）。
---

# 建立新專案

把專案名稱記為 `<name>`，照下列步驟做。

## 1. 資料夾

建立與專案同名的資料夾 `<name>/`，之後都在裡面作業。

## 2. Python 初始化

```bash
cd <name>
uv init
```

需要虛擬環境時再 `uv venv`。

## 3. 版本控制

```bash
git init
git add -A && git commit -m "chore: initial commit"
```

## 4. GitHub

- repo 名稱與資料夾同名 `<name>`。
- **預設 private**——除非我明確說要 public。

```bash
gh repo create <name> --private --source=. --remote=origin --push
```

沒有 `gh` 時，改用 GitHub MCP 工具建立 repo，再 `git push -u origin main`。

## 完成後

回報 GitHub repo 連結與本機路徑。
