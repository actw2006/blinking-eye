import cv2
import numpy as np
import pygame
import random
import sys
from pathlib import Path

# --- Configuration ---
VIDEO_PATH = str(Path(__file__).with_name("eyes.mp4"))  # eyes.mp4 next to this file
COLS = 140                # Number of ASCII characters horizontally
CELL_W = 8                # Width of each character cell (pixels)
CELL_H = 12               # Height of each character cell (pixels)
FONT_SIZE = 12
FPS = 30
INTRO_DURATION = 2.5      # Seconds for the scatter-to-eyes intro animation

# Dark-to-bright ASCII characters
ASCII_CHARS = " .:-=+*#%@"


def fit(w, h):
    """Returns a size with the same shape that fits on the screen."""
    screen_w, screen_h = pygame.display.get_desktop_sizes()[0]
    scale = min(1.0, screen_w * 0.9 / w, screen_h * 0.8 / h)
    return max(1, int(w * scale)), max(1, int(h * scale))


def select_eyes(path):
    """Shows the first frame so you can drag a box around the eyes."""
    cap = cv2.VideoCapture(path)
    ok, frame = cap.read()
    cap.release()
    if not ok:
        print(f"Error: Could not open video '{path}'")
        sys.exit(1)

    h, w = frame.shape[:2]
    view_w, view_h = fit(w, h)
    small = cv2.cvtColor(cv2.resize(frame, (view_w, view_h)), cv2.COLOR_BGR2RGB)
    picture = pygame.image.frombuffer(small.tobytes(), (view_w, view_h), "RGB")
    screen = pygame.display.set_mode((view_w, view_h))
    pygame.display.set_caption("Drag a box around the eyes")
    start = None

    while True:
        screen.blit(picture, (0, 0))
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                sys.exit()
            elif event.type == pygame.MOUSEBUTTONDOWN:
                start = event.pos
            elif event.type == pygame.MOUSEBUTTONUP and start:
                box = pygame.Rect(start, (event.pos[0] - start[0], event.pos[1] - start[1]))
                box.normalize()
                start = None
                if box.width > 20 and box.height > 10:
                    sx, sy = w / view_w, h / view_h
                    return (int(box.x * sx), int(box.y * sy),
                            int(box.width * sx), int(box.height * sy))
        if start:
            x, y = pygame.mouse.get_pos()
            box = pygame.Rect(start, (x - start[0], y - start[1]))
            box.normalize()
            pygame.draw.rect(screen, (255, 255, 255), box, 2)
        pygame.display.flip()
        pygame.time.wait(16)


def load_video_frames(path, cols, box):
    """Loads video frames, computes a global contrast range, and maps them to ASCII."""
    cap = cv2.VideoCapture(path)
    if not cap.isOpened():
        print(f"Error: Could not open video '{path}'")
        sys.exit(1)

    raw_frames = []
    rows = None

    while True:
        ret, frame = cap.read()
        if not ret:
            break

        x, y, bw, bh = box
        gray = cv2.cvtColor(frame[y:y + bh, x:x + bw], cv2.COLOR_BGR2GRAY)
        if rows is None:
            h, w = gray.shape
            # Adjust height for rectangular monospace character aspect ratio
            aspect_ratio = h / w
            rows = int(aspect_ratio * cols * (CELL_W / CELL_H))

        small = cv2.resize(gray, (cols, rows), interpolation=cv2.INTER_AREA)
        raw_frames.append(small.astype(np.float32))

    cap.release()

    if not raw_frames:
        print("Error: No frames found in video.")
        sys.exit(1)

    # Fixed contrast range for the whole video (prevents flickering)
    stack = np.stack(raw_frames, axis=0)
    lo, hi = np.percentile(stack, 5), np.percentile(stack, 95)
    if hi - lo < 1e-5:
        hi = lo + 1.0

    ascii_frames = []
    num_chars = len(ASCII_CHARS) - 1

    for frame in raw_frames:
        normalized = np.clip((frame - lo) / (hi - lo), 0.0, 1.0)
        indices = (normalized * num_chars).astype(np.int32)
        ascii_frames.append(indices)

    return ascii_frames, rows


def main():
    pygame.init()
    box = select_eyes(VIDEO_PATH)
    print("Loading and processing video frames...")
    ascii_frames, rows = load_video_frames(VIDEO_PATH, COLS, box)
    win_w = COLS * CELL_W
    win_h = rows * CELL_H

    window = pygame.display.set_mode(fit(win_w, win_h))
    screen = pygame.Surface((win_w, win_h))  # draw here, then shrink to fit
    pygame.display.set_caption("ASCII Eyes")
    clock = pygame.time.Clock()

    # Load a monospace font
    font = pygame.font.SysFont("consolas,courier,monospace", FONT_SIZE, bold=True)

    # Pre-render each ASCII character surface for fast drawing
    char_surfaces = [
        font.render(ch, True, (240, 240, 240)) for ch in ASCII_CHARS
    ]

    # Prepare random starting positions for the intro scatter animation
    first_frame = ascii_frames[0]
    particles = []
    for r in range(rows):
        for c in range(COLS):
            char_idx = first_frame[r, c]
            if char_idx == 0:  # Skip blank space characters
                continue
            target_x = c * CELL_W
            target_y = r * CELL_H
            start_x = random.randint(-50, win_w + 50)
            start_y = random.randint(-50, win_h + 50)
            particles.append((start_x, start_y, target_x, target_y, char_idx))

    running = True
    frame_idx = 0
    elapsed = 0.0

    while running:
        dt = clock.tick(FPS) / 1000.0
        elapsed += dt

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
                running = False

        screen.fill((5, 5, 5))  # Near-black background

        if elapsed < INTRO_DURATION:
            # Ease-out cubic interpolation for the scatter-to-target intro
            t = min(elapsed / INTRO_DURATION, 1.0)
            ease = 1 - (1 - t) ** 3

            for sx, sy, tx, ty, char_idx in particles:
                x = sx + (tx - sx) * ease
                y = sy + (ty - sy) * ease
                screen.blit(char_surfaces[char_idx], (int(x), int(y)))
        else:
            # Play the looping ASCII video
            grid = ascii_frames[frame_idx]
            for r in range(rows):
                y = r * CELL_H
                row_data = grid[r]
                for c in range(COLS):
                    char_idx = row_data[c]
                    if char_idx > 0:
                        screen.blit(char_surfaces[char_idx], (c * CELL_W, y))

            frame_idx = (frame_idx + 1) % len(ascii_frames)

        window.blit(pygame.transform.smoothscale(screen, window.get_size()), (0, 0))
        pygame.display.flip()

    pygame.quit()


if __name__ == "__main__":
    main()
