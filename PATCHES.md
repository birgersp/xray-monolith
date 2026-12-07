# GAMMA engine patches

Each patch has its own branch based on `gamma-engine-build-compat` (`22e626c`). The `patched` branch combines the five fixes below. This catalog records the patch branches and test evidence as of 2026-12-07.

| Branch | Commit | What it does | In-game verification |
| --- | --- | --- | --- |
| `patch/loading-window-responsive` | `ddc77a4` | Services Windows messages during long filesystem, object, and DX11 level loads so Wine can answer GNOME’s window responsiveness checks. | The combined build completed a save load and was played. Whether the GNOME “Is Not Responding” popup stayed away during a long load has yet to be confirmed. |
| `patch/faster-startup` | `a9cf179` | Skips repeated startup scans of directories already covered by an earlier scan. Clears its scan history when a new archive is registered to preserve file precedence. | The `patched` and `patched-inspection` logs each report 17 skipped scans. Filesystem initialization took 32.8 and 33.6 seconds, respectively. The stock run logged 81.7 seconds. These were separate runs with no control for filesystem cache state, and the times cover filesystem initialization only. |
| `patch/faster-save-load` | `ecd326c` | Keeps decoded save data in memory between the same-level quickload preview and the actual load. Reuses it when the compressed bytes still match disk. `load_last_save` also avoids a duplicate file check when a game is already running. | The `patched` log records a successful load of a quicksave in 4.0 seconds. The log does not establish which command was used or whether the cache was hit. A timed in-session quickload and a check of **Load Last Save** are still open. |
| `patch/cancel-item-animations` | `2de1a23` | A Fire press cancels an active FDDA consumable animation, including smoking. A second press can fire. Canceling after consumption keeps the item consumed. | The build containing this patch was played successfully. There is no separate result recorded for canceling a cigarette or checking item consumption. |
| `patch/cancel-weapon-inspection` | `d4c78ed` | A Fire press ends the first-time weapon inspection and clears its restore timer so it cannot reset the active weapon later. A second press can fire. Audio that already started can finish. | The `patched-inspection` log confirms the new executable started and reached level loading. It ends at an empty `stack trace:` line, so the cause and the Fire behavior are both unverified in-game. A separate Lua test with GAMMA’s scripts confirmed that clearing the timer prevents a reset after switching weapons. |

For a variant with only some of the fixes, branch from `gamma-engine-build-compat` and cherry-pick the commits you want. Use a separate build directory and launch variant for each build you want to keep. See [the build and launch guide](cross-build/README.md).

```sh
git branch --list 'patch/*'
git log --first-parent --oneline gamma-engine-build-compat..patched
```
