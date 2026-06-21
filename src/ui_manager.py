import math
import random as rd
import time
import pygame
import settings

sys_random = rd.SystemRandom()

class UIManager:
    """Handles rendering of all UI screens, HUD elements, overlays, and background grids."""
    def __init__(self):
        pygame.font.init()
        # Find a suitable system font with fallbacks
        self.fonts = {}
        font_choices = ["outfit", "helvetica", "segoe ui", "arial", None]
        for font_name in font_choices:
            try:
                self.fonts["title"] = pygame.font.SysFont(font_name, settings.FONT_TITLE_SIZE, bold=True)
                self.fonts["large"] = pygame.font.SysFont(font_name, settings.FONT_LARGE_SIZE, bold=True)
                self.fonts["medium"] = pygame.font.SysFont(font_name, settings.FONT_MEDIUM_SIZE, bold=False)
                self.fonts["small"] = pygame.font.SysFont(font_name, settings.FONT_SMALL_SIZE, bold=False)
                break
            except Exception:  # nosec B112
                continue

        self.grid_offset = 0.0
        self.stars = []
        self.initialize_stars()

    def initialize_stars(self):
        """Initializes a simple starfield for backdrops."""
        self.stars = []
        for _ in range(60):
            self.stars.append({
                "x": sys_random.uniform(0, settings.SCREEN_WIDTH),
                "y": sys_random.uniform(0, settings.SCREEN_HEIGHT),
                "speed": sys_random.uniform(0.4, 1.8)
            })

    def update_background(self, dt: float):
        """Updates scrolling background elements."""
        # Scroll grid downwards
        grid_speed = 100.0 # pixels per second
        self.grid_offset = (self.grid_offset + grid_speed * dt) % 40

        # Scroll stars
        for star in self.stars:
            star["y"] += star["speed"] * 60 * dt
            if star["y"] > settings.SCREEN_HEIGHT:
                star["y"] = 0
                star["x"] = sys_random.uniform(0, settings.SCREEN_WIDTH)

    def draw_background(self, screen: pygame.Surface):
        """Draws the dark grid background and scrolling stars."""
        screen.fill(settings.COLOR_BG)

        # 1. Draw Starfield
        for star in self.stars:
            intensity = int(100 + 155 * math.sin(time.time() * star["speed"] * 2.0))
            intensity = max(50, min(255, intensity))
            pygame.draw.circle(
                screen, 
                (intensity, intensity, intensity), 
                (int(star["x"]), int(star["y"])), 
                1 if star["speed"] < 1.0 else 2
            )

        # 2. Draw Scrolling Grid (Neon Dark Blue lines)
        spacing = 40
        # Vertical lines
        for x in range(0, settings.SCREEN_WIDTH, spacing):
            pygame.draw.line(screen, settings.COLOR_GRID, (x, 0), (x, settings.SCREEN_HEIGHT), 1)
        # Horizontal lines (scrolling)
        offset_y = int(self.grid_offset)
        for y in range(offset_y - spacing, settings.SCREEN_HEIGHT + spacing, spacing):
            pygame.draw.line(screen, settings.COLOR_GRID, (0, y), (settings.SCREEN_WIDTH, y), 1)

    def draw_hud(self, screen: pygame.Surface, score: int, high_score: int, lives: int, difficulty: int, fps: float, cam_state: tuple):
        """Draws current scores, player lives, FPS counter, and webcam preview overlay."""
        # Unpack camera state
        is_hand_detected, _, _, cam_frame, is_connected, err_msg = cam_state

        # 1. Draw Scores
        score_lbl = self.fonts["small"].render("SCORE", True, settings.COLOR_GRAY)
        score_val = self.fonts["large"].render(f"{score:05d}", True, settings.COLOR_CYAN)
        screen.blit(score_lbl, (30, 20))
        screen.blit(score_val, (30, 40))

        hs_lbl = self.fonts["small"].render("HIGH SCORE", True, settings.COLOR_GRAY)
        hs_val = self.fonts["large"].render(f"{high_score:05d}", True, settings.COLOR_YELLOW)
        screen.blit(hs_lbl, (200, 20))
        screen.blit(hs_val, (200, 40))

        # 2. Draw Difficulty Level
        diff_lbl = self.fonts["small"].render("LEVEL", True, settings.COLOR_GRAY)
        diff_val = self.fonts["large"].render(str(difficulty), True, settings.COLOR_MAGENTA)
        screen.blit(diff_lbl, (420, 20))
        screen.blit(diff_val, (420, 40))

        # 3. Draw Lives (Neon Red shield icons / Hearts)
        lives_lbl = self.fonts["small"].render("SHIELDS", True, settings.COLOR_GRAY)
        screen.blit(lives_lbl, (520, 20))
        for i in range(settings.PLAYER_MAX_LIVES):
            x = 520 + i * 35
            y = 48
            if i < lives:
                # Filled active shield
                # Draw neon red diamond
                points = [(x + 12, y), (x + 24, y + 12), (x + 12, y + 24), (x, y + 12)]
                pygame.draw.polygon(screen, settings.COLOR_RED, points, 0)
                # Outer white border
                pygame.draw.polygon(screen, settings.COLOR_WHITE, points, 1)
            else:
                # Depleted shield
                points = [(x + 12, y), (x + 24, y + 12), (x + 12, y + 24), (x, y + 12)]
                pygame.draw.polygon(screen, settings.COLOR_GRID, points, 2)

        # 4. Draw Webcam Preview (Top-Right corner)
        cam_x = settings.SCREEN_WIDTH - 190
        cam_y = 20
        cam_w = 160
        cam_h = 120

        # Camera boundary container (glassmorphism/neon border)
        pygame.draw.rect(screen, settings.COLOR_GRID, (cam_x - 4, cam_y - 4, cam_w + 8, cam_h + 8), 0, 4)
        
        if is_connected and cam_frame is not None:
            # Convert frame buffer to Pygame Surface
            try:
                cam_surface = pygame.image.frombuffer(cam_frame.tobytes(), (cam_w, cam_h), "RGB")
                screen.blit(cam_surface, (cam_x, cam_y))
            except Exception:
                # Fallback in case of buffer size mismatch
                pygame.draw.rect(screen, (30, 30, 40), (cam_x, cam_y, cam_w, cam_h))
                err_lbl = self.fonts["small"].render("ERR", True, settings.COLOR_RED)
                screen.blit(err_lbl, (cam_x + 10, cam_y + 10))

            # Status Overlay indicator inside camera container
            status_color = settings.COLOR_GREEN if is_hand_detected else settings.COLOR_RED
            status_text = "TRACKED" if is_hand_detected else "NO HAND"
            status_lbl = self.fonts["small"].render(status_text, True, status_color)
            
            # Draw tiny status bar
            pygame.draw.rect(screen, (10, 10, 15, 200), (cam_x, cam_y + cam_h - 22, cam_w, 22))
            screen.blit(status_lbl, (cam_x + 6, cam_y + cam_h - 20))
        else:
            # Camera disconnected / Connecting state
            pygame.draw.rect(screen, (30, 30, 40), (cam_x, cam_y, cam_w, cam_h))
            conn_lbl = self.fonts["small"].render("CONNECTING...", True, settings.COLOR_YELLOW)
            screen.blit(conn_lbl, (cam_x + 15, cam_y + 50))

        # Neon frame border
        pygame.draw.rect(screen, settings.COLOR_CYAN if is_hand_detected else settings.COLOR_GRAY, (cam_x - 2, cam_y - 2, cam_w + 4, cam_h + 4), 2, 4)

        # 5. Draw FPS Counter (Bottom Right corner)
        fps_lbl = self.fonts["small"].render(f"FPS: {int(fps)}", True, settings.COLOR_GRAY)
        screen.blit(fps_lbl, (settings.SCREEN_WIDTH - 90, settings.SCREEN_HEIGHT - 35))

    def draw_start_screen(self, screen: pygame.Surface, cam_state: tuple):
        """Draws the main landing page UI before the game session starts."""
        self.draw_background(screen)
        is_hand_detected, _, _, _, is_connected, err_msg = cam_state

        # Title
        title_surf = self.fonts["title"].render("NEON FINGER TRACK", True, settings.COLOR_CYAN)
        sub_surf = self.fonts["large"].render("ARCADE", True, settings.COLOR_MAGENTA)
        
        t_x = settings.SCREEN_WIDTH / 2 - title_surf.get_width() / 2
        s_x = settings.SCREEN_WIDTH / 2 - sub_surf.get_width() / 2
        
        screen.blit(title_surf, (t_x, 150))
        screen.blit(sub_surf, (s_x, 220))

        # Instructions / Cues
        box_y = 350
        box_w = 600
        box_h = 240
        box_x = settings.SCREEN_WIDTH / 2 - box_w / 2
        
        # Glass panel container
        panel = pygame.Surface((box_w, box_h), pygame.SRCALPHA)
        pygame.draw.rect(panel, (20, 20, 35, 180), (0, 0, box_w, box_h), 0, 8)
        pygame.draw.rect(panel, settings.COLOR_GRID, (0, 0, box_w, box_h), 2, 8)
        screen.blit(panel, (box_x, box_y))

        # Camera Status
        cam_status_lbl = self.fonts["medium"].render("Camera Status: ", True, settings.COLOR_WHITE)
        if not is_connected:
            status_text = "Connecting..."
            status_color = settings.COLOR_YELLOW
        elif err_msg:
            status_text = "Disconnected"
            status_color = settings.COLOR_RED
        else:
            status_text = "Operational"
            status_color = settings.COLOR_GREEN
            
        status_surf = self.fonts["medium"].render(status_text, True, status_color)
        screen.blit(cam_status_lbl, (box_x + 40, box_y + 30))
        screen.blit(status_surf, (box_x + 40 + cam_status_lbl.get_width(), box_y + 30))

        # Prompt text (blinks at 2Hz)
        if not is_connected:
            prompt_text = "Waiting for Camera..."
            prompt_color = settings.COLOR_GRAY
        elif not is_hand_detected:
            prompt_text = "Raise Hand in Camera to Ready"
            prompt_color = settings.COLOR_YELLOW
        else:
            prompt_text = "Raise Hand High OR Press SPACE to Begin!"
            prompt_color = settings.COLOR_GREEN

        if int(time.time() * 2) % 2 == 0:
            prompt_surf = self.fonts["medium"].render(prompt_text, True, prompt_color)
            screen.blit(prompt_surf, (box_x + box_w / 2 - prompt_surf.get_width() / 2, box_y + 90))

        # Error display if present
        if err_msg:
            err_surf = self.fonts["small"].render(err_msg, True, settings.COLOR_RED)
            screen.blit(err_surf, (box_x + box_w / 2 - err_surf.get_width() / 2, box_y + 140))

        # How to play subtext
        htp_surf = self.fonts["small"].render("Controls: Move index finger in front of webcam. ESC/P to Pause.", True, settings.COLOR_GRAY)
        screen.blit(htp_surf, (box_x + box_w / 2 - htp_surf.get_width() / 2, box_y + 190))

    def draw_pause_screen(self, screen: pygame.Surface):
        """Draws transparent dark panel and paused message overlay."""
        # 1. Overlay transparency
        overlay = pygame.Surface((settings.SCREEN_WIDTH, settings.SCREEN_HEIGHT), pygame.SRCALPHA)
        overlay.fill((5, 5, 10, 160)) # Translucent dark overlay
        screen.blit(overlay, (0, 0))

        # 2. Centered Dialogue Box
        box_w = 400
        box_h = 200
        box_x = settings.SCREEN_WIDTH / 2 - box_w / 2
        box_y = settings.SCREEN_HEIGHT / 2 - box_h / 2

        pygame.draw.rect(screen, (15, 15, 25), (box_x, box_y, box_w, box_h), 0, 6)
        pygame.draw.rect(screen, settings.COLOR_CYAN, (box_x, box_y, box_w, box_h), 2, 6)

        # Labels
        p_surf = self.fonts["large"].render("PAUSED", True, settings.COLOR_CYAN)
        res_surf = self.fonts["medium"].render("Press ESC or P to Resume", True, settings.COLOR_WHITE)
        quit_surf = self.fonts["small"].render("Press Q to Exit to Menu", True, settings.COLOR_GRAY)

        screen.blit(p_surf, (box_x + box_w / 2 - p_surf.get_width() / 2, box_y + 35))
        screen.blit(res_surf, (box_x + box_w / 2 - res_surf.get_width() / 2, box_y + 95))
        screen.blit(quit_surf, (box_x + box_w / 2 - quit_surf.get_width() / 2, box_y + 145))

    def draw_game_over_screen(self, screen: pygame.Surface, score: int, is_high_score: bool):
        """Draws final score, high score status, and action cue to restart."""
        # 1. Transparent overlay
        overlay = pygame.Surface((settings.SCREEN_WIDTH, settings.SCREEN_HEIGHT), pygame.SRCALPHA)
        overlay.fill((10, 5, 5, 200)) # Dark reddish transparent overlay
        screen.blit(overlay, (0, 0))

        # 2. Main Box
        box_w = 500
        box_h = 320
        box_x = settings.SCREEN_WIDTH / 2 - box_w / 2
        box_y = settings.SCREEN_HEIGHT / 2 - box_h / 2

        pygame.draw.rect(screen, (20, 10, 10), (box_x, box_y, box_w, box_h), 0, 8)
        pygame.draw.rect(screen, settings.COLOR_RED, (box_x, box_y, box_w, box_h), 2, 8)

        # Labels
        go_surf = self.fonts["large"].render("GAME OVER", True, settings.COLOR_RED)
        score_surf = self.fonts["medium"].render(f"Final Score: {score}", True, settings.COLOR_WHITE)
        
        screen.blit(go_surf, (box_x + box_w / 2 - go_surf.get_width() / 2, box_y + 40))
        screen.blit(score_surf, (box_x + box_w / 2 - score_surf.get_width() / 2, box_y + 110))

        if is_high_score:
            hs_surf = self.fonts["medium"].render("NEW HIGH SCORE!", True, settings.COLOR_YELLOW)
            screen.blit(hs_surf, (box_x + box_w / 2 - hs_surf.get_width() / 2, box_y + 160))
            
            # Simple border pulse around high score text
            hs_pulse = 1.0 + 0.1 * math.sin(time.time() * 8.0)
            p_w = int(hs_surf.get_width() * hs_pulse)
            # draw highlight underline
            pygame.draw.line(
                screen, 
                settings.COLOR_YELLOW, 
                (int(box_x + box_w/2 - p_w/2), box_y + 195), 
                (int(box_x + box_w/2 + p_w/2), box_y + 195), 
                2
            )

        # Prompt to restart (blinks at 2Hz)
        restart_text = "Press SPACE or Raise Hand to Restart"
        if int(time.time() * 2) % 2 == 0:
            rest_surf = self.fonts["medium"].render(restart_text, True, settings.COLOR_CYAN)
            screen.blit(rest_surf, (box_x + box_w / 2 - rest_surf.get_width() / 2, box_y + 225))
        
        exit_surf = self.fonts["small"].render("Press Q to Exit to Title Screen", True, settings.COLOR_GRAY)
        screen.blit(exit_surf, (box_x + box_w / 2 - exit_surf.get_width() / 2, box_y + 270))
