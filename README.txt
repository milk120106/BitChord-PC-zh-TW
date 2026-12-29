BitChord 繁體中文化補丁說明
================================

檔案說明：
- translations.json : 繁體中文翻譯對照表（UTF-8），依檔案名稱分組。
- patch_zh_tw.py    : 跨平台補丁與 ASAR 解包／打包腳本。
- apply_zh_tw.bat   : 一鍵套用翻譯（會自動關閉 BitChord 並重新打包 app.asar）。
- restore_en.bat    : 一鍵從 app.asar.bak 還原為原始英文版。

安裝與使用方式：
1. 將本資料夾解壓縮至任意位置（預設尋找 D:\BitChord\resources\app.asar，
   若安裝於其他路徑，可用指令列指定：python patch_zh_tw.py apply --asar "路徑\app.asar" --kill）。
2. 雙擊執行 apply_zh_tw.bat 即可套用並自動備份 app.asar.bak。
3. 啟動 BitChord 即可看到繁體中文介面。

如何微調介面文字（例如文字過長或想改用語）：
1. 用記事本、VS Code 等編輯器開啟 translations.json（請保持 UTF-8 編碼）。
2. 搜尋想修改的英文或中文詞彙，只修改每組 ["原文", "譯文"] 右側的「譯文」字串。
   ※ 注意：請勿刪除或修改反引號 (`)、引號 (") 與 ${...} 變數插值。
3. 儲存 translations.json 後，雙擊執行 apply_zh_tw.bat 即可套用並檢查 JS 語法。

備份還原：
- 原始英文版會備份於 <BitChord 安裝目錄>\resources\app.asar.bak。
- 隨時執行 restore_en.bat 即可完整還原。

聲明：
- 本補丁為社群製作之非官方繁體中文化補丁，與 TeamBitChord 官方無關。
- 上游專案：https://github.com/TeamBitChord/BitChord-PC（GPL-3.0）
