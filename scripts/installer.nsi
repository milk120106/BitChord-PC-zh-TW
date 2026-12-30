!include "MUI2.nsh"

Unicode True
Name "BitChord"
OutFile "${OUT_FILE}"
InstallDir "$LOCALAPPDATA\Programs\BitChord"
InstallDirRegKey HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\BitChord" "InstallLocation"
RequestExecutionLevel user
SetCompressor /SOLID lzma

!define MUI_ABORTWARNING
!define MUI_FINISHPAGE_RUN "$INSTDIR\BitChord.exe"
!define MUI_FINISHPAGE_RUN_TEXT "立即啟動 BitChord"

!insertmacro MUI_PAGE_WELCOME
!insertmacro MUI_PAGE_DIRECTORY
!insertmacro MUI_PAGE_INSTFILES
!insertmacro MUI_PAGE_FINISH

!insertmacro MUI_UNPAGE_CONFIRM
!insertmacro MUI_UNPAGE_INSTFILES

!insertmacro MUI_LANGUAGE "TradChinese"

Section "BitChord" SecMain
  SetOutPath "$INSTDIR"
  File /r "${SRC_DIR}/*"

  WriteUninstaller "$INSTDIR\Uninstall BitChord.exe"

  CreateDirectory "$SMPROGRAMS\BitChord"
  CreateShortcut "$SMPROGRAMS\BitChord\BitChord.lnk" "$INSTDIR\BitChord.exe"
  CreateShortcut "$SMPROGRAMS\BitChord\解除安裝 BitChord.lnk" "$INSTDIR\Uninstall BitChord.exe"
  CreateShortcut "$DESKTOP\BitChord.lnk" "$INSTDIR\BitChord.exe"

  WriteRegStr HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\BitChord" "DisplayName" "BitChord (繁體中文版)"
  WriteRegStr HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\BitChord" "DisplayVersion" "${APP_VERSION}"
  WriteRegStr HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\BitChord" "Publisher" "TeamBitChord / zh-TW Community"
  WriteRegStr HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\BitChord" "InstallLocation" "$INSTDIR"
  WriteRegStr HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\BitChord" "UninstallString" '"$INSTDIR\Uninstall BitChord.exe"'
  WriteRegStr HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\BitChord" "DisplayIcon" "$INSTDIR\BitChord.exe"
  WriteRegDWORD HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\BitChord" "NoModify" 1
  WriteRegDWORD HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\BitChord" "NoRepair" 1
SectionEnd

Section "Uninstall"
  Delete "$DESKTOP\BitChord.lnk"
  RMDir /r "$SMPROGRAMS\BitChord"
  RMDir /r "$INSTDIR"
  DeleteRegKey HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\BitChord"
SectionEnd
