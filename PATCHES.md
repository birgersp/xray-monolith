# GAMMA engine patches

The active `patched` build targets Modded Exes MT-TEST 2026.11.27 (upstream `707ca76`). Each patch branch starts from `gamma-engine-build-compat-november` (`d83c0b7`). The playtest results below are from the previous May base. Repeat the checks in GAMMA 0.9.5.1 with the November port.

| Branch | Commit | What it does | In-game verification |
| --- | --- | --- | --- |
| `patch/november-loading-window-responsive` | `48001bb`, `c69409f` | Services Windows messages during long filesystem, object, and DX11 level loads so Wine can answer GNOME’s window responsiveness checks. | GNOME still showed the popup during F9 quickload before the follow-up. The follow-up adds checks during object teardown and Lua setup, and needs an in-game check on the November base. |
| `patch/november-faster-startup` | `fbb12b4` | Skips repeated startup scans of directories already covered by an earlier scan. Clears its scan history when a new archive is registered to preserve file precedence. | The `patched` and `patched-inspection` logs each report 17 skipped scans. Filesystem initialization took 32.8 and 33.6 seconds, respectively. The stock run logged 81.7 seconds. These were separate runs with no control for filesystem cache state, and the times cover filesystem initialization only. |
| `patch/november-faster-save-load` | `121f36e`, `d4fc0d4` | Keeps decoded save data in memory between the same-level quickload preview and the actual load. Reuses it when the compressed bytes still match disk. `load_last_save` also avoids a duplicate file check when a game is already running. | The `patched` log records a successful load of a quicksave in 4.0 seconds. The log does not establish which command was used or whether the cache was hit. A timed in-session quickload and a check of **Load Last Save** are still open. |
| `patch/november-cancel-item-animations` | `4356174` | A Fire press cancels an active FDDA consumable animation, including smoking. A second press can fire. Canceling after consumption keeps the item consumed. | The build containing this patch was played successfully. There is no separate result recorded for canceling a cigarette or checking item consumption. |
| `patch/november-cancel-weapon-inspection` | `23ad9fc` | A Fire press ends the first-time weapon inspection and clears its restore timer so it cannot reset the active weapon later. A second press can fire. Audio that already started can finish. | A separate Lua test with GAMMA’s scripts confirmed that clearing the timer prevents a reset after switching weapons. Fire cancellation still needs an in-game check. |
| `patch/november-show-quickload-screen-early` | `b0a284f` | Draws the loading screen before clearing the current level on a same-level or cross-level quickload. | Verify that the screen replaces the gameplay image before teardown after pressing F9. |
| `patch/november-birgersp-version` | `9dc9a4c` | Reports the November upstream release number to scripts and appends `birgersp patch` to the version text. | Check the startup log for `Modded Exes MT-TEST version 2026.11.27 birgersp patch`. |

## Upstream issues

On 2026-12-07, a search of open and closed issues in [the upstream engine tracker](https://github.com/themrdemonized/xray-monolith/issues) found no direct match for the five patches available at the time.

| Patch | Related report |
| --- | --- |
| `patch/november-loading-window-responsive` | A loading-screen freeze triggered by long Japanese text. The search found no report of GNOME marking the window unresponsive during an otherwise successful load. [Engine #428](https://github.com/themrdemonized/xray-monolith/issues/428) |
| `patch/november-faster-startup` | In-game stutter and rendering performance after an engine update. The search found no report of duplicate startup directory scans. [Engine #543](https://github.com/themrdemonized/xray-monolith/issues/543) |
| `patch/november-faster-save-load` | An in-session load bug with `mt_scheduler 1`. The search found no report of duplicate save decoding or a request to speed up **Load Last Save**. [Engine #731](https://github.com/themrdemonized/xray-monolith/issues/731) |
| `patch/november-cancel-item-animations` | GAMMA’s quick melee animation fails with spawn antifreeze enabled. The search found no request to cancel FDDA consumable animations. [Engine #283](https://github.com/themrdemonized/xray-monolith/issues/283) |
| `patch/november-cancel-weapon-inspection` | A level-transition crash report mentions Doom-like weapon inspection in its mod list. The search found no request to cancel the first-time inspection. [Engine #848](https://github.com/themrdemonized/xray-monolith/issues/848) |

A search of the [public GAMMA issue tracker](https://github.com/Grokitach/Stalker_GAMMA/issues) also found no direct match for either animation patch.

## Build with selected patches

For a variant with only some of the fixes, branch from `gamma-engine-build-compat-november` and cherry-pick the commits you want. Use a separate build directory and launch variant for each build you want to keep. See [the build and launch guide](cross-build/README.md).

```sh
git branch --list 'patch/november-*'
git log --first-parent --oneline gamma-engine-build-compat-november..patched
```
