# Pocket Voice Catalog Editor

Run START-Voice-Catalog.cmd beside the installed addon. The bundled Windows EXE needs no Python or Hugging Face login. Save catalog updates the companion on its next request; NPC overrides remain intact except references to removed voices.

Select one voice to edit its label, gender (m/f/a/u), accent, automatic assignment flags, NPC types, speed and volume. Ctrl/Shift-select to bulk-edit gender, accent and eligibility. Search and gender/accent/NPC filters remain available.

Preview uses unsaved edits and the companion's public English 18M model. It reports peak, RMS dBFS and duration. Fixed seed mode is recommended for comparison; New seed changes the reference. Zero noise uses temperature zero, which can produce unnatural pacing or generation-limit warnings in Pocket. Model loading is cached between previews.

Add voice imports a .safetensors state exported specifically for english_18m_2026-10. Architecture is validated, but matching export provenance is still required. One file represents one voice; Pocket uses one speaker per state. Newly added voices are manual-only until enabled. Remove affects the catalog, not shared state files. Save makes timestamped catalog backups and rejects concurrent edits.

Source checkout: START-Voice-Catalog.cmd targets the installed CatsEyeXI Pocket catalog if present, otherwise the source pocket_voices/catalog.json. You can also run voice_editor/app.py --catalog PATH to target another Pocket catalog. The catalog path is shown at startup.

Both Halver volunteer test states have been retired; Halver uses normal automatic assignment until a new profile is created.

On opening or reloading, entries whose .safetensors files are missing are removed automatically. The original catalog is backed up in catalog-backups and the editor reports the removal count. Invalid paths and corrupt existing voice files still report errors.


## Batch volume pass

Run `CALIBRATE-Voice-Volumes.cmd` from the project folder (uses the local Pocket build environment). Close the catalog editor first. This processes every voice in the installed catalog with fixed seed 42 and:

> Welcome, adventurer. There is much we have yet to discover beyond these walls.

Voices already between -21 and -18 RMS dBFS are unchanged. Other voices target -19.5 dBFS using the same gain and soft-limiter as playback; speed and all other metadata stay unchanged. Values remain within the catalog's 0–300% volume range. Unreachable targets and individual synthesis errors are reported, so check the final counts. Failed voices retain their original setting.

A backup is saved under `companion/pocket_voices/catalog-backups`. Before/proposed catalogs and a per-voice JSON report (RMS, peak, duration and old/new volume) go under `companion/pocket-runtime/volume-calibration`. Ctrl+C cancels without applying the pass. Changes are saved together at the end; a catalog edited during the run is not overwritten. Reopen the editor afterward; the running companion reloads the updated catalog automatically.

For a report-only trial, run `build/pocket-env/Scripts/python.exe scripts/calibrate_pocket_volume.py --limit 3`. Omit `--limit` for a full dry run; add `--apply` to save. Use `--companion PATH` and optionally `--catalog PATH` for other installations. These measurements exclude global/NPC volume and environmental effects; they match the catalog's dry preview.

### Random audition lines

Catalog includes the same 120-line audition collection as Voice Review. With **Random line each preview** enabled, Preview picks one nonempty line and avoids an immediate repeat. Edit the sample box to supply your own collection, one sample per line. **Reset sentence collection** restores the defaults. **Use calibration sentence** selects the fixed calibration text and turns random selection off for consistent speed/volume comparisons. The selected audition line is shown below the controls; random text selection does not change the synthesis seed.
