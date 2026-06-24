; DeepClassify Windows 安装脚本 (Inno Setup 6)
; 用法: iscc scripts\setup.iss

#define MyAppName "DeepClassify"
#define MyAppVersion "0.1.0"
#define MyAppPublisher "DeepClassify"
#define MyAppURL "http://127.0.0.1:8765"
#define MyAppExeName "DeepClassify.App.exe"

[Setup]
AppId={{A1B2C3D4-E5F6-7890-ABCD-EF1234567890}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppPublisher={#MyAppPublisher}
AppPublisherURL={#MyAppURL}
AppSupportURL={#MyAppURL}
AppUpdatesURL={#MyAppURL}
DefaultDirName={autopf}\{#MyAppName}
DefaultGroupName={#MyAppName}
AllowNoIcons=yes
OutputDir=..\dist\installer
OutputBaseFilename=DeepClassify-Setup-{#MyAppVersion}
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
PrivilegesRequired=lowest
LicenseFile=..\LICENSE

[Languages]
Name: "chinesesimplified"; MessagesFile: "compiler:Languages\ChineseSimplified.isl"

[Tasks]
Name: "desktopicon"; Description: "创建桌面快捷方式"; GroupDescription: "附加图标:"; Flags: checkedonce

[Files]
; 桌面端
Source: "..\dist\publish\{#MyAppExeName}"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\dist\publish\*.dll"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\dist\publish\*.pdb"; DestDir: "{app}"; Flags: ignoreversion skipifsourcedoesntexist
Source: "..\dist\publish\*.json"; DestDir: "{app}"; Flags: ignoreversion skipifsourcedoesntexist

; 后端 (PyInstaller)
Source: "..\dist\backend\backend.exe"; DestDir: "{app}"; Flags: ignoreversion

; config.yaml (用户可编辑的模板)
Source: "..\config.yaml"; DestDir: "{app}"; Flags: ignoreversion onlyifdoesntexist

; 数据目录
Source: "..\taxonomy.yaml"; DestDir: "{app}"; Flags: ignoreversion onlyifdoesntexist
Source: "..\data\*"; DestDir: "{app}\data"; Flags: ignoreversion recursesubdirs createallsubdirs skipifsourcedoesntexist

[Icons]
Name: "{group}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"
Name: "{group}\卸载 {#MyAppName}"; Filename: "{uninstallexe}"
Name: "{autodesktop}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; Tasks: desktopicon

[Run]
Filename: "{app}\{#MyAppExeName}"; Description: "启动 {#MyAppName}"; Flags: nowait postinstall skipifsilent
