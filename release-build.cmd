@echo off
rem Saturn release build in the main tree (out\Default: official args from
rem ungoogled's build.py), for releases from the current patch series without
rem a fresh clone. Builds chrome and mini_installer. Output: build-release.log.
rem Watch:  powershell -ExecutionPolicy Bypass -File watch-build.ps1 -Log build-release.log
rem Result: ungoogled-chromium-windows\build\src\out\Default\mini_installer.exe
setlocal
set "ROOT=%~dp0"
set "SRC=%ROOT%ungoogled-chromium-windows\build\src"
set "LOG=%ROOT%build-release.log"
set "PATH=%LOCALAPPDATA%\Programs\Python\Python312;%PATH%"

set "PATH=%ProgramFiles(x86)%\Microsoft Visual Studio\Installer;%PATH%"
call "C:\Program Files\Microsoft Visual Studio\18\Community\Common7\Tools\VsDevCmd.bat" -arch=x64 -no_logo
where cl >nul 2>&1 || (echo VsDevCmd failed: cl.exe not on PATH & exit /b 1)
set DEPOT_TOOLS_WIN_TOOLCHAIN=0

if not exist "%SRC%\buildtools\win\gn.exe" copy /y "%SRC%\out\Default\gn.exe" "%SRC%\buildtools\win\gn.exe" >nul
for /r "%SRC%\third_party\win_build_output" %%F in (*.tlb) do if %%~zF==0 del "%%F"

cd /d "%SRC%"
echo [saturn] release build started %DATE% %TIME% > "%LOG%"
"%SRC%\buildtools\win\gn.exe" gen out\Default >> "%LOG%" 2>&1 || (echo FAILED: gn gen >> "%LOG%" & exit /b 1)
"%SRC%\third_party\ninja\ninja.exe" -C out\Default chrome mini_installer %* >> "%LOG%" 2>&1
set RC=%ERRORLEVEL%
echo [saturn] ninja exit code %RC% (%DATE% %TIME%) >> "%LOG%"
exit /b %RC%
