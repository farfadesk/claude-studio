@echo off
rem Windows installer for the studio: rules, skills, agents, hooks and plugins.
rem Download this single file and run it (it asks for admin rights itself).
rem Needs Developer Mode (symlinks): it then runs install.sh with Git's bash, so Windows gets
rem the same links and hooks (index, guard, git hooks) as macOS. Run it again to update.
setlocal

net session >nul 2>&1
if errorlevel 1 (
  echo Asking for administrator rights...
  powershell -NoProfile -Command "Start-Process -FilePath '%~f0' -Verb RunAs"
  exit /b
)

set "S=%USERPROFILE%\claude-studio"
set "C=%USERPROFILE%\.claude"
set "REPO=https://github.com/farfadesk/claude-studio.git"

echo.
echo == 1/5 Git
where git >nul 2>&1
if errorlevel 1 (
  winget install -e --id Git.Git --silent --accept-source-agreements --accept-package-agreements
  set "PATH=%ProgramFiles%\Git\cmd;%PATH%"
)
where git >nul 2>&1
if errorlevel 1 goto :nogit

rem Unset the studio's global hooksPath while pulling: until install.sh turns git-hooks\
rem back into symlinks they are text stubs that break git. install.sh sets it again below.
rem Also remove a leftover clone that an earlier attempt from cmd put in System32.
git config --global --get core.hooksPath 2>nul | findstr /i "claude-studio" >nul
if not errorlevel 1 git config --global --unset core.hooksPath
if exist "%SystemRoot%\System32\$HOME\claude-studio" rmdir /s /q "%SystemRoot%\System32\$HOME"

rem Files created from an elevated prompt belong to Administrators; let git use them later without admin.
git config --global --get-all safe.directory 2>nul | findstr /i /x /c:"%S:\=/%" >nul
if errorlevel 1 git config --global --add safe.directory "%S:\=/%"

echo.
echo == 2/5 Studio repo in %S%
echo    (private repo: a GitHub sign-in window may open)
if exist "%S%\.git" (
  git -C "%S%" pull --ff-only
) else (
  if exist "%S%" move "%S%" "%S%.old-%RANDOM%" >nul
  git clone "%REPO%" "%S%"
)
if errorlevel 1 goto :nogit
git -C "%S%" submodule update --init --recursive

echo.
echo == 3/5 Rules, skills, agents and hooks: install.sh (symlinks into %C%)
reg query "HKLM\SOFTWARE\Microsoft\Windows\CurrentVersion\AppModelUnlock" /v AllowDevelopmentWithoutDevLicense 2>nul | findstr /e /c:"0x1" >nul
if errorlevel 1 goto :nodevmode
set "GITBASH=%ProgramFiles%\Git\bin\bash.exe"
if not exist "%GITBASH%" goto :nogit
rem Tools first: install.sh configures IA locale only if VS Code is there.
rem uv runs the text-to-cad and watch-skill MCP servers; Obsidian opens the vault.
where uv >nul 2>&1 || winget install -e --id astral-sh.uv --silent --accept-source-agreements --accept-package-agreements
winget list -e --id Obsidian.Obsidian >nul 2>&1 || winget install -e --id Obsidian.Obsidian --silent --accept-source-agreements --accept-package-agreements
rem IA locale: LM Studio (local model, LM Link); VS Code stays the fallback editor (install.sh configures it)
winget list -e --id Microsoft.VisualStudioCode >nul 2>&1 || winget install -e --id Microsoft.VisualStudioCode --silent --accept-source-agreements --accept-package-agreements
winget list -e --id ElementLabs.LMStudio >nul 2>&1 || winget install -e --id ElementLabs.LMStudio --silent --accept-source-agreements --accept-package-agreements
rem install.sh backs up whatever it replaces in %C%\backups and is safe to rerun.
"%GITBASH%" "%S:\=/%/install.sh"
if errorlevel 1 goto :installfail
rem IA locale app window: CloudCLI (web UI for Claude Code, pinned; its native modules need their install scripts)
where npm >nul 2>&1 && call npm install -g @cloudcli-ai/cloudcli@1.37.4 --allow-scripts=@cloudcli-ai/cloudcli,bcrypt,better-sqlite3,node-pty
rem Start menu shortcut "IA locale" -> local-ai\ia-locale.ps1 (loads the model, starts CloudCLI on 127.0.0.1, opens its window)
powershell -NoProfile -Command "$l=(New-Object -ComObject WScript.Shell).CreateShortcut((Join-Path $env:APPDATA 'Microsoft\Windows\Start Menu\Programs\IA locale.lnk')); $l.TargetPath=(Join-Path $env:SystemRoot 'System32\WindowsPowerShell\v1.0\powershell.exe'); $l.Arguments=('-NoProfile -WindowStyle Hidden -ExecutionPolicy Bypass -File \"' + (Join-Path $env:USERPROFILE 'claude-studio\local-ai\ia-locale.ps1') + '\"'); $l.IconLocation=(Join-Path $env:LOCALAPPDATA 'Programs\LM Studio\LM Studio.exe') + ',0'; $l.WindowStyle=7; $l.Save()"

echo.
echo == 4/5 Plugins (from registry\plugins.yaml)
set "PATH=%USERPROFILE%\.local\bin;%PATH%"
where claude >nul 2>&1
if errorlevel 1 (
  echo    Claude Code not found: install it, then run this file again for the plugins.
  goto :end
)
"%GITBASH%" "%S:\=/%/install.sh" --plugins

:end
echo.
echo == 5/5 Finished. Open a new Claude Code session to load the studio.
pause
exit /b 0

:nogit
echo.
echo Git step failed, see the message above. Nothing was installed.
pause
exit /b 1

:nodevmode
echo.
echo Developer Mode is off, so Windows refuses symlinks. Turn it on in Settings ^> System ^>
echo Advanced ^> Developer Mode (confirm with Yes), then run this file again. Nothing was installed.
pause
exit /b 1

:installfail
echo.
echo install.sh failed, see the message above.
pause
exit /b 1
