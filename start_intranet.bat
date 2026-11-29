@echo off
setlocal
cd /d "%~dp0"

echo ClassInk Intranet - demarrage
echo.
if not exist "ClassInkIntranet.exe" (
    echo ERREUR : ClassInkIntranet.exe est introuvable dans ce dossier.
    echo Extrayez tous les fichiers du ZIP avant de lancer ce fichier.
    pause
    exit /b 1
)

echo Le serveur va demander la cle intranet.
echo La saisie de la cle sera masquee.
echo Gardez cette fenetre ouverte pendant l'utilisation.
echo.

"ClassInkIntranet.exe"
set "EXIT_CODE=%ERRORLEVEL%"

echo.
if not "%EXIT_CODE%"=="0" (
    echo Le serveur s'est arrete avec le code %EXIT_CODE%.
) else (
    echo Le serveur est arrete.
)
pause
exit /b %EXIT_CODE%
