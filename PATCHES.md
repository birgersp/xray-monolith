# GAMMA engine patches

The current base is Modded Exes MT-TEST 2026.11.27, upstream `707ca76`. Each patch has one branch based on `gamma-engine-build-compat` (`d83c0b7`). When GAMMA updates its engine, port each still-needed patch under the same branch name and integrate the current branches into `patched`.

| Branch | Commit | What it does | In-game verification |
| --- | --- | --- | --- |
| `patch/loading-window-responsive` | `48001bb`, `c69409f` | Services Windows messages during long filesystem, object, and DX11 level loads so Wine can answer GNOME’s window responsiveness checks. | GNOME still showed the popup during F9 quickload before the follow-up. The follow-up adds checks during object teardown and Lua setup, and needs an in-game check on the November base. |
| `patch/faster-startup` | `fbb12b4` | Skips repeated startup scans of directories already covered by an earlier scan. Clears its scan history when a new archive is registered to preserve file precedence. | The November patched log recorded 17 skipped scans and 37.3 seconds of filesystem initialization. The stock November log recorded 81.6 seconds. Disk cache state was uncontrolled across runs. |
| `patch/faster-save-load` | `121f36e`, `d4fc0d4` | Keeps decoded save data in memory between the same-level quickload preview and the actual load. Reuses it when the compressed bytes still match disk. `load_last_save` also avoids a duplicate file check when a game is already running. | The November patched log recorded successful save loads. The cache hit and its effect on timing remain unmeasured. |
| `patch/cancel-item-animations` | `4356174` | A Fire press cancels an active FDDA consumable animation, including smoking. A second press can fire. Canceling after consumption keeps the item consumed. | Canceling a cigarette with Fire and checking item consumption still need an in-game test. |
| `patch/cancel-weapon-inspection` | `b25c425` | A Fire press ends GAMMA 0.9.5.1’s first-time weapon inspection without firing. It handles the active inspection and a just-requested inspection in the weapon’s bore state. The next Fire press can shoot. Audio that already started can finish. | Test Fire during first-time inspection, then press Fire again after the weapon returns to idle. |
| `patch/show-quickload-screen-early` | `b0a284f` | Draws the loading screen before clearing the current level on a same-level or cross-level quickload. | Verify that the screen replaces the gameplay image before teardown after pressing F9. |
| `patch/wild-territory-minimap` | `dd2cdb4` | Joins the Wild Territory and Rostok map textures on the Wild Territory HUD. The HUD updates its centre and heading before placing markers. | Geometry checked separately. In-game test pending. Enter from Rostok with a tracked task, turn in place, then walk west across the map boundary. Check that the terrain stays visible and the arrow stays on the rim. |
| `patch/birgersp-version` | `9dc9a4c`, `4bf67b0`, `790baf0` | Reports the November upstream release number to scripts and appends `birgersp patch` to the engine log and GAMMA’s main-menu version label. | The November startup log confirms the engine suffix. The menu label still needs a visual check. |

## Current engine compatibility

- Upstream save metadata can identify the saved level without looking up the spawn file. The save-load patch keeps this fast path and reuses the decoded save across the preview and actual load.
- Upstream’s `g_loading_screen_early` option selects destination artwork for zone transitions. The early F9 patch still supplies the draw before the current level is cleared.
- GAMMA 0.9.5.1 tracks weapon inspection by weapon ID and bore state. The replacement patch uses that state and the mod’s `unset()` function.
- The Rostok entrance places the player at X = 31.43 m. The Wild Territory map (`l06_rostok`) ends at X = 0. The HUD uses the Rostok map (`l05_bar`) east of that line when the two maps share an edge and have the same north and south bounds. The PDA, saves and entry coordinates stay unchanged.

## Upstream issues

On 2026-12-07, a search of open and closed issues in [the upstream engine tracker](https://github.com/themrdemonized/xray-monolith/issues) found no direct match for the five patches available at the time.

| Patch | Related report |
| --- | --- |
| `patch/loading-window-responsive` | A loading-screen freeze triggered by long Japanese text. The search found no report of GNOME marking the window unresponsive during an otherwise successful load. [Engine #428](https://github.com/themrdemonized/xray-monolith/issues/428) |
| `patch/faster-startup` | In-game stutter and rendering performance after an engine update. The search found no report of duplicate startup directory scans. [Engine #543](https://github.com/themrdemonized/xray-monolith/issues/543) |
| `patch/faster-save-load` | An in-session load bug with `mt_scheduler 1`. The search found no report of duplicate save decoding or a request to speed up **Load Last Save**. [Engine #731](https://github.com/themrdemonized/xray-monolith/issues/731) |
| `patch/cancel-item-animations` | GAMMA’s quick melee animation fails with spawn antifreeze enabled. The search found no request to cancel FDDA consumable animations. [Engine #283](https://github.com/themrdemonized/xray-monolith/issues/283) |
| `patch/cancel-weapon-inspection` | A level-transition crash report mentions Doom-like weapon inspection in its mod list. The search found no request to cancel the first-time inspection. [Engine #848](https://github.com/themrdemonized/xray-monolith/issues/848) |

A search of the [public GAMMA issue tracker](https://github.com/Grokitach/Stalker_GAMMA/issues) also found no direct match for either animation patch.

## Build with selected patches

For a variant with only some of the fixes, branch from `gamma-engine-build-compat` and merge the patch branches you want. Use a separate build directory and launch variant for each build you want to keep. See [the build and launch guide](cross-build/README.md).

```sh
git branch --list 'patch/*'
git log --first-parent --oneline gamma-engine-build-compat..patched
```
