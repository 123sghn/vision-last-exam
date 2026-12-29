# Wall identity through assembly and teardown

## Source and scope

Jiayun Zhang, Petr Byvshev and Yu Xiao (2020), [A video dataset for wooden box assembly](https://zenodo.org/records/4047982), [doi:10.5281/zenodo.4047982](https://doi.org/10.5281/zenodo.4047982), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Both original recordings cover the same operation. Their published checksums were checked before extracting frames.

| Source file | Use | Zenodo MD5 |
| --- | --- | --- |
| [03_noglove_cam1_720.mp4](https://zenodo.org/records/4047982/files/03_noglove_cam1_720.mp4) | Only view supplied to the solver | `852f661e86e343e9f0d65617382a3468` |
| [03_noglove_cam2_720.mp4](https://zenodo.org/records/4047982/files/03_noglove_cam2_720.mp4) | Independent view for checking the turns and tool contacts | `0f594fe9cebc2e45f454aa9bc65b7aff` |

The source [event file](https://zenodo.org/records/4047982/files/03_noglove.csv) and [step definitions](https://zenodo.org/records/4047982/files/steps_ids.csv) identify operations 4 through 9. They contain no wall identities. The evidence for those identities is the uncut two-camera record. The lettering and the interpretation of the visible contacts are specific to this task. There is no motion sensor or official per-panel annotation.

Camera 1 runs continuously from 163.60 to 460.50 source seconds, excluding the endpoint. The crop is 400 × 246 at (496, 300) in the original 1280 × 720 image, scaled by two. An opaque strip covers the upper 90 source pixels of the crop during five intervals when the worker leans in. No decisive turn occurs in those intervals. The edited video adds a 66-frame labeled freeze and samples the 60 fps recording at variable strides for 30 fps playback. The key turns play at original speed. The output has 2,351 H.264 frames, no audio and no copied source metadata. The two evidence sheets use separate, tighter crops of the source videos and add review labels. Their clocks differ slightly. Inspect nearby source frames when checking a fast motion.

## Evidence and replay

Frame numbers below start at zero in the **delivered MP4**. The numbers printed on [assembly.jpg](assembly.jpg) and [teardown.jpg](teardown.jpg) are **source** times and frame indices. Far means toward the worker, near means toward camera 1. Use the tabs on the frame to distinguish movement of the walls from movement of the lid.

| Task frames | Observation and deduction |
| --- | --- |
| 0–123 | The sides around the opening read C, A, D, B from top clockwise. The top tips away while A stays on the right. With the notched base on top the walls read C, A, D, B in far, right, near, left order. |
| 228–357 | The base turns away and ends underneath. Left and right hold their positions. The near wall is now C. |
| 420–588 | The middle tab on the lower edge of C moves to the right. The loose lid lifts and turns separately. The walls now read A, C, B, D. Camera 2 shows the same motion beneath the lid. |
| 636–808 | The tape goes on the left, then on the right. The lid tips toward the camera, carrying the far edge upward. The hinge line spans the top of the vertical lid. |
| 808–1175, 1449–1806 | The screwdriver works first on the right hinge and then on the left. Between operations the lid goes horizontal and returns to the same vertical pose. Removal starts on the left. After the lid comes off the remaining hinge is visible on the right. |
| 1851–2002 | The exposed hinged wall swings down toward the viewer while the base comes up. The frame goes over a loose block. The first blows start with A facing the camera. |
| 2077–2132 | While the mallet is down, the front-right joint sweeps across the front. The former right wall C faces the camera for the second bout. The frame reads D, B, C, A. |
| 2210–2273 | Once the base and block are removed, the worker grips the left wall low and lifts the right end of the near wall. Follow C into the left side of the standing opening and B across its top. Read this pose before the final tilt collapses the joints. |

These are identities of rigid pieces and ordered tool contacts. No angle or elapsed-time tolerance enters the score. The reference program matches the opening letters against a fixed alphabet raster (solution/glyphs.png), then replays the transcribed motions as permutations of six face positions. The authoring check uses a separate four-wall calculation. Both depend on interpreting the visible motion. Neither estimates an unconstrained trajectory.

## Controls and limits

The four labels were assigned in one draw with `secrets.SystemRandom().sample("ABCD", 4)` and fixed for reproduction. This is a single chronological operation. Under uniform relabeling, even knowing all actions and the unlabeled geometry, a media-blind guess matches only one of 24 possible assignments (4.17%). All four labels occur in the complete response. The six fields are related, so multiplying six independent guessing rates would overstate difficulty. This calculation does not apply once a solver sees the opening labels.

The accompanying check enumerates all 24 relabelings. It also tests two tempting simplifications. Assuming only the lid rotates during fitting changes all six fields. Skipping only the later turn between mallet bouts preserves every tape and hinge answer but changes both remaining fields. The last tip also requires tracking which wall rises. A patient viewer may still solve this with a small number of carefully selected frames. These controls establish dependence on the turns, without measuring human or model difficulty.

D04 Industrial Engineering, II. Hyper-Capacity. The task asks for persistent part identities across changing joins, hand occlusions and a teardown. [game-rubik-blind-001](https://github.com/vision-last-exam/vision-last-exam/tree/main/tasks/game-rubik-blind-001) follows internal puzzle moves. [PR 266](https://github.com/vision-last-exam/vision-last-exam/pull/266) follows tumbles of several solid dice. [PR 222](https://github.com/vision-last-exam/vision-last-exam/pull/222) estimates continuous motion metrics. Here the loose lid moves independently before it joins the frame, and a later change in the frame's orientation affects the tool-contact history.

## Reproduction

Run from the task directory. For the optional rebuild, place both original MP4s under their published names in a separate source directory. Use Python 3, NumPy, OpenCV and FFmpeg with libx264. The local reproduction used OpenCV 5.1.0 and FFmpeg 9.0. Codec versions can change the resulting bytes.

```sh
python3 -B authoring/check.py
python3 -B authoring/rebuild.py SOURCE_DIR OUTPUT_DIR
```

The first command checks the delivered media hash and the discrete replay. The second writes a new MP4 and both review sheets, leaving the task untouched when a separate output directory is used. No source downloads occur in either command.

## Packaged-input pilot

[Setup, input hashes, observed scores and limitations](pilot/README.md).
