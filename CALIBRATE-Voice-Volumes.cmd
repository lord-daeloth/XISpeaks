@echo off
cd /d "%~dp0"
echo XISpeaks volume calibration - seed 42, target -21 to -18 dBFS
echo Close the catalog editor first. A backup is saved before applying changes.
echo This can take a while. Press Ctrl+C to cancel without applying changes.
"%~dp0build\pocket-env\Scripts\python.exe" "%~dp0scripts\calibrate_pocket_volume.py" --apply %*
pause
