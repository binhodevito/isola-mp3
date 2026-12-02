; Script do Inno Setup para gerar o instalador do Isola.mp3.
; Compilar com: & "$env:LOCALAPPDATA\Programs\Inno Setup 6\ISCC.exe" instalador.iss
; (ou: ISCC.exe instalador.iss, se estiver no PATH)
;
; Pré-requisito: a pasta dist\Isola.mp3\ já deve existir (gerada pelo
; PyInstaller via "empacotar.spec").

#define MyAppName "Isola.mp3"
#define MyAppVersion "1.0.0"
#define MyAppPublisher "Fábio Devito"
#define MyAppURL "https://fabiodevito.com.br"
#define MyAppExeName "Isola.mp3.exe"

[Setup]
AppId={{A4C28852-8555-44D1-BA1B-71C0250C2414}}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppPublisher={#MyAppPublisher}
AppPublisherURL={#MyAppURL}
AppSupportURL={#MyAppURL}
; Instala por usuário (sem precisar de admin), em AppData\Local\Programs —
; mesmo padrão usado por VSCode, Discord etc. Isso também garante que a
; pasta de instalação é gravável pelo próprio app (precisa criar "saida\").
DefaultDirName={localappdata}\Programs\{#MyAppName}
DefaultGroupName={#MyAppName}
PrivilegesRequired=lowest
OutputDir=instalador_saida
OutputBaseFilename=Isola.mp3-Setup
SetupIconFile=isola-brand-pack\png\isola.ico
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
DisableProgramGroupPage=yes
UninstallDisplayIcon={app}\{#MyAppExeName}

[Languages]
Name: "brazilianportuguese"; MessagesFile: "compiler:Languages\BrazilianPortuguese.isl"

[Files]
Source: "dist\{#MyAppName}\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs
Source: "LEIA-ME.txt"; DestDir: "{app}"; Flags: ignoreversion isreadme

[Icons]
Name: "{group}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"
Name: "{group}\Desinstalar {#MyAppName}"; Filename: "{uninstallexe}"
Name: "{autodesktop}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; Tasks: desktopicon

[Tasks]
Name: "desktopicon"; Description: "Criar um atalho na área de trabalho"; GroupDescription: "Atalhos adicionais:"

[Run]
Filename: "{app}\{#MyAppExeName}"; Description: "Abrir {#MyAppName} agora"; Flags: nowait postinstall skipifsilent
