@echo off
rem Windows installer for the studio: rules, skills, agents and plugins.
rem Download this single file and run it (it asks for admin rights itself).
rem Copies instead of linking, and skips the hooks (index, guard, git hooks): they are macOS-only.
rem Run it again to update.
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

rem Undo leftovers from earlier manual attempts: a global hooksPath pointing at the
rem macOS git hooks breaks every git command, and a clone made from cmd landed in System32.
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
echo == 3/5 Rules, skills and agents into %C%
if not exist "%C%\skills" mkdir "%C%\skills"
if not exist "%C%\agents" mkdir "%C%\agents"
rem Keep the first CLAUDE.md that was there before the studio, never overwrite that backup.
if exist "%C%\CLAUDE.md" if not exist "%C%\CLAUDE.md.before-studio" copy /y "%C%\CLAUDE.md" "%C%\CLAUDE.md.before-studio" >nul
rem Vendored first, studio last: studio names win on collision, as in install.sh.
rem Every vendor\<name>\skills and vendor\<name>\agents folder (ecc, gsap, lottie, mattpocock...).
for /d %%V in ("%S%\vendor\*") do (
  if exist "%%V\skills" xcopy "%%V\skills" "%C%\skills" /e /i /y /q >nul
  if exist "%%V\agents" xcopy "%%V\agents" "%C%\agents" /e /i /y /q >nul
)
xcopy "%S%\vendor\img2threejs" "%C%\skills\img2threejs" /e /i /y /q >nul
xcopy "%S%\skills" "%C%\skills" /e /i /y /q >nul
xcopy "%S%\agents" "%C%\agents" /e /i /y /q >nul
copy /y "%S%\CLAUDE.md" "%C%\CLAUDE.md" >nul
echo    done

echo.
echo == 4/5 Plugins (keep in sync with registry\plugins.yaml)
where claude >nul 2>&1
if errorlevel 1 (
  echo    Claude Code not found: install it, then run this file again for the plugins.
  goto :end
)
call claude plugin marketplace add DietrichGebert/ponytail
call claude plugin marketplace add blader/humanizer
call claude plugin marketplace add cathrynlavery/diagram-design
call claude plugin marketplace add pbakaus/impeccable
call claude plugin install superpowers@claude-plugins-official --scope user
call claude plugin install ponytail@ponytail --scope user
call claude plugin install humanizer@humanizer --scope user
call claude plugin install diagram-design@diagram-design --scope user
call claude plugin install impeccable@impeccable --scope user

:end
echo.
echo == 5/5 Finished. Open a new Claude Code session to load the studio.
pause
exit /b 0

:nogit
echo.
echo Git step failed, see the message above. Nothing was copied.
pause
exit /b 1
