; NEKOJOMHUB - Inno Setup script (for a real .exe installer, like RoALT ships).
; Build it with Inno Setup 6+ :   ISCC.exe installer\NEKOJOMHUB.iss
; It expects a prebuilt NEKOJOMHUB.exe in the project root (run Build.bat first).
; Output: installer\Output\NEKOJOMHUB-Setup.exe  (per-user, no admin needed).

#define AppName "NEKOJOMHUB"
#define AppVersion "1.4.8"
#define AppExe "NEKOJOMHUB.exe"

[Setup]
AppId={{B6B6F3A2-7C2E-4C2B-9F1A-NEKOJOMHUB00001}}
AppName={#AppName}
AppVersion={#AppVersion}
AppPublisher=NEKOJOMHUB
DefaultDirName={localappdata}\Programs\NEKOJOMHUB
DefaultGroupName=NEKOJOMHUB
DisableProgramGroupPage=yes
PrivilegesRequired=lowest
OutputDir=Output
OutputBaseFilename=NEKOJOMHUB-Setup
SetupIconFile=..\app.ico
UninstallDisplayIcon={app}\app.ico
Compression=lzma2
SolidCompression=yes
WizardStyle=modern

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon"; Description: "Create a desktop shortcut"; GroupDescription: "Shortcuts:"

[Files]
Source: "..\NEKOJOMHUB.exe"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\app.ico";           DestDir: "{app}"; Flags: ignoreversion
Source: "..\README.md";         DestDir: "{app}"; Flags: ignoreversion skipifsourcedoesntexist
Source: "..\LICENSE";           DestDir: "{app}"; Flags: ignoreversion skipifsourcedoesntexist

[Icons]
Name: "{group}\NEKOJOMHUB"; Filename: "{app}\{#AppExe}"; IconFilename: "{app}\app.ico"
Name: "{userdesktop}\NEKOJOMHUB"; Filename: "{app}\{#AppExe}"; IconFilename: "{app}\app.ico"; Tasks: desktopicon

[Run]
Filename: "{app}\{#AppExe}"; Description: "Start NEKOJOMHUB"; Flags: nowait postinstall skipifsilent
