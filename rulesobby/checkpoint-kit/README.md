# Checkpoint Race Kit for Roblox Studio

Open `checkpoint-race-demo.rbxlx` and press **Play**. Cross the three numbered checkpoints in order, then reach the gold finish pad. Reset your Roblox character after checkpoint 2 to try respawning there. Use **New run** to return to the start and try for a personal best. Personal bests count only on full timed runs that meet the configured minimum.

## Use in your own place

1. In a local copy, right-click **Workspace** in Explorer and select **Insert → Import Roblox Model**. In Studio versions with an **Insert from File** option, use that command. Choose `checkpoint-race-kit.rbxmx`. Keep one `Checkpoint Race` model in the place. [Roblox model import steps](https://create.roblox.com/docs/parts/model-generation)
2. Keep `Finish` and `Checkpoints` under the model. Place your course around the pads and replace the parts in `Demo Course` as needed. The start is pad `1`. Add checkpoints by duplicating and renaming them in order (`2`, `3`, `4`, and so on). Each numbered pad is a neutral, anchored, touchable `SpawnLocation`. Move the gold `Finish` part beyond the last checkpoint.
3. Leave `Settings > SaveKey` blank for local play. For saving across visits, set it to a unique DataStore name such as `MyCourse_Race_v1` and test in a separate private published place before turning it on in your live game. A saved high checkpoint lets returning players practice from there. **New run** still starts a timed run from checkpoint 1. Use a new save key if you change the course and want to start new records.
4. Set `Settings > MinRunSeconds` to the shortest plausible full run on your course. The timer and personal best are calculated on the server. Test a full run and review any existing spawn or HUD scripts that may overlap with the kit.

To try an extension in the demo, duplicate checkpoint `3`, rename the copy `4`, and move it to where the gold finish pad was. Move the finish pad and a copy of the connecting bridge farther down the course. The HUD updates to four checkpoints when you start a playtest.

The ZIP includes the editable model, a self-contained demo place, and the three Luau source files. The HUD handles mouse, keyboard selection, and touchscreen activation through the standard Roblox button. Personal bests are per player. Use the supplied race flow for casual timed play. Competitive prizes or public rankings need their own course-specific validation.

For a saving test, reach checkpoint 2, leave, and rejoin the private test place. Confirm you resume there, then select **New run** and finish. Leave and rejoin again to check that the personal best survived. Test configuration belongs to that private experience. Studio access can write to the same store as the published place. [Roblox DataStore guide](https://create.roblox.com/docs/cloud-services/data-stores)
