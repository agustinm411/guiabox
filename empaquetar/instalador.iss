; Inno Setup. Uso: ISCC /DVersion=0.1.0 empaquetar\instalador.iss
#ifndef Version
  #error Falta /DVersion
#endif

[Setup]
AppId={{6F0C1D0B-7C1E-4E52-9A53-6A1B0C2E7D41}
AppName=GuíaBox
AppVersion={#Version}
AppPublisher=GuíaBox
AppPublisherURL=https://github.com/agustinm411/guiabox
AppSupportURL=https://github.com/agustinm411/guiabox/issues
DefaultDirName={autopf}\GuiaBox
DefaultGroupName=GuíaBox
DisableProgramGroupPage=yes
DisableDirPage=auto
LicenseFile=..\LICENSE
OutputDir=..\dist
OutputBaseFilename=GuiaBox-{#Version}-instalador
Compression=lzma2
SolidCompression=yes
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
MinVersion=10.0.17763
; Sin permisos de administrador: se instala solo para quien lo usa, salvo que elija otra cosa.
PrivilegesRequired=lowest
PrivilegesRequiredOverridesAllowed=dialog
CloseApplications=yes
UninstallDisplayName=GuíaBox
WizardStyle=classic

[Languages]
Name: "es"; MessagesFile: "compiler:Languages\Spanish.isl"
Name: "en"; MessagesFile: "compiler:Default.isl"

[CustomMessages]
es.Abrir=Abrir GuíaBox
en.Abrir=Open GuíaBox
es.Escritorio=Crear un acceso directo en el escritorio
en.Escritorio=Create a desktop shortcut

[Tasks]
Name: "escritorio"; Description: "{cm:Escritorio}"

[Files]
Source: "..\dist\GuiaBox\*"; DestDir: "{app}"; Flags: recursesubdirs ignoreversion

[InstallDelete]
Type: filesandordirs; Name: "{app}\_internal"

[Icons]
Name: "{autoprograms}\GuíaBox"; Filename: "{app}\GuiaBox.exe"
Name: "{autodesktop}\GuíaBox"; Filename: "{app}\GuiaBox.exe"; Tasks: escritorio

[Run]
Filename: "{app}\GuiaBox.exe"; Description: "{cm:Abrir}"; Flags: nowait postinstall skipifsilent
