
#define MyAppName "DayFlow"
#define MyAppVersion "1.0.0"
#define SourceDir GetEnv("TEMP") + "\DayFlowDist\DayFlow"

[Setup]
AppId={{B7A9C2D1-6E43-4F85-9A12-8D31E6C4B750}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
DefaultDirName={localappdata}\Programs\DayFlow
DefaultGroupName=DayFlow
OutputDir={#GetEnv("TEMP")}\DayFlowInstallerOutput
OutputBaseFilename=DayFlowSetup
UninstallDisplayIcon={app}\DayFlow.exe
PrivilegesRequired=lowest
ArchitecturesInstallIn64BitMode=x64compatible

[Tasks]
Name: "desktopicon"; Description: "Create a desktop shortcut"; GroupDescription: "Additional shortcuts:"; Flags: unchecked

[Files]
Source: "{#SourceDir}\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{group}\DayFlow"; Filename: "{app}\DayFlow.exe"
Name: "{autodesktop}\DayFlow"; Filename: "{app}\DayFlow.exe"; Tasks: desktopicon
[Run]
Filename: "{app}\DayFlow.exe"; Description: "Launch DayFlow"; Flags: postinstall nowait skipifsilent

[Registry]
Root: HKCU; Subkey: "Software\Microsoft\Windows\CurrentVersion\Run"; ValueType: none; ValueName: "DayFlowWidget"; Flags: uninsdeletevalue

[UninstallRun]
Filename: "{sys}\taskkill.exe"; Parameters: "/F /T /IM DayFlow.exe"; Flags: runhidden waituntilterminated; RunOnceId: "StopDayFlow"
