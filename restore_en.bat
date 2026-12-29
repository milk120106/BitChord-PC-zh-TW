@echo off
chcp 65001 >nul
set "PY="
where python >nul 2>nul && set "PY=python"
if not defined PY if exist "D:\python313\python.exe" set "PY=D:\python313\python.exe"
if not defined PY if exist "C:\Python313\python.exe" set "PY=C:\Python313\python.exe"
if not defined PY (
    echo [錯誤] 找不到 Python 3，請先安裝 Python 3 並加入 PATH。
    pause
    exit /b 1
)
echo 正在還原 BitChord 原始英文版本...
"%PY%" "%~dp0patch_zh_tw.py" restore --kill
echo.
pause
