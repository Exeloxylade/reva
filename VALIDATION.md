# REVA 2.0 RC 1 validation

## Existing production compatibility

Windows local test, 18 December 2026. Baseline commit `5c498aa` remains in the production checkout. All trial renders and notes used isolated destinations. No new creative approval was recorded on a real episode.

| Check | Observed result |
|---|---|
| Production style inventory | 5 approvals and 237 protected files verified |
| Style package restore | Each of 5 standalone ZIPs restored independently and passed its own lock checks |
| Project style fingerprints | 11 matched. Two showcase profiles remain unlocked by design. |
| Fixed-time benchmark | 10 reference frames from a Short and the first chapter of a long video |
| Local test suite | 96 pre-existing tests passed. 10 additional release tests passed in follow-up runs. |
| Browser exercise | Library search, annotation, checkpoint save and wipe, scene and cut decisions on a disposable fixture |
| Incremental export | 2 independent 1080p scenes. An edit invalidated approval, reused the first clip and rebuilt the second. FFprobe confirmed 12 frames and audio. |
| Planning | 13 dispatch beats recovered from the existing Short, matched with words and sound events and exported as a silent animatic |
| Optional inputs | Synthetic retention data and a mocked chat-completions response. No live provider or YouTube connection. |

## Full Short comparison

The archived Short `short-fed-425-dotcom` has a 54.70 s HTML timeline and a 54.362 s mix. Rendering every HTML frame at 24 fps produced 1,313 frames and a 0.346 s mismatch. Inspection flagged that mismatch. The stored MP4 uses 1,304 frames. Its pointing pose differs from the current source at about 7.75 seconds.

For a controlled comparison, both engines rendered their respective source copies with the same 54.333 s end, the same unmodified mix, 1080 × 1920 at 24 fps, three workers, PNG capture and CPU H.264. The ending was specified only in disposable test copies. Neither the saved source nor the published output was replaced.

**All 1,304 decoded frames matched.** The two rendered MP4s had identical SHA-256 digests and matching decoded audio. The picture/sound length difference was 0.029 s. The sampled inspection returned no warnings. The [machine-readable comparison](studio/validation/short-comparison.json) records the hashes.

The old MP4 is a different reference from a fresh render of the current source. Do not treat visual agreement between the two engines as a guarantee for all historical cuts.

## Limits

Ten projects lack a local master mix, including the active long episode. Preserve the original media if recovered. Long-form verification covered samples, not a full episode. No new production cut, new style version, independent host or second model has been approved through this test. See [release criteria](ROADMAP.md).
