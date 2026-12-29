# Independent source checks

[Lim et al., version 1](https://doi.org/10.6084/m9.figshare.13725546.v1)
published the [USC 75-Speaker Speech MRI Database](https://sail.usc.edu/span/75speakers/).
The Figshare and [DataCite](https://api.datacite.org/dois/10.6084/m9.figshare.13725546.v1)
records specify CC BY 4.0. See [NOTICE](../../NOTICE) for the full credit,
license and edits.

## Scope

In the public metadata, sub005 comes first lexicographically among
English L1 speakers with a 5 in each quality field (video SNR, aliasing,
blurring and audio SNR). All twelve connected-reading records used
here are present with empty notes. The second reading supplies the
question and the original script supplies the phrase names. The first
reading is separate calibration for the worked solution.

| Block | Script | First slides | Second slides |
| --- | --- | --- | --- |
| 05 | Shibboleth sentences | 76–79 | 179–182 |
| 06 | Rainbow | 81–83 | 184–186 |
| 07 | Grandfather, part 1 | 85–86 | 188–189 |
| 08 | Grandfather, part 2 | 88–89 | 191–192 |
| 09 | North Wind, part 1 | 91–92 | 194–195 |
| 10 | North Wind, part 2 | 94–95 | 197–198 |

Selection was deliberate. We listened with the script visible and
chose four disjoint windows per block to include words with visible
oral contrasts, recurring phrases and neighboring words. We moved
some cuts while reviewing audio to fit the chosen phrases. In
particular we retained both pants phrases, all four North Wind
phrases and the two different cloak phrases. We checked the sound in
each final window. We fixed all 24 excerpts before running a decoder
or evaluating a solver on this question. We retained every excerpt.
The labels do not come from transcription by a model. They are the
prompted phrases on the specified experiment slides, checked against
the original recordings. Speech can run together, and nearby words
or word fragments often occur in the same clip.

### What changed after the first blind readings

The first two readers both assigned 19 to G but identified movement
for “grandfather” after the pause. This exposed a problem in a local
listening helper. A filename search for “r2” could also match the end
of “grandfather2” in the first reading. It affected four **audio
previews** for block 08. The actual renderer and source matcher use
the exact suffix `_r2_video.mp4` and had the correct second reading.

We repeated the listening check for all 24 windows against the hashed
second readings, using an exact suffix and requiring one match per
block. We changed G from “answers banana oil” to “banana oil grandfather
likes” to match the second reading across a sentence boundary. We
removed the initial article from O to avoid relying on a clipped sound.
The other two cards in that block, K and T, were complete. The video,
window boundaries, reference data, order, and grading key did not
change. We repeated the blind trials with fresh readers on the
[corrected input](../pilot/README.md).

To hear G in the original, use block 08 from frame 1604 through 1828
inclusive, about 19.261 to 21.963 seconds. Slide 192 has both sentences.
The sound is “banana oil”, a pause, then “grandfather likes”. This
command extracts just that window from a verified local copy.

```sh
ffmpeg -v error -i "$SRC/sub005_2drt_08_grandfather2_r2_video.mp4" -vn \
  -af 'aresample=16000,atrim=start_sample=308173:end_sample=351402,asetpts=PTS-STARTPTS' \
  -ac 1 /tmp/second-reading-G.wav
```

[anchors.txt](../anchors.txt) gives block, second slide, approximate
center in seconds from the source MP4 and lowercased phrase. The center
is rounded to a frame at 65040/781 fps. Keep that frame and 112 frames
on either side, for 225 frames, about 2.70 seconds of actual speech.
The displayed numbers count excerpts, not original time. The renderer
keeps source columns 15–66 and rows 5–46 (inclusive, zero-based),
magnifies this patch tenfold, adds a slot label and plays at 50 fps.
The original audio and all other areas are dropped. All clips have
the same length. Two separate permutations assign the card letters
and the display order.

[calibration.txt](../calibration.txt) follows the same **phrase** order
and gives block and approximate center for a separate performance.
The timings were chosen from the first readings by listening with the
text available before attempting transfer. They need not align
exactly. For instance, the first reading sounds like “her” in place
of “your” in the opening sentence of block 05. No clip from this
first reading occurs in the question. For G the earlier calibration
window contains “always answers” and “banana oil”. It overlaps only
part of the final card. We kept that window unchanged.

## Verify or reproduce

From the task root, use Python 3.10+, NumPy, SciPy, OpenCV and FFmpeg
with libx264. Set SRC to an empty directory outside the repository.

```sh
python3 -B authoring/source/fetch.py "$SRC"
python3 -B authoring/source/verify.py "$SRC"
python3 -B authoring/render.py "$SRC" /tmp/rebuilt.mp4 > /tmp/cards.json
python3 -B authoring/calibrate.py "$SRC" /tmp/traces.csv
```

Only fetch.py needs a network. It fetches the slides, metadata and
twelve individual ZIP members using HTTP byte ranges from
[Figshare file 26416990](https://ndownloader.figshare.com/files/26416990).
If the server does not honor ranges, use the public download and
place the listed MP4s at the top level of SRC. Save Stimuli.pptx as
stimuli.pptx and metafile_public_20210129.json as meta_speech.json.
Use [files.sha256](../files.sha256) to check the inputs. The
checksum list is over the extracted files.

The verifier checks the metadata and both slide sequences, matches
the printed card table directly to text on the slides and finds each
delivered excerpt by comparing all 225 decoded frames with every raw
candidate window. This reconstruction of the answer uses neither
permutation seed. The separate check of the calibration file uses the
card-label permutation only. The largest true RMS difference was
4.798 gray levels. The nearest wrong window was 23.195 or more
(rounded). The zero-frame offset beat each alternative from −5 to +5
for all 24 comparisons. The reconstructed order agrees exactly with
the key. Different encoder builds may produce a different MP4.

As a consistency check on phrase selection, verify.py extracts
13 cepstral coefficients every 30 ms from the original audio in
each take, aligns each first reading with each second reading by
dynamic time warping, and assigns them one to one. The 24 matches
agree with the intended card correspondences. This acoustic check
is independent of the image matching but shares the manual cut times.
It does not transcribe arbitrary speech or establish silent solvability.
