# Testing the research question

Can adaptive limits on face processing cut decision latency without increasing missed students or incorrect matches on a CPU laptop?

## How the pilot works

The browser renders its webcam stream directly. A separate loop submits one JPEG at a time to localhost. It waits for completion before sampling again. Its target interval is at least 260 ms with an additional minimum 50 ms gap after a response. AI boxes expire quickly and are suppressed for responses older than 450 ms. The video may update far more often than the recognition results.

YuNet runs once over the scene. Candidates with very small, cut-off, blurry or poorly lit faces are skipped. Remaining faces are ordered left to right. A rotating budget starts at four, increases up to eight below 130 ms and falls toward one above 240 ms. A moving crowd can change this ordering. No body detector or persistent body tracks are used.

SFace embeddings are compared against the enrolled lecture roster with cosine similarity. The starting score threshold is 0.50 and the runner-up margin is 0.09. Webcam mode uses the upstream MiniFASNet convention (raw BGR floats, live class 1), which differs from the conversion card. CCTV retains its V1 configuration. See https://github.com/minivision-ai/Silent-Face-Anti-Spoofing/blob/master/test.py and src/data_io/functional.py in the same repository. The threshold is 0.80. These conventions and thresholds need validation with genuine faces, printouts and replay screens in the intended setup. Three consistent matches over at least 0.55 seconds at similar positions can mark Present in a webcam session. This is not proof of liveness. Sequence checks prevent an identical request number being used twice within the same scan. They do not authenticate image origin.

## Measure on the same machine

Close the main app before benchmarking the webcam. Run in the project folder after setup.

```powershell
.\.venv\Scripts\python.exe benchmark.py --source 0 --frames 100
.\.venv\Scripts\python.exe benchmark.py --source 0 --frames 100 --detail
```

For repeatability substitute the path to a consented local recording for 0. Use identical clips with 0, 1, 5 and 10 people and varied lighting, distance and occlusion. Compare both systems on the same hardware. The script measures detector and quality work plus recognition and PAD on up to four usable crops, discards four warm-up iterations and never saves images or touches the roster. It excludes camera read time, UI, network, roster matching, adaptive scheduling and database writes. For end-to-end testing use the actual app and log the time to first correct Present mark separately. Measure camera FPS independently. An unrelated FPS measurement from a different machine is not a control.

## What was checked

- Sixteen tests cover model calls on synthetic input, rejection and consent paths, repeated frames, suggestion and manual-decision rules, correction history, authentication, persistence and exports.
- A Chromium test with simulated webcam video added a student, rejected an enrollment without a face, started a lecture, marked it manually, finalized, downloaded three formats and displayed the subject percentage. A fresh Python process read the saved record.
- synthetic.json records a Linux smoke run over 30 timed synthetic frames with a forced test crop. It is only a check that all three networks run. It does not measure recognition accuracy, classroom throughput or Windows performance.
- A physical webcam, RTSP hardware, Windows launcher, genuine match rate and spoof resistance have not been validated here.

For a paper, predefine the comparison and test with approved volunteers. Separate enrollment and evaluation sessions. Compare the original, fixed-budget face-only and adaptive versions. Report per-seat missed detections, incorrect suggestions, time to first match, manual intervention rate, latency percentiles, CPU and RAM. Record attack and genuine rejection rates separately. Include uncertain cases and disclose failures. Do not present the synthetic run as a classroom result.
