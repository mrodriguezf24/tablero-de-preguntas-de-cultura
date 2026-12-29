@echo off
chcp 65001 >nul
title 100 Mexicanos Dijeron - servidor compartido
cd /d "%~dp0.."
py -3 --version >nul 2>&1 && (py -3 servidor.py --compartir & goto fin)
python --version >nul 2>&1 && (python servidor.py --compartir & goto fin)
if exist "%USERPROFILE%\anaconda3\python.exe" ("%USERPROFILE%\anaconda3\python.exe" servidor.py --compartir & goto fin)
echo No encontre Python. Instalalo desde https://www.python.org/downloads/ y vuelve a abrir este archivo.
:fin
pause
