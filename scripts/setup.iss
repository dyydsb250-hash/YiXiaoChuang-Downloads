[Setup]
AppId=YiXiaoChuang.Local
AppName=译小窗
AppVersion=0.3.0
VersionInfoVersion=0.3.0.0
DefaultDirName={localappdata}\Programs\YiXiaoChuang
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
OutputDir=..\dist
OutputBaseFilename=YiXiaoChuang-Setup-x64-v0.3.0
Compression=lzma2/fast
SolidCompression=yes
UninstallDisplayIcon={app}\YiXiaoChuang.exe
WizardStyle=modern
[Languages]
Name: "zh"; MessagesFile: "compiler:Languages\ChineseSimplified.isl"
[Files]
Source: "..\dist\v0.3.0\YiXiaoChuang\*"; DestDir: "{app}"; Flags: recursesubdirs ignoreversion
[Icons]
Name: "{userprograms}\译小窗"; Filename: "{app}\YiXiaoChuang.exe"
Name: "{userdesktop}\译小窗"; Filename: "{app}\YiXiaoChuang.exe"
[Registry]
Root: HKCU; Subkey: "Software\Microsoft\Windows\CurrentVersion\Run"; ValueName: "YiXiaoChuang"; ValueType: none; Flags: uninsdeletevalue
[Run]
Filename: "{app}\YiXiaoChuang.exe"; Description: "启动译小窗"; Flags: nowait postinstall skipifsilent

