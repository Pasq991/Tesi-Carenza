@echo off
title Avvio Dashboard Data Warehouse
cd /d "%~dp0"

echo Avvio della Dashboard in corso, attendere qualche secondo...
"phytonPortable\WPy64-314110\python\python.exe" -m streamlit run "dashboard.py"

pause