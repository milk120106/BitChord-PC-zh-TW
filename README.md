<div align="center">

<br/>
<br/>

<img src="https://raw.githubusercontent.com/TeamBitChord/BitChord-PC/main/Logo.png" alt="BitChord app icon" width="160" />

# BitChord for PC zh-tw

### BitChord 桌面版繁體中文，自動同步上游版本

<br/>

[![Latest release](https://img.shields.io/github/v/release/milk120106/BitChord-PC-zh-TW?style=for-the-badge&labelColor=0d1117)](https://github.com/milk120106/BitChord-PC-zh-TW/releases)
[![Upstream](https://img.shields.io/github/v/release/TeamBitChord/BitChord-PC?style=for-the-badge&label=upstream&labelColor=0d1117)](https://github.com/TeamBitChord/BitChord-PC/releases)
[![License](https://img.shields.io/github/license/milk120106/BitChord-PC-zh-TW?style=for-the-badge&labelColor=0d1117)](https://github.com/milk120106/BitChord-PC-zh-TW/blob/main/LICENSE)
[![Downloads](https://img.shields.io/github/downloads/milk120106/BitChord-PC-zh-TW/total?style=for-the-badge&labelColor=0d1117)](https://github.com/milk120106/BitChord-PC-zh-TW/releases)

<br/>

[**下載安裝**](#下載安裝) · [**微調與還原**](#微調與還原) · [**自動同步**](#自動同步) · [**聲明**](#聲明)

<br/>

</div>

> [!IMPORTANT]
> 本倉庫為非官方繁體中文版，與 TeamBitChord、YouTube 或 Google 無關。

---

## 下載安裝

前往本倉庫 [Releases](https://github.com/milk120106/BitChord-PC-zh-TW/releases) 下載對應平台的檔案：

- **Windows 安裝版**：下載 `BitChord-<版本>-win-x64-zh-TW.exe` 直接安裝。
- **Windows 免安裝版**：下載 `BitChord-<版本>-win-x64-portable-zh-TW.zip` 解壓縮後執行 `BitChord.exe`。
- **Linux (Debian / Ubuntu)**：下載 `BitChord-<版本>-linux-amd64-zh-TW.deb` 安裝。
- **進階／自行套用補丁**：若已安裝官方版，可下載 `app.asar` 直接覆蓋 `<安裝目錄>\resources\app.asar`，或下載 `BitChord-zh-TW-patch-<版本>.zip` 解壓後執行 `apply_zh_tw.bat`。

---

## 微調與還原

- **修改譯文**：覺得部分用詞不順或字太長時，下載補丁包並編輯 `translations.json` 右側中文（保留 `` ` ``、引號與 `${...}` 變數），存檔後執行 `apply_zh_tw.bat`。歡迎發 PR 或開 Issue 回報修正用詞。
- **還原英文版**：使用補丁包時雙擊 `restore_en.bat`，或把 `app.asar.bak` 改回 `app.asar`。

---

## 自動同步

每 6 小時由 GitHub Actions 檢查上游 `TeamBitChord/BitChord-PC` 是否有新 Release：
1. 下載官方 Windows 安裝檔與 `.deb` 並解出 `app.asar`。
2. 套用既有的 `translations.json` 規則（同時將 YouTube Music API 語系設為 `zh-TW`）。
3. 若新版有未命中或新增的介面字串，CI 會整理待補翻清單並自動開立 Issue，交由 **GitHub Copilot**（或人工）發 PR 補齊 `translations.json`（亦可選擇性設定 `AI_API_KEY` 與 `AI_ENDPOINT` Secret 啟用自動補翻）。
4. 以 `node --check` 確認所有修改後的 JS/CJS 語法無誤，重新打包 Windows 安裝包、免安裝 zip 與 `.deb` 後發布同版號 Release。

---

## 聲明

- 上游專案：[TeamBitChord/BitChord-PC](https://github.com/TeamBitChord/BitChord-PC)
- 授權條款：依循上游採 [GPL-3.0](LICENSE) 授權釋出。
