# 新版 CLAUDE.md 怎麼寫（Opus 5 / Sonnet 5 / Fable 5）

2026 年 7 月，Claude Code 團隊的 Thariq Shihipar 發文說明：他們替新模型
**移除了超過 80% 的 Claude Code system prompt，coding evals 沒有可測量的退步**。
原因是——舊 system prompt 裡大量的限制，其實是為了「兜住」舊模型行為的護欄；
Claude 5 世代已經不需要了。

同一套邏輯適用在你自己的 **CLAUDE.md、skills**。核心從「寫護欄」變成「設計介面」：
給模型清楚的目標和好用的工具，而不是一長串「不准這樣、不准那樣」。

## 六條對照

| 舊做法 | 新做法 |
| --- | --- |
| 給 Claude **規則** | 給 Claude Code **判斷** |
| 給 Claude **範例** | **設計介面** |
| 把所有內容**塞在一起** | **漸進式載入** |
| 一直**重複自己** | **簡單的工具描述** |
| 什麼都寫進 **CLAUDE.md** | 交給**自動記憶體** |
| 只給**簡單規格** | 給**豐富的參考來源** |

### 1. 規則 → 判斷

不要窮舉「遇到 X 就做 Y」。講清楚意圖與界線，把當下情境的決定留給模型。
真正要守死的，只留「不可逆 / 對外送出前先確認」這種少數幾條。

### 2. 範例 → 介面

少貼一堆 few-shot 範例——範例反而會**框住**模型，它其實比範例更有想像力。
把力氣花在設計好用的工具（清楚的參數 schema）、以及可以對照的 rubric / 參考檔。

### 3. 塞在一起 → 漸進式載入

CLAUDE.md 不是倉庫。只放「每次都適用」的少數規則，其餘拆成 skill，用到時再讀。
> 本 repo 的示範：建立新專案的規則（資料夾同名、`uv init`、GitHub 預設 private repo）
> 全部搬進 `new-project` skill，CLAUDE.md 只留一行「要開新專案 → 用 new-project skill」。

### 4. 重複自己 → 簡單的工具描述

同一件事不要在 system prompt、CLAUDE.md、工具描述裡各寫一遍。
工具描述保持簡短、單一事實來源，重複只會互相打架。

### 5. CLAUDE.md → 自動記憶體

臨時、會變動的事實（現在在跑哪個分支、剛裝了什麼）交給記憶體與當下 context，
不要手動寫進 CLAUDE.md，以免變成過期資訊。

### 6. 簡單規格 → 豐富的參考來源

與其給一句乾規格，不如給模型能自己去讀的豐富材料：rubric、範本檔、既有程式碼、
真實文件。目標明確，模型自己找路，通常比你把路一步步寫死更好。

## 怎麼一鍵改自己的 CLAUDE.md

在 Claude Code 裡選 Fable 5，下指令：

> 「根據《The new rules of context engineering for Claude 5 generation models》一文，
> 精簡我的全域 CLAUDE.md，並把可拆出的流程改寫成 skill。」

Claude Code 也內建 `/doctor` 指令，幫你重新校準（rightsize）現有的 skills 與 CLAUDE.md。

## 出處

- [The new rules of context engineering for Claude 5 generation models — Claude by Anthropic](https://claude.com/blog/the-new-rules-of-context-engineering-for-claude-5-generation-models)
- [Thariq (@trq212) 原文串 — X](https://x.com/trq212/status/2080710971228918066)
- [Anthropic says it cut 80 percent of Claude Code's system prompt — the-decoder.com](https://the-decoder.com/anthropic-says-it-cut-80-percent-of-claude-codes-system-prompt-because-fable-5-models-want-a-smaller-system-prompt/)
- [A Fireside Chat with Cat and Thariq from the Claude Code team — Simon Willison](https://simonwillison.net/2026/Jul/21/cat-and-thariq/)
