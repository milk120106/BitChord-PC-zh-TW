<div align="center">

<br/>
<br/>

<img src="https://raw.githubusercontent.com/TeamBitChord/BitChord-PC/main/Logo.png" alt="BitChord app icon" width="160" />

# BitChord for PC（繁體中文補丁）

### BitChord 桌面版社群繁體中文化，自動同步上游版本

<br/>

[![Latest release](https://img.shields.io/github/v/release/milk120106/BitChord-PC-zh-TW?style=for-the-badge&labelColor=0d1117)](https://github.com/milk120106/BitChord-PC-zh-TW/releases)
[![Upstream](https://img.shields.io/github/v/release/TeamBitChord/BitChord-PC?style=for-the-badge&label=upstream&labelColor=0d1117)](https://github.com/TeamBitChord/BitChord-PC/releases)
[![License](https://img.shields.io/github/license/milk120106/BitChord-PC-zh-TW?style=for-the-badge&labelColor=0d1117)](https://github.com/milk120106/BitChord-PC-zh-TW/blob/main/LICENSE)
[![Downloads](https://img.shields.io/github/downloads/milk120106/BitChord-PC-zh-TW/total?style=for-the-badge&labelColor=0d1117)](https://github.com/milk120106/BitChord-PC-zh-TW/releases)

<br/>

[**安裝**](#安裝) · [**微調與還原**](#微調與還原) · [**自動同步**](#自動同步) · [**聲明**](#聲明)

<br/>

</div>

> [!IMPORTANT]
> 本倉庫為社群維護的非官方繁體中文化補丁，與 TeamBitChord、YouTube 或 Google 無關。使用前請先至上游倉庫安裝對應版本的 [BitChord for PC](https://github.com/TeamBitChord/BitChord-PC/releases)。

---

## 安裝

至本倉庫 [Releases](https://github.com/milk120106/BitChord-PC-zh-TW/releases) 下載與你安裝版本相同的檔案，兩種方式擇一：

### 1. 直接覆蓋 `app.asar`
1. 完全關閉 BitChord（包含系統匣圖示）。
2. 先將 `<BitChord 安裝目錄>\resources\app.asar` 備份為 `app.asar.bak`。
3. 用下載的 `app.asar` 覆蓋原檔，重新啟動 BitChord。

### 2. 使用懶人補丁包（Windows）
1. 下載 `BitChord-zh-TW-patch-<版本>.zip` 並解壓縮（需有 Python 3）。
2. 雙擊 `apply_zh_tw.bat`（預設目標為 `D:\BitChord\resources\app.asar`）。
   - 若裝在其他路徑，請在終端機執行：
     ```powershell
     python patch_zh_tw.py apply --asar "你的路徑\resources\app.asar" --kill
     ```

---

## 微調與還原

- **修改譯文**：覺得部分用詞不順或字太長時，直接用編輯器打開 `translations.json` 修改右側的中文（保留 `` ` ``、引號與 `${...}` 變數），存檔後再跑一次 `apply_zh_tw.bat`。歡迎發 PR 修正用詞。
- **還原英文版**：雙擊 `restore_en.bat`，或把 `app.asar.bak` 改回 `app.asar`。

---

## 自動同步

每 6 小時由 GitHub Actions 檢查上游 `TeamBitChord/BitChord-PC` 是否有新 Release：
1. 下載官方安裝檔並解出 `app.asar`。
2. 先套用既有的 `translations.json` 規則（同時將 YouTube Music API 語系設為 `zh-TW`）。
3. 若新版有未命中或新增的介面字串，透過 GitHub Models 搭配 `glossary.json` 補翻並驗證變數格式。
4. 以 `node --check` 確認所有修改後的 JS/CJS 語法無誤，再打包發布同版號 Release（附帶上游更新日誌）。

---

## 聲明

- 上游專案：[TeamBitChord/BitChord-PC](https://github.com/TeamBitChord/BitChord-PC)
- 授權條款：依循上游採 [GPL-3.0](LICENSE) 授權釋出所有補丁腳本與翻譯對照表。
