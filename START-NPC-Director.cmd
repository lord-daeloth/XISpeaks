@echo off
cd /d "%~dp0"
start "" /b "%~dp0build\pocket-env\Scripts\pythonw.exe" "%~dp0npc_director\app.py" %*
