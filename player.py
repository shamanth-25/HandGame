import time
import pygame
import settings

class Player:
    def __init__(self):
        # Start in the middle of the screen
        self.x = settings.SCREEN_WIDTH / 2
        self.y = settings.SCREEN_HEIGHT / 2
        
        self.radius = settings.PLAYER_RADIUS
        self.glow_radius = settings.PLAYER_GLOW_RADIUS
        self.color = settings.COLOR_CYAN
        
        # Lives and Invulnerability
        self.max_lives = settings.PLAYER_MAX_LIVES
        self.lives = self.max_lives
        self.invulnerable = False
        self.invulnerable_timer = 0.0
        
        # Movement smoothing
        self.lerp_factor = settings.PLAYER_SPEED_LERP

        # Visuals - Particle trail
        # Trail particles are stored as: {"pos": [x, y], "radius": r, "alpha": a, "color": color}
        self.trail = []
        self.last_trail_spawn = 0.0

    def update(self, hand_coords: tuple[float, float] | None, dt: float):
        """
        Updates the player position, invulnerability states, and trailing particles.
        Parameters:
            - hand_coords (tuple[float, float] or None): normalized coordinates from tracker (x, y)
            - dt (float): time since last frame in seconds
        """
        # Update position if tracking coordinate is present
        if hand_coords is not None:
            # Map normalized [0, 1] coordinates to Pygame screen coordinates
            target_x = hand_coords[0] * settings.SCREEN_WIDTH
            target_y = hand_coords[1] * settings.SCREEN_HEIGHT
            
            # Apply LERP for smooth lagging movement towards finger position
            # This makes player movements feel organic and dampens small tremors
            self.x += (target_x - self.x) * self.lerp_factor
            self.y += (target_y - self.y) * self.lerp_factor
            
            # Bound within screen
            self.x = max(self.radius, min(settings.SCREEN_WIDTH - self.radius, self.x))
            self.y = max(self.radius, min(settings.SCREEN_HEIGHT - self.radius, self.y))

        # Handle Invulnerability Timer
        if self.invulnerable:
            self.invulnerable_timer -= dt
            if self.invulnerable_timer <= 0:
                self.invulnerable = False

        # Update Trail Particles
        # Decay existing particles
        for p in self.trail[:]:
            p["alpha"] -= 300 * dt  # Fade out speed
            p["radius"] -= 5 * dt   # Shrink speed
            if p["alpha"] <= 0 or p["radius"] <= 0:
                self.trail.remove(p)

        # Spawn new trail particles
        now = time.time()
        if hand_coords is not None and now - self.last_trail_spawn > 0.03: # Limit spawn rate to 30Hz
            self.last_trail_spawn = now
            self.trail.append({
                "pos": [self.x, self.y],
                "radius": self.radius * 0.8,
                "alpha": 180,
                "color": self.color
            })

    def take_damage(self) -> bool:
        """
        Inflicts damage on player if not invulnerable.
        Returns:
            - True if damage taken, False if ignored.
        """
        if self.invulnerable or self.lives <= 0:
            return False
        
        self.lives -= 1
        self.invulnerable = True
        self.invulnerable_timer = settings.PLAYER_INVULNERABILITY_TIME
        return True

    def reset(self):
        """Resets the player stats to default."""
        self.x = settings.SCREEN_WIDTH / 2
        self.y = settings.SCREEN_HEIGHT / 2
        self.lives = self.max_lives
        self.invulnerable = False
        self.invulnerable_timer = 0.0
        self.trail.clear()

    def draw(self, screen: pygame.Surface):
        """Draws the player ship/cursor, glow effect, and trail particles."""
        # 1. Draw Particle Trail
        # To draw transparent particles, we use a separate transparent surface or custom draws
        for p in self.trail:
            alpha = max(0, min(255, int(p["alpha"])))
            radius = max(1, int(p["radius"]))
            
            # Create a small surface with an alpha channel
            trail_surf = pygame.Surface((radius * 2, radius * 2), pygame.SRCALPHA)
            pygame.draw.circle(trail_surf, (*p["color"], alpha), (radius, radius), radius)
            screen.blit(trail_surf, (int(p["pos"][0] - radius), int(p["pos"][1] - radius)))

        # 2. Draw Invulnerability Blinking
        # If invulnerable, blink at 10Hz
        if self.invulnerable and int(time.time() * 10) % 2 == 0:
            return  # Skip drawing this frame to simulate blinking

        # 3. Draw Neon Glow Effect
        # Draw multiple concentric circles with decreasing alphas to look like a bloom/glow
        for r in range(self.glow_radius, self.radius, -4):
            alpha = int(40 * (1.0 - (r - self.radius) / (self.glow_radius - self.radius)))
            glow_surf = pygame.Surface((r * 2, r * 2), pygame.SRCALPHA)
            pygame.draw.circle(glow_surf, (*self.color, alpha), (r, r), r)
            screen.blit(glow_surf, (int(self.x - r), int(self.y - r)))

        # 4. Draw Core Avatar Shape (A sleek neon ring + dot)
        pygame.draw.circle(screen, self.color, (int(self.x), int(self.y)), self.radius, 3)
        pygame.draw.circle(screen, settings.COLOR_WHITE, (int(self.x), int(self.y)), 6)
