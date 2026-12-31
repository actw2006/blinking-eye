# ASCII Blinking Eyes

Turns a video of blinking eyes into an ASCII animation, with a scatter intro.

## Setup (Mac)

```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

## Run
When the first frame appears, drag a box around the eyes.
Put your own video in this folder, name it `eyes.mp4`, then:

```bash
python3 main.py
```

Press `Esc` or close the window to stop.

## Settings

Change `COLS`, `FPS` or `INTRO_DURATION` at the top of `main.py`.
