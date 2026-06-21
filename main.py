import sys
import os
import argparse

# Add src directory to path so we can import project modules
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "src"))

from game_engine import GameEngine

def main():
    # Setup CLI arguments
    parser = argparse.ArgumentParser(description="Finger Tracking Arcade Game using OpenCV and MediaPipe")
    parser.add_argument(
        "-c", 
        "--camera", 
        type=int, 
        default=0, 
        help="Webcam input camera index (default: 0)"
    )
    args = parser.parse_args()

    print("====================================================")
    print("            NEON FINGER TRACKING ARCADE             ")
    print("====================================================")
    print("[*] Initializing Game Engine...")
    print(f"[*] Target Camera Index: {args.camera}")
    print("\n[Controls]")
    print("  - Move your index finger in front of the webcam to steer.")
    print("  - Raise your hand high in the camera to START / RESTART.")
    print("  - SPACE : Manual Start / Restart.")
    print("  - ESC / P : Pause / Resume gameplay.")
    print("  - Q : Exit to previous menu or close game.")
    print("====================================================")

    try:
        # Initialize and launch game engine
        engine = GameEngine(cam_index=args.camera)
        engine.run()
    except Exception as e:
        print(f"\n[Fatal Crash] An unexpected error occurred: {e}", file=sys.stderr)
        import traceback
        traceback.print_exc(file=sys.stderr)
        sys.exit(1)

if __name__ == "__main__":
    main()
