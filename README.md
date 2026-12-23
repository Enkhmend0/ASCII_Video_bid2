# Бид 2 · Crimson ASCII Reel

A 30-second vertical ASCII edit of Rokit Bay’s live performance. The renderer follows the original camera cuts from 0:39 to 1:09, converts the cropped frames into colored characters, and draws synchronized Mongolian captions, highlighted Python code, and an audio waveform. The export carries the original stereo audio.

[Download the finished MP4](Bid2-Crimson.mp4) · [Original performance](https://www.youtube.com/watch?v=D7PrtlBT5JU&t=39s)

## Run on macOS

Use Python 3.9 or newer and the Xcode Command Line Tools. If `clang --version` is unavailable, run `xcode-select --install`. The renderer uses the Menlo and Arial Bold fonts supplied with macOS.

From the repository, create a virtual environment and install the dependencies.

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

Pass your local copy of the original 1280 × 720, 25 fps MP4 as the input. Use the same live cut as the linked performance. The crowd shots, crop positions, and caption cues are timed to that edit.

```sh
python bid_2.py "/path/to/original-video.mp4"
```

Open `rendered/Bid2-Crimson.mp4` when the command finishes. The output is 1080 × 1920 with 750 frames at 25 fps. Use `--output /path/to/reel.mp4` to save elsewhere. Use a fresh filename when rerunning.

## Adjust the edit

- `bid_2.py` contains the crop keyframes, glyphs, color grading, code panel, and word-level cue times. The code panel reads the same rendering functions that produce the picture.
- `lyrics.txt` contains the caption lines and their start times in seconds relative to the 30-second excerpt. Word highlighting uses the approximate timings in `sync` in the Python file.
- `media.m` uses AVFoundation to read waveform samples and combine the silent render with the original audio excerpt.
