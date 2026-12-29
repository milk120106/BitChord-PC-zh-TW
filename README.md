# BitChord-PC 繁體中文自動同步補丁

自動追蹤上游 **[TeamBitChord/BitChord-PC](https://github.com/TeamBitChord/BitChord-PC)** 最新 Release，透過純 Python ASAR 補丁腳本＋**GitHub Models 增量 AI 翻譯**＋V8 語法檢查，自動發布同版號的繁體中文版 `app.asar` 與 Windows 懶人補丁包。

> **聲明**：本專案為社群維護的非官方繁體中文化補丁倉庫，與 TeamBitChord 官方無關。授權條款與上游相同（[GPL-3.0](LICENSE)）。

---

## 安裝方式

請先前往上游下載並安裝對應版本的 [BitChord-PC](https://github.com/TeamBitChord/BitChord-PC/releases)，接著到本倉庫的 [Releases](../../releases) 頁面下載同版號檔案（擇一方式安裝即可）：

### 方式一：直接覆蓋 `app.asar`（最快速）
1. 完全關閉 BitChord（含系統匣圖示）。
2. 備份原本的 `<BitChord 安裝目錄>\resources\app.asar`（例如改名為 `app.asar.bak`）。
3. 將下載的繁體中文 `app.asar` 覆蓋至 `<BitChord 安裝目錄>\resources\app.asar`。
4. 重新啟動 BitChord。

### 方式二：Windows 懶人補丁包（可自行微調譯文與還原）
1. 下載並解壓縮 `BitChord-zh-TW-patch-<版本>.zip`。
2. 確認本機已安裝 Python 3，雙擊執行 `apply_zh_tw.bat`（預設目標為 `D:\BitChord\resources\app.asar`）。
   - 若安裝在其他路徑，請在終端機執行：
     ```powershell
     python patch_zh_tw.py apply --asar "C:\你的路徑\resources\app.asar" --kill
     ```
3. 欲還原官方英文版，雙擊 `restore_en.bat` 即可從 `app.asar.bak` 還原。

---

## 翻譯特色

- **台灣繁體中文**：專有名詞採「中文 (English)」括號對照（如 `自動混音 (Automix)`、`無損音質 (Lossless)`、`位元完美 (Bit-Perfect)`、`聽歌紀錄同步 (Scrobbling)`、`一起聽 (Listen Together)`）。
- **YouTube Music 原生繁中**：同步將 InnerTube API 語系調整為 `zh-TW`（地區 `TW`），並補齊對應中文解析正則，讓首頁／探索／分類標題也以繁體中文顯示。
- **字型優化與雙語搜尋**：設定 `<html lang="zh-Hant">`、補上繁中字型回退，並讓設定頁搜尋同時支援中文與英文關鍵字。
- **抗改版雜湊與微調友善**：對照表 `translations.json` 以檔名前綴與上下文錨定，使用者想調整過長或語意不佳的譯文時，只需編輯右側譯文後重新執行 `apply_zh_tw.bat`。

---

## 自動同步 CI 架構（路線 A）

Workflow 位於 [`.github/workflows/sync-and-release.yml`](.github/workflows/sync-and-release.yml)：

1. 每 6 小時（或手動 `workflow_dispatch`）檢查 `TeamBitChord/BitChord-PC` 最新 Release。
2. 若為新版本，下載官方 Windows 安裝檔並以 `7z` 解出 `resources/app.asar`（保留完整原生模組 metadata）。
3. 先套用既有的 `translations.json`（零成本命中舊規則）。
4. 呼叫 **GitHub Models API**（內建 `GITHUB_TOKEN`，`models: read`）搭配 [`glossary.json`](glossary.json)，**僅針對新版新增的未翻譯 UI 字串進行增量補翻**，並嚴格驗證前綴、反引號與 `${...}` 變數插值。
5. 使用 Node.js `node --check` 對所有修改後的 JS/CJS 執行 V8 語法檢查，任一錯誤即中止不發布。
6. 若 AI 新增了有效譯文，自動 commit 回 `main`，並發布同版號 Release（附 `app.asar`、`BitChord-zh-TW-patch-<tag>.zip`、`SHA256SUMS.txt`）。

---

## 檔案說明

| 檔案 | 說明 |
| :--- | :--- |
| `patch_zh_tw.py` | 跨平台純 Python 3 ASAR 解包／打包、補丁套用與語法驗證工具 |
| `translations.json` | 繁體中文精準對照表（UTF-8，歡迎 PR 微調用詞） |
| `glossary.json` | 專有名詞詞彙表，供 AI 增量翻譯維持用語一致 |
| `scripts/ai_translate_diff.py` | GitHub Models 增量補翻與安全驗證腳本 |
| `scripts/build_release_zip.py` | 打包 Windows 懶人補丁 zip |
| `apply_zh_tw.bat` / `restore_en.bat` | Windows 一鍵套用與還原批次檔 |
