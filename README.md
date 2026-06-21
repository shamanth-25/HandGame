# Neon Finger Tracking Arcade Game

An interactive, high-performance finger-tracking arcade game built using computer vision, OpenCV, MediaPipe Hands, and Pygame.

## Features
- **Decoupled Architecture**: Webcam frame processing runs in a background thread to lock the game display at a fluid 60 FPS.
- **Damped Coordination**: 2D One Euro Filter prevents cursor jitter caused by index finger micro-motions.
- **Neon Aesthetic**: Retro-futuristic theme with scrolling grids, trail particles, and glowing objects.

---

## Installation

1. Create a Python virtual environment:
   ```bash
   python3 -m venv venv
   source venv/bin/activate
   ```
2. Install the pinned dependencies:
   ```bash
   pip install -r requirements.txt
   ```
3. Ensure the pre-trained MediaPipe hand model (`hand_landmarker.task`) is present at the root of the project.

---

## Usage

Start the game using the Python interpreter:
```bash
python main.py
```
To select a non-default webcam (index 1):
```bash
python main.py --camera 1
```

### Controls
- **Steer Cursor**: Move your index finger in the camera frame.
- **Start / Restart**: Raise your hand high or press the **SPACEBAR**.
- **Pause / Resume**: Press **ESC** or **P**.
- **Quit**: Press **Q**.

---

## Testing

Run the automated headless test suite:
```bash
python -m unittest tests/test_game.py
```

---

## Contributing

1. Fork the repository.
2. Create a feature branch: `git checkout -b feature/amazing-feature`.
3. Verify changes with the unit test suite.
4. Open a Merge Request / Pull Request.

---

## License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.
