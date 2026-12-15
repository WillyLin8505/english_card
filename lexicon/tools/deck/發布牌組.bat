@echo off
rem 一鍵發布：打包好的最新牌組 → 檢查 → 上傳 R2 → 下載連結 → 貼文草稿 → 開啟方格子和 Patreon
cd /d "%~dp0\..\..\.."
python lexicon\tools\deck\release.py --open %*
pause
