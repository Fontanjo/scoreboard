; Inno Setup script (https://jrsoftware.org/isinfo.php). Built by build.ps1.
#ifndef AppVersion
  #define AppVersion "1.0.0"
#endif
[Setup]
AppId={{6C0B6C0E-4F0B-4F5B-9E0B-0C5A3C8C7B11}
AppName=UniScore
AppVersion={#AppVersion}
DefaultDirName={autopf}\UniScore
DefaultGroupName=UniScore
PrivilegesRequired=lowest
OutputDir=..\dist
OutputBaseFilename=UniScore-{#AppVersion}-setup
SetupIconFile=uniscore.ico
UninstallDisplayIcon={app}\UniScore.exe
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
LicenseFile=..\LICENSE

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"
Name: "italian"; MessagesFile: "compiler:Languages\Italian.isl"

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"

[Files]
Source: "..\dist\UniScore\*"; DestDir: "{app}"; Flags: recursesubdirs ignoreversion

[Icons]
Name: "{group}\UniScore"; Filename: "{app}\UniScore.exe"
Name: "{autodesktop}\UniScore"; Filename: "{app}\UniScore.exe"; Tasks: desktopicon

[Run]
Filename: "{app}\UniScore.exe"; Description: "{cm:LaunchProgram,UniScore}"; Flags: nowait postinstall skipifsilent
