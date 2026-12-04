# 2D Shorts pilot

Three original platformer design explainers using moving diagrams, captions, and offline narration.

| Episode | Publish title | Description |
|---|---|---|
| [Coyote time](out/coyote-time.mp4) | Why good platformers let you jump late | A 100 ms example of how to forgive late jump input. Test it at full speed on the edge of a short platform. |
| [Jump buffer](out/jump-buffer.mp4) | The fix for pressing jump before you land | A quick example of jump buffering and why the buffer should be cleared after use. |
| [Checkpoint placement](out/checkpoint-placement.mp4) | Where to put a checkpoint in a platformer | Test your respawn through one full hazard cycle, then check what the camera shows the player. |

Run from the workspace root with Python 3 and an FFmpeg build that includes `ass` and `flite`.

```powershell
python reels/pilot_2d/render.py all
python reels/pilot_2d/render.py coyote-time
```

Edit the title, on-screen copy, narration and diagram cues in [episodes.json](episodes.json). The renderer builds a 1080×1920 MP4 with burned-in captions and one locally synthesized voice track. Caption changes follow estimated word timing within each beat. Review the opening at phone size and check the full cut against its narration.

## Drawing methods and series

[draw.py](draw.py) holds the shared drawing methods for one beat: `rect`, `text`, `actor`, `card` (optionally sliding), `number_line`, `marker`, the shared `top`/`bottom` layout, and timed `captions`. Offsets are in centiseconds from the start of the beat.

An episode's `series` field picks its scene drawer in `SERIES` in [render.py](render.py). The default is `platformer`. To add a demonstration, write a scene function and register it there.

`late-value` ([puzzles.py](puzzles.py)) is the first data puzzle. It reads `values` and `replace: [old, new]`, computes sums, means and medians, and fills `{mean0}`, `{median1}` and the other placeholders in the beat text. On-screen numbers and narration share these inputs, so they always agree. `late-bus` is the sample episode:

```powershell
python reels/pilot_2d/render.py late-bus
```

[numberline.py](numberline.py) adds three number-line series, each with a sample episode:

| Episode | Series | Inputs | What it shows |
|---|---|---|---|
| `move-one-value` | `move-mean` | `values`, `move: [old, new]` | One dot slides +8. The mean marker moves 8 ÷ 4 = 2, from 6 to 8. |
| `even-median` | `even-median` | sorted `values` of even length | Six cards and no middle card. The middle pair 6 and 9 gives a median of 7.5. |
| `same-mean` | `same-mean` | `a`, `b` (equal means) | Two dot plots share a mean of 5, with ranges of 2 and 8. |

The value functions reject inputs that break an episode's premise. Examples are a moved value that isn't in the list, an odd-length set for `even-median`, or groups with different means for `same-mean`.

These samples use a synthetic voice to keep production offline. To test the commercial offer, use the same animation rules with an original screen recording or footage supplied by the buyer, then direct viewers to one specific offer using the channel profile.
