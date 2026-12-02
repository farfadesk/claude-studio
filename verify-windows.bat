@echo off
rem Checks that install-windows.bat did its job. Read-only: it changes nothing.
rem Run it after installing, or any time something seems missing. No admin needed.
setlocal EnableDelayedExpansion

set "S=%USERPROFILE%\claude-studio"
set "C=%USERPROFILE%\.claude"
set /a OK=0, FAIL=0, WARN=0

echo.
echo == Git
where git >nul 2>&1
if errorlevel 1 (
  call :fail "git not found"
  goto :summary
)
call :ok "git found"
reg query "HKLM\SOFTWARE\Microsoft\Windows\CurrentVersion\AppModelUnlock" /v AllowDevelopmentWithoutDevLicense 2>nul | findstr /e /c:"0x1" >nul
if errorlevel 1 (call :fail "Developer Mode is off: Windows refuses the symlinks install.sh creates") else (call :ok "Developer Mode on")
git config --global --get core.hooksPath 2>nul | findstr /i /c:"claude-studio/git-hooks" >nul
if errorlevel 1 (call :fail "global core.hooksPath is not the studio's git-hooks: no secret scan on commits") else (call :ok "git core.hooksPath is the studio's git-hooks")
if exist "%SystemRoot%\System32\$HOME" (call :warn "leftover folder %SystemRoot%\System32\$HOME") else (call :ok "no leftover folder in System32")

echo.
echo == Studio repo
if not exist "%S%\.git" (
  call :fail "repo missing in %S%"
  goto :summary
)
call :ok "repo in %S%"
git -C "%S%" fetch -q 2>nul
if errorlevel 1 (call :warn "could not reach GitHub, skipped the up-to-date check") else (
  set "BEHIND="
  for /f %%n in ('git -C "%S%" rev-list --count HEAD..@{u} 2^>nul') do set "BEHIND=%%n"
  if "!BEHIND!"=="" (call :warn "no upstream branch, skipped the up-to-date check: the repo is not a clone of GitHub") else if "!BEHIND!"=="0" (call :ok "repo up to date with GitHub") else (call :warn "repo is !BEHIND! commit(s) behind GitHub, run install-windows.bat again")
)
if exist "%S%\vendor\img2threejs\SKILL.md" (call :ok "img2threejs submodule present") else (call :fail "img2threejs submodule missing")
set "SYM="
for /f %%v in ('git -C "%S%" config core.symlinks 2^>nul') do set "SYM=%%v"
if /i "!SYM!"=="true" (call :ok "core.symlinks on: git-hooks are real links") else (call :fail "core.symlinks off: git-hooks are text stubs, run install-windows.bat")

echo.
echo == Rules
if exist "%C%\CLAUDE.md" (
  fc /b "%S%\CLAUDE.md" "%C%\CLAUDE.md" >nul
  if errorlevel 1 (call :fail "CLAUDE.md differs from the repo, run install-windows.bat again") else (call :ok "CLAUDE.md matches the repo")
  dir /al "%C%\CLAUDE.md" >nul 2>&1
  if errorlevel 1 (call :fail "CLAUDE.md is a copy, not a link: run install-windows.bat") else (call :ok "CLAUDE.md is a link into the repo")
) else (call :fail "CLAUDE.md missing in %C%")

echo.
echo == Studio skills and agents (must match the repo)
for /d %%d in ("%S%\skills\*") do call :same "%%d\SKILL.md" "%C%\skills\%%~nxd\SKILL.md" "skill %%~nxd"
for %%f in ("%S%\agents\*.md") do call :same "%%f" "%C%\agents\%%~nxf" "agent %%~nf"

echo.
echo == Vendored skills and agents (must be present)
set /a VS=0, VM=0, VA=0, VAM=0
for /d %%v in ("%S%\vendor\*") do (
  for /d %%d in ("%%v\skills\*") do (
    set /a VS+=1
    if not exist "%C%\skills\%%~nxd\SKILL.md" (set /a VM+=1 & echo    missing skill %%~nxd)
  )
  for %%f in ("%%v\agents\*.md") do (
    set /a VA+=1
    if not exist "%C%\agents\%%~nxf" (set /a VAM+=1 & echo    missing agent %%~nf)
  )
)
if !VM!==0 (call :ok "!VS! vendored skills present") else (call :fail "!VM! of !VS! vendored skills missing")
if !VAM!==0 (call :ok "!VA! vendored agents present") else (call :fail "!VAM! of !VA! vendored agents missing")
if exist "%C%\skills\img2threejs\SKILL.md" (call :ok "skill img2threejs present") else (call :fail "skill img2threejs missing")

echo.
echo == Claude Code and plugins
where claude >nul 2>&1
if errorlevel 1 (
  if exist "%USERPROFILE%\.local\bin\claude.exe" (
    call :fail "claude is installed in %USERPROFILE%\.local\bin but that folder is not on PATH: add it to the user PATH, then open a new terminal"
  ) else (
    call :fail "claude not found: install Claude Code, then run install-windows.bat again"
  )
  goto :summary
)
call :ok "claude found"
set "LIST=%TEMP%\studio-plugins.txt"
call claude plugin list > "%LIST%" 2>&1
rem The expected plugins are the "  - id:" lines of registry\plugins.yaml.
for /f "tokens=3" %%p in ('findstr /r /c:"^  - id: " "%S%\registry\plugins.yaml"') do (
  findstr /i /c:"%%p" "%LIST%" >nul
  if errorlevel 1 (call :fail "plugin %%p not installed") else (call :ok "plugin %%p installed")
)
findstr /i "disabled" "%LIST%" >nul
if not errorlevel 1 call :warn "some plugin is disabled, check: claude plugin list"
del "%LIST%" >nul 2>&1

:summary
echo.
echo == Result: %OK% ok, %WARN% warning(s), %FAIL% problem(s)
if %FAIL%==0 (echo    Everything is installed. Open a new Claude Code session.) else (echo    Fix the FAIL lines, usually by running install-windows.bat again.)
pause
exit /b %FAIL%

:same
if not exist "%~2" (call :fail "%~3 missing" & exit /b)
fc /b "%~1" "%~2" >nul
if errorlevel 1 (call :fail "%~3 differs from the repo") else (call :ok "%~3")
exit /b

:ok
set /a OK+=1
echo    OK    %~1
exit /b

:warn
set /a WARN+=1
echo    WARN  %~1
exit /b

:fail
set /a FAIL+=1
echo    FAIL  %~1
exit /b
