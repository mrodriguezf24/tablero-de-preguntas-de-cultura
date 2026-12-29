@echo off
chcp 65001 >nul
title 100 Mexicanos Dijeron
cd /d "%~dp0"
py -3 --version >nul 2>&1 && (py -3 servidor.py & goto fin)
python --version >nul 2>&1 && (python servidor.py & goto fin)
if exist "%USERPROFILE%\anaconda3\python.exe" ("%USERPROFILE%\anaconda3\python.exe" servidor.py & goto fin)
echo No encontre Python. Instalalo desde https://www.python.org/downloads/ y vuelve a abrir este archivo.
:fin
pause
