Unicode True
Name "Пара"
OutFile "Para.exe"
Icon "para.ico"
RequestExecutionLevel user
SilentInstall silent
SetCompressor /SOLID lzma
SetCompressorDictSize 8
SetDatablockOptimize on
CRCCheck on
VIProductVersion "2.0.0.0"
VIAddVersionKey "ProductName" "Пара"
VIAddVersionKey "ProductVersion" "2.0"
VIAddVersionKey "FileDescription" "Пара. Электронный журнал"
VIAddVersionKey "FileVersion" "2.0"
VIAddVersionKey "LegalCopyright" "Group Journal"
Section
  InitPluginsDir
  SetOutPath "$PLUGINSDIR"
  File /r "payload\*.*"
  ClearErrors
  ExecWait '"$PLUGINSDIR\Window.exe"' $0
  IfErrors failed
  SetErrorLevel $0
  Quit
failed:
  MessageBox MB_ICONSTOP "Запуск недоступен. Требуются Windows x64 и разрешение на запуск приложений."
  SetErrorLevel 1
SectionEnd
