# XISpeaks

<p align="center"><img src="assets/branding/xispeaks-logo.png" alt="XISpeaks logo" width="280"></p>

XISpeaks reads Final Fantasy XI NPC dialogue aloud using local **Pocket TTS English 18M** voices. The Ashita addon sends NPC dialogue to a companion running on your PC. **Beta 5 is Windows x64 only.** Works with Ashita, including through VanaCore; neither VanaCore nor the CatsEyeXI Launcher is required.

## Install beta 5

1. Download the **Windows x64 ZIP** from [the latest release](https://github.com/lord-daeloth/XISpeaks/releases/latest). Extract it into your Ashita addons directory to create one **XISpeaks** folder. With CatsEyeXI/VanaCore, the usual path is `[Install Drive:]\Games\CatsEyeXi\catseyexi-client\Vanacore\addons\ashita\XISpeaks`; standalone Ashita users should use their own `addons\XISpeaks` directory.
2. Run **START-XISpeaks.cmd** inside that folder and keep the companion running. The package includes the EXE, runtime, public model, tokenizer, and curated voices. No Python installation, Hugging Face account, model access agreement, or first-run voice download is needed for playback.
3. In game: `/addon load XISpeaks`, then `/xis test`. Use `/xis voices` to edit NPC voices, `/xis stop` to interrupt speech, and `/xis status` to check the connection. The default local UDP port is 49152.

Press **apostrophe (`'`)** to skip the current line and continue with the next queued line. Change, disable, or reset this key in **Audio settings → Change skip hotkey** (Escape cancels key capture). The binding is saved per character and ignores chat/text entry. `/xis skip` is also available for custom Ashita bindings; `/xis stop` still clears the entire queue.

**CatsEyeXI Launcher auto-start:** Settings → Companion Apps → add **START-XISpeaks.cmd** → check **Auto-Start**. The companion then starts when the launcher opens. Starting it again replaces the existing XISpeaks companion on the same port; unrelated applications are left running.

**Upgrading:** Close the old companion and unload its addon. Back up the old XISpeaks folder, then extract into a fresh folder; do not overlay a Piper installation. Piper voice assignments cannot be reused with Pocket. For existing Pocket installations, copy your saved `companion/pocket-runtime` into the fresh install to retain personal choices; do not copy the old voice folder. Bundled defaults seed new databases only. Update launcher auto-start entries to the new START-XISpeaks.cmd if the installation path changed.

**Uninstall:** `/addon unload XISpeaks`, close the companion, remove its launcher auto-start entry if configured, and delete the XISpeaks folder. Back up `companion/pocket-runtime` first if keeping personal settings.

## Want to contribute?

We need voice approvals, NPC corrections, and volunteer voices to improve the catalog. Enable voice review in `/xis voices`; approve suitable automatic voices or make manual corrections. Keep your `companion/pocket-runtime/npcs.sqlite3` backed up. Automatic submission uploads are not enabled; for now, [open an issue](https://github.com/lord-daeloth/XISpeaks/issues) with the NPC/voice IDs and proposed correction. Do not attach your entire runtime database publicly.

For custom voices, use the separate [Pocket Cloning Studio](pocket_studio/README.md). Export the voice and metadata together, with accurate source/credit and permission notes. Creating clones needs access to the gated cloning model; playing exported voices uses only the bundled public model. The studio and maintainer tools are source workflows, not included in the player ZIPs.

## Voices and controls

Beta 5 ships the curated catalog, including custom profiles, calibrations, and NPC race/type corrections. Only voice files referenced by that catalog are packaged. New installations include curated manual NPC assignments, per-NPC tuning and valid automatic approvals. Existing databases are never overwritten. Gender, automatic-assignment eligibility, and NPC-type flags control automatic choices. Random pitch/speed fluctuations are disabled. The addon includes editable NPC-type pitch/speed, map and NPC reverb, and Play Again / Reject / Approve review controls. See [effects and review controls](docs/environment-effects.md). The addon includes unrestricted and NPC-rule-aware random voice buttons; both save a manual override. Pitch, speed, volume, NPC presets and cutscene review remain available.

Run **START-Voice-Catalog.cmd** to edit voices, preview them, and change eligibility/calibration. The editor backs up the catalog before removing entries with missing files. Multi-select removal keeps files on disk; saving applies the catalog edit.

Playback is local. Some included voices carry noncommercial licenses; others have separate attribution or permission notes. **Public availability alone is not a redistribution license.** See the release's **VOICE-LICENSES.md**, catalog metadata and [third-party notices](packaging/THIRD-PARTY.md) for the recorded terms; custom reference rights remain separate from the program license.

## Source and building

See [the Windows build guide](packaging/BUILDING.md). The project is GPL-3.0-or-later; dependencies, models and voices have their own licenses. The previous Piper release remains available as v1.0.0-beta.2. Retired engine and training tools have been removed; Git history retains earlier versions.

## NPC casting workspace

Run `START-NPC-Director.cmd` from the source checkout to browse major NPC references, compare automatic/saved/candidate voices, and save assignments to the configured live installation. The window shows its database path. `Save override` applies directly; exporting produces a separate copy. Starter biographies and dialogue samples are curated references, not automatic game DAT extraction.
