import os

# Screen Settings
SCREEN_WIDTH = 1024
SCREEN_HEIGHT = 768
TARGET_FPS = 60

# Neon Color Palette (Modern Dark / Space theme)
COLOR_BG = (10, 10, 18)          # Very dark blue-gray
COLOR_GRID = (25, 25, 40)        # Grid lines
COLOR_CYAN = (0, 240, 255)       # Player color
COLOR_MAGENTA = (255, 0, 180)     # Obstacle color
COLOR_GREEN = (0, 255, 120)      # Collectible color
COLOR_YELLOW = (255, 230, 0)     # Stars / special points
COLOR_WHITE = (245, 245, 250)    # Primary text
COLOR_GRAY = (120, 120, 140)     # Secondary text
COLOR_RED = (255, 50, 50)        # Health / game over / warning

# Font Settings
FONT_FAMILY = "Outfit"           # Fallback to system default if not installed
FONT_TITLE_SIZE = 64
FONT_LARGE_SIZE = 40
FONT_MEDIUM_SIZE = 28
FONT_SMALL_SIZE = 18

# Camera Settings
CAM_INDEX = 0                    # Default camera index
CAM_WIDTH = 640                  # Input resolution width
CAM_HEIGHT = 480                 # Input resolution height
# We downscale the frame for MediaPipe processing to reduce CPU usage and tracking latency
PROCESS_WIDTH = 320
PROCESS_HEIGHT = 240
RECONNECT_INTERVAL = 2.0         # Seconds to wait before attempting camera reconnect

# MediaPipe Settings
MP_MAX_NUM_HANDS = 1
MP_MIN_DETECTION_CONFIDENCE = 0.6
MP_MIN_TRACKING_CONFIDENCE = 0.6

# One Euro Filter Smoothing Parameters
# fc_min: Min cutoff frequency. Lower values reduce jitter when static, but add lag.
# beta: Speed coefficient. Higher values reduce lag during fast movements.
ONE_EURO_FC_MIN = 1.2
ONE_EURO_BETA = 0.05
ONE_EURO_D_CUTOFF = 1.0          # Cutoff frequency for derivative

# Player Settings
PLAYER_RADIUS = 20
PLAYER_GLOW_RADIUS = 35
PLAYER_SPEED_LERP = 0.2          # Smoothing speed interpolation coefficient (0.0 to 1.0)
PLAYER_MAX_LIVES = 3
PLAYER_INVULNERABILITY_TIME = 1.5  # Seconds after hit

# Obstacle Settings (Asteroids / Drones)
OBSTACLE_SPAWN_INTERVAL = 1000    # Initial milliseconds between spawns
OBSTACLE_MIN_SPEED = 3.0
OBSTACLE_MAX_SPEED = 6.0
OBSTACLE_MIN_RADIUS = 15
OBSTACLE_MAX_RADIUS = 35
OBSTACLE_POINTS_PENALTY = -5

# Collectible Settings (Energy Gems / Stars)
GEM_SPAWN_INTERVAL = 1500        # Milliseconds between spawns
GEM_SPEED = 4.0
GEM_RADIUS = 12
GEM_POINTS = 10

# Difficulty Scaling
DIFFICULTY_RAMP_INTERVAL = 10000  # Ramp up difficulty every 10 seconds
DIFFICULTY_SPEED_MULTIPLIER = 1.1 # Multiply obstacle speeds by this factor per level
DIFFICULTY_SPAWN_MULTIPLIER = 0.9 # Multiply spawn intervals by this factor (faster spawns)

# Save Files
HIGH_SCORE_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "highscore.json")
