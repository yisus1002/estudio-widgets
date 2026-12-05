; Instalador de Estudio de Widgets (Inno Setup 6).
; No se compila a mano: lo llama construir.ps1, que pasa la versión con /DVersion=…

#ifndef Version
  #define Version "0.0.0"
#endif
#define Nombre "Estudio de Widgets"
#define Exe "EstudioWidgets.exe"

[Setup]
AppId={{6E0B7C1A-3F52-4C8E-9A4D-2B7E51D0C9A3}
AppName={#Nombre}
AppVersion={#Version}
AppVerName={#Nombre} {#Version}
AppPublisher={#Nombre}
VersionInfoVersion={#Version}
VersionInfoDescription={#Nombre} Setup
; por usuario y sin pedir permisos de administrador (se puede elegir «para todos» en el asistente)
PrivilegesRequired=lowest
PrivilegesRequiredOverridesAllowed=dialog
DefaultDirName={autopf}\{#Nombre}
DisableProgramGroupPage=yes
OutputDir=salida
OutputBaseFilename=EstudioWidgets-{#Version}-Setup
SetupIconFile=..\estudio\recursos\icono.ico
UninstallDisplayIcon={app}\{#Exe}
UninstallDisplayName={#Nombre}
Compression=lzma2/max
SolidCompression=yes
WizardStyle=modern
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
CloseApplications=yes
; elige solo el idioma de Windows; pregunta únicamente si no es español ni inglés
ShowLanguageDialog=auto

[Languages]
; el asistente sale en el idioma de Windows (español o inglés)
Name: "es"; MessagesFile: "compiler:Languages\Spanish.isl"
Name: "en"; MessagesFile: "compiler:Default.isl"

[CustomMessages]
es.FaltaRainmeter=Estudio de Widgets necesita Rainmeter para mostrar los widgets en el escritorio.%n%nDescárgalo gratis desde rainmeter.net y luego abre Estudio de Widgets.
en.FaltaRainmeter=Estudio de Widgets needs Rainmeter to show widgets on the desktop.%n%nDownload it for free from rainmeter.net and then open Estudio de Widgets.

[Tasks]
Name: "escritorio"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"

[Files]
Source: "dist\EstudioWidgets\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[InstallDelete]
; al actualizar, que no queden archivos de la versión anterior
Type: filesandordirs; Name: "{app}\_internal"

[Icons]
Name: "{autoprograms}\{#Nombre}"; Filename: "{app}\{#Exe}"
Name: "{autodesktop}\{#Nombre}"; Filename: "{app}\{#Exe}"; Tasks: escritorio

[Run]
Filename: "{app}\{#Exe}"; Description: "{cm:LaunchProgram,{#Nombre}}"; Flags: nowait postinstall skipifsilent

[Code]
function RainmeterInstalado: Boolean;
begin
  Result := FileExists(ExpandConstant('{commonpf64}\Rainmeter\Rainmeter.exe')) or
            FileExists(ExpandConstant('{commonpf32}\Rainmeter\Rainmeter.exe')) or
            FileExists(ExpandConstant('{localappdata}\Programs\Rainmeter\Rainmeter.exe')) or
            RegKeyExists(HKLM, 'SOFTWARE\Rainmeter') or RegKeyExists(HKCU, 'SOFTWARE\Rainmeter');
end;

procedure CurPageChanged(CurPageID: Integer);
begin
  if (CurPageID = wpFinished) and not RainmeterInstalado then
    MsgBox(CustomMessage('FaltaRainmeter'), mbInformation, MB_OK);
end;
