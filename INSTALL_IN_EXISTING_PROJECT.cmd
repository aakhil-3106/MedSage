@echo off
setlocal
set "TARGET=%USERPROFILE%\Downloads\MedSage"
if not exist "%TARGET%\.git" (
  echo Existing repository not found at %TARGET%.
  echo Run START_MEDSAGE.cmd in this extracted folder instead.
  pause
  exit /b 1
)
echo Installing MedSage Local Edition into %TARGET%.
echo Existing source files and requirements will be backed up before replacing them.
echo Your .env, .git directory, license and existing data are preserved.
set "BACKUP=%TARGET%\medsage-backup-%RANDOM%%RANDOM%"
mkdir "%BACKUP%"
for %%D in (app static templates) do if exist "%TARGET%\%%D" xcopy "%TARGET%\%%D" "%BACKUP%\%%D\" /E /I /Y >nul
for %%F in (README.md requirements.txt ingest.py .gitignore) do if exist "%TARGET%\%%F" copy /Y "%TARGET%\%%F" "%BACKUP%\%%F" >nul
for %%D in (app static templates) do xcopy "%~dp0%%D" "%TARGET%\%%D\" /E /I /Y >nul
for %%F in (README.md requirements.txt ingest.py START_MEDSAGE.cmd .env.example) do copy /Y "%~dp0%%F" "%TARGET%\%%F" >nul
if not exist "%TARGET%\data" mkdir "%TARGET%\data"
(
  echo.
  echo # MedSage local data and credentials
  echo .env
  echo data/*.pdf
  echo data/*.sqlite3*
  echo data/*.db*
  echo medsage-backup-*/
) >> "%TARGET%\.gitignore"
echo Installed. Starting MedSage now...
cd /d "%TARGET%"
call START_MEDSAGE.cmd
