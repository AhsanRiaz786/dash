; The Windows installer. Built by packaging/build.py, which passes the version.
; It installs for the current user, so it never asks for an administrator.

#ifndef Version
  #define Version "0.0.0"
#endif
#define Root SourcePath + "..\.."

[Setup]
AppId={{6E0B4D1C-7A5F-4C0E-9B33-6A0E6D1F4A52}
AppName=Dash
AppVersion={#Version}
AppVerName=Dash {#Version}
AppPublisher=Dash contributors
AppPublisherURL=https://github.com/m-faizananwar/dash
AppSupportURL=https://github.com/m-faizananwar/dash/issues
VersionInfoVersion={#Version}
DefaultDirName={autopf}\Dash
DefaultGroupName=Dash
DisableProgramGroupPage=yes
DisableDirPage=auto
DisableReadyPage=yes
PrivilegesRequired=lowest
PrivilegesRequiredOverridesAllowed=commandline
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
MinVersion=10.0.17763
OutputDir={#Root}\packaging\output
OutputBaseFilename=Dash-{#Version}-windows-x64-setup
SetupIconFile={#Root}\build\dash.ico
UninstallDisplayIcon={app}\Dash.exe
UninstallDisplayName=Dash
LicenseFile={#Root}\LICENSE
Compression=lzma2/max
SolidCompression=yes
LZMAUseSeparateProcess=yes
WizardStyle=modern dynamic
; A running Dash is asked to close before its files are replaced, see PrepareToInstall.
CloseApplications=yes
RestartApplications=no

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon"; Description: "Put an icon on the desktop"; Flags: unchecked
Name: "startup"; Description: "Start Dash when I sign in"; Flags: unchecked

[Files]
Source: "{#Root}\dist\Dash\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[InstallDelete]
; Files of an older version must not mix with this one.
Type: filesandordirs; Name: "{app}\_internal"

[Icons]
Name: "{autoprograms}\Dash"; Filename: "{app}\Dash.exe"; AppUserModelID: "Dash.Desktop"
Name: "{autodesktop}\Dash"; Filename: "{app}\Dash.exe"; Tasks: desktopicon; AppUserModelID: "Dash.Desktop"

[Registry]
; The same switch as in Dash itself, under Settings, General.
#define Run "Software\Microsoft\Windows\CurrentVersion\Run"
Root: HKCU; Subkey: "{#Run}"; ValueName: "Dash"; ValueType: string; ValueData: """{app}\Dash.exe"" --hidden"; Tasks: startup
Root: HKCU; Subkey: "{#Run}"; ValueName: "Dash"; ValueType: none; Flags: dontcreatekey uninsdeletevalue
; What Task Manager remembers about that switch.
Root: HKCU; Subkey: "Software\Microsoft\Windows\CurrentVersion\Explorer\StartupApproved\Run"; ValueName: "Dash"; ValueType: none; Flags: dontcreatekey uninsdeletevalue

[Run]
Filename: "{app}\Dash.exe"; Description: "Open Dash"; Flags: nowait postinstall skipifsilent

[Code]
{ Asks a running Dash to close, and waits until it has. }
procedure CloseDash;
var
  Code: Integer;
begin
  if FileExists(ExpandConstant('{app}\Dash.exe')) then
    Exec(ExpandConstant('{app}\Dash.exe'), '--quit', '', SW_HIDE, ewWaitUntilTerminated, Code);
end;

function PrepareToInstall(var NeedsRestart: Boolean): String;
begin
  CloseDash;
  Result := '';
end;

{ Settings, documents and speech files stay unless the person asks to remove them. }
procedure CurUninstallStepChanged(Step: TUninstallStep);
var
  Data: String;
begin
  if Step = usUninstall then
    CloseDash;
  if Step <> usPostUninstall then
    Exit;
  Data := ExpandConstant('{localappdata}\Dash');
  DelTree(Data + '\cache', True, True, True);  { made by Dash, of no use without it }
  RemoveDir(Data);                              { only when nothing else is left in it }
  if DirExists(Data) and not UninstallSilent then
    if MsgBox('Also delete your Dash settings, documents, history and speech files?' + #13#10
        + 'Saved keys stay in Windows Credential Manager until you remove them in Dash or there.',
        mbConfirmation, MB_YESNO or MB_DEFBUTTON2) = IDYES then
      DelTree(Data, True, True, True);
end;
