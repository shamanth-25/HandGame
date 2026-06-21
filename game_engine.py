import time
import pygame
import settings
from camera_manager import CameraManager
from player import Player
from obstacle_manager import ObstacleManager
from score_manager import ScoreManager
from ui_manager import UIManager

class GameState:
    START = "START"
    PLAYING = "PLAYING"
    PAUSED = "PAUSED"
    GAME_OVER = "GAME_OVER"

class GameEngine:
    """Core orchestrator that runs the Pygame event loop, updates physics, and renders scenes."""
    def __init__(self, cam_index: int = None):
        # Initialize Pygame Video
        pygame.init()
        pygame.display.set_caption("Finger Tracking Arcade Game")
        self.screen = pygame.display.set_mode((settings.SCREEN_WIDTH, settings.SCREEN_HEIGHT))
        self.clock = pygame.time.Clock()
        self.running = False
        
        # Game State
        self.state = GameState.START
        self.fps = 0.0
        
        # Difficulty Level tracking
        self.difficulty_level = 1
        self.difficulty_timer = 0.0

        # Initialize Managers and Components
        self.camera_manager = CameraManager(cam_index)
        self.ui_manager = UIManager()
        self.player = Player()
        self.obstacle_manager = ObstacleManager()
        self.score_manager = ScoreManager()

        # Raised hand start trigger variables
        self.hand_ready_timer = 0.0
        self.hand_ready_required_time = 0.6  # Hold hand up for 0.6 seconds to start

    def run(self):
        """Starts the camera thread and runs the main Pygame game loop."""
        self.camera_manager.start()
        self.running = True
        
        while self.running:
            # Calculate elapsed time in seconds since last frame
            dt = self.clock.tick(settings.TARGET_FPS) / 1000.0
            # Guard against abnormally large dt (e.g. window dragging / freezing)
            if dt > 0.1:
                dt = 0.0166

            self.fps = self.clock.get_fps()

            # 1. Fetch camera/tracking thread state
            cam_state = self.camera_manager.get_state()
            is_hand_detected, hand_coords, _, _, is_connected, _ = cam_state

            # 2. Event Handling
            self._handle_events()

            # 3. State-specific Logic updates
            self.ui_manager.update_background(dt)

            if self.state == GameState.START:
                self._update_start_screen(is_hand_detected, hand_coords, dt)
                self.ui_manager.draw_start_screen(self.screen, cam_state)

            elif self.state == GameState.PLAYING:
                self._update_playing(hand_coords, dt)
                # Render Game Board
                self.ui_manager.draw_background(self.screen)
                self.obstacle_manager.draw(self.screen)
                self.player.draw(self.screen)
                # Draw HUD
                self.ui_manager.draw_hud(
                    self.screen,
                    self.score_manager.score,
                    self.score_manager.high_score,
                    self.player.lives,
                    self.difficulty_level,
                    self.fps,
                    cam_state
                )

            elif self.state == GameState.PAUSED:
                # Keep background objects scrolling but pause player/obstacles
                self.ui_manager.draw_background(self.screen)
                self.obstacle_manager.draw(self.screen)
                self.player.draw(self.screen)
                self.ui_manager.draw_hud(
                    self.screen,
                    self.score_manager.score,
                    self.score_manager.high_score,
                    self.player.lives,
                    self.difficulty_level,
                    self.fps,
                    cam_state
                )
                self.ui_manager.draw_pause_screen(self.screen)

            elif self.state == GameState.GAME_OVER:
                self._update_game_over_screen(is_hand_detected, hand_coords, dt)
                # Render frozen game screen + Game Over Overlay
                self.ui_manager.draw_background(self.screen)
                self.obstacle_manager.draw(self.screen)
                self.player.draw(self.screen)
                self.ui_manager.draw_game_over_screen(
                    self.screen,
                    self.score_manager.score,
                    self.score_manager.is_new_high_score
                )

            # Flip/render changes to display
            pygame.display.flip()

        # Clean up resources on exit
        self.camera_manager.stop()
        pygame.quit()

    def _handle_events(self):
        """Processes Pygame window and keyboard events."""
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self.running = False

            elif event.type == pygame.KEYDOWN:
                if self.state == GameState.START:
                    if event.key == pygame.K_SPACE:
                        self._start_game()
                    elif event.key == pygame.K_q:
                        self.running = False

                elif self.state == GameState.PLAYING:
                    if event.key in (pygame.K_ESCAPE, pygame.K_p):
                        self.state = GameState.PAUSED

                elif self.state == GameState.PAUSED:
                    if event.key in (pygame.K_ESCAPE, pygame.K_p):
                        self.state = GameState.PLAYING
                    elif event.key == pygame.K_q:
                        self._exit_to_start()

                elif self.state == GameState.GAME_OVER:
                    if event.key == pygame.K_SPACE:
                        self._restart_game()
                    elif event.key == pygame.K_q:
                        self._exit_to_start()

    def _update_start_screen(self, is_hand_detected: bool, hand_coords: tuple[float, float] | None, dt: float):
        """Checks if hand is raised in a high posture to start the game."""
        if is_hand_detected and hand_coords is not None:
            # If the hand is in the upper part of the screen (y < 0.35)
            if hand_coords[1] < 0.35:
                self.hand_ready_timer += dt
                if self.hand_ready_timer >= self.hand_ready_required_time:
                    self._start_game()
            else:
                self.hand_ready_timer = 0.0
        else:
            self.hand_ready_timer = 0.0

    def _update_playing(self, hand_coords: tuple[float, float] | None, dt: float):
        """Updates game state physics, spawn patterns, and check collisions."""
        # 1. Update Player
        self.player.update(hand_coords, dt)

        # 2. Update Difficulty level timer
        self.difficulty_timer += dt * 1000
        if self.difficulty_timer >= settings.DIFFICULTY_RAMP_INTERVAL:
            self.difficulty_level += 1
            self.difficulty_timer = 0.0

        # 3. Update Obstacles and Gems
        self.obstacle_manager.update(dt, self.difficulty_level)

        # 4. Check Collisions
        hit, points_gained = self.obstacle_manager.check_collisions(self.player)
        
        if points_gained > 0:
            self.score_manager.add_score(points_gained)
            
        if hit:
            # Check if player died
            if self.player.lives <= 0:
                self.state = GameState.GAME_OVER
                self.score_manager.check_and_save_high_score()

    def _update_game_over_screen(self, is_hand_detected: bool, hand_coords: tuple[float, float] | None, dt: float):
        """Checks if hand is raised to trigger a gameplay restart."""
        if is_hand_detected and hand_coords is not None:
            # If hand is raised high (y < 0.35)
            if hand_coords[1] < 0.35:
                self.hand_ready_timer += dt
                if self.hand_ready_timer >= self.hand_ready_required_time:
                    self._restart_game()
            else:
                self.hand_ready_timer = 0.0
        else:
            self.hand_ready_timer = 0.0

    def _start_game(self):
        """Transitions to playing state and resets session stats."""
        self.state = GameState.PLAYING
        self.difficulty_level = 1
        self.difficulty_timer = 0.0
        self.player.reset()
        self.obstacle_manager.reset()
        self.score_manager.reset()
        self.hand_ready_timer = 0.0

    def _restart_game(self):
        """Quick restart shortcut."""
        self._start_game()

    def _exit_to_start(self):
        """Exits game to title screen."""
        self.state = GameState.START
        self.hand_ready_timer = 0.0
        self.score_manager.check_and_save_high_score()
