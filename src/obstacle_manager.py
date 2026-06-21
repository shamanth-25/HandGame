import math
import random as rd
import time
import pygame
import settings

sys_random = rd.SystemRandom()

class Obstacle:
    """Represents a falling obstacle (asteroid) that damages the player."""
    def __init__(self, x: float, y: float, speed: float, radius: float):
        self.x = x
        self.y = y
        self.vy = speed
        # Slight horizontal drift to make tracking engaging
        self.vx = sys_random.uniform(-1.0, 1.0)
        self.radius = radius
        self.color = settings.COLOR_MAGENTA

        # Generate unique jagged asteroid shape vertices relative to center
        self.vertices = []
        self.num_points = sys_random.randint(6, 10)
        for i in range(self.num_points):
            angle = i * (2.0 * math.pi / self.num_points)
            # Vary radius slightly per vertex to make it look rocky/irregular
            r = self.radius * sys_random.uniform(0.75, 1.25)
            self.vertices.append((math.cos(angle) * r, math.sin(angle) * r))

        # Rotation parameters
        self.angle = 0.0
        self.rot_speed = sys_random.uniform(-2.0, 2.0)

    def update(self, dt: float) -> bool:
        """Updates position and rotation. Returns True if off-screen."""
        self.x += self.vx * 60 * dt
        self.y += self.vy * 60 * dt
        self.angle += self.rot_speed * dt
        
        # Return True if it has fully fallen off the bottom screen
        return self.y - self.radius > settings.SCREEN_HEIGHT

    def draw(self, screen: pygame.Surface):
        """Draws the obstacle with a neon polygon border and center glow."""
        # Calculate rotated vertices
        rotated_points = []
        cos_a = math.cos(self.angle)
        sin_a = math.sin(self.angle)
        for dx, dy in self.vertices:
            rx = dx * cos_a - dy * sin_a
            ry = dx * sin_a + dy * cos_a
            rotated_points.append((int(self.x + rx), int(self.y + ry)))

        # 1. Subtle Outer Glow
        glow_r = int(self.radius * 1.4)
        glow_surf = pygame.Surface((glow_r * 2, glow_r * 2), pygame.SRCALPHA)
        pygame.draw.circle(glow_surf, (*self.color, 35), (glow_r, glow_r), glow_r)
        screen.blit(glow_surf, (int(self.x - glow_r), int(self.y - glow_r)))

        # 2. Main Polygon outline
        if len(rotated_points) > 2:
            pygame.draw.polygon(screen, self.color, rotated_points, 3)


class Collectible:
    """Represents a falling gem/energy star that awards points."""
    def __init__(self, x: float, y: float, speed: float):
        self.x = x
        self.y = y
        self.vy = speed
        self.radius = settings.GEM_RADIUS
        self.color = settings.COLOR_GREEN
        self.points = settings.GEM_POINTS
        
        # Animation rotation and pulse
        self.angle = 0.0
        self.rot_speed = 3.0 # Radians per second

    def update(self, dt: float) -> bool:
        """Updates position. Returns True if off-screen."""
        self.y += self.vy * 60 * dt
        self.angle += self.rot_speed * dt
        return self.y - self.radius > settings.SCREEN_HEIGHT

    def draw(self, screen: pygame.Surface):
        """Draws a rotating diamond-like gem with neon colors."""
        # Pulsing effect based on sine wave
        pulse = 1.0 + 0.2 * math.sin(time.time() * 8.0)
        curr_r = self.radius * pulse

        # Calculate vertices of a diamond relative to center, rotated
        points = []
        for i in range(4):
            angle = i * (math.pi / 2.0) + self.angle
            points.append((
                int(self.x + math.cos(angle) * curr_r),
                int(self.y + math.sin(angle) * curr_r)
            ))

        # 1. Glow Effect
        glow_r = int(curr_r * 1.5)
        glow_surf = pygame.Surface((glow_r * 2, glow_r * 2), pygame.SRCALPHA)
        pygame.draw.circle(glow_surf, (*self.color, 40), (glow_r, glow_r), glow_r)
        screen.blit(glow_surf, (int(self.x - glow_r), int(self.y - glow_r)))

        # 2. Outer diamond border
        pygame.draw.polygon(screen, self.color, points, 3)
        # 3. Inner diamond core
        inner_points = []
        for i in range(4):
            angle = i * (math.pi / 2.0) + self.angle
            inner_points.append((
                int(self.x + math.cos(angle) * curr_r * 0.4),
                int(self.y + math.sin(angle) * curr_r * 0.4)
            ))
        pygame.draw.polygon(screen, settings.COLOR_WHITE, inner_points, 0)


class ObstacleManager:
    """Spawns, updates, cleans up, and detects collisions for all obstacles/gems."""
    def __init__(self):
        self.obstacles = []
        self.collectibles = []
        
        self.obstacle_spawn_timer = 0.0
        self.gem_spawn_timer = 0.0

    def update(self, dt: float, difficulty_level: int):
        """
        Updates and spawns obstacles/collectibles.
        Parameters:
            - dt (float): Frame duration in seconds.
            - difficulty_level (int): Scales speeds and spawn intervals.
        """
        # Calculate scaled speeds and spawn rates based on difficulty level
        speed_mult = settings.DIFFICULTY_SPEED_MULTIPLIER ** (difficulty_level - 1)
        spawn_mult = settings.DIFFICULTY_SPAWN_MULTIPLIER ** (difficulty_level - 1)

        # 1. Spawn Obstacles
        self.obstacle_spawn_timer += dt * 1000  # Convert to ms
        scaled_obs_interval = settings.OBSTACLE_SPAWN_INTERVAL * spawn_mult
        if self.obstacle_spawn_timer >= scaled_obs_interval:
            self.obstacle_spawn_timer = 0.0
            
            # Spawn at random X at top
            x = sys_random.randint(settings.OBSTACLE_MAX_RADIUS, settings.SCREEN_WIDTH - settings.OBSTACLE_MAX_RADIUS)
            y = -settings.OBSTACLE_MAX_RADIUS
            speed = sys_random.uniform(settings.OBSTACLE_MIN_SPEED, settings.OBSTACLE_MAX_SPEED) * speed_mult
            radius = sys_random.randint(settings.OBSTACLE_MIN_RADIUS, settings.OBSTACLE_MAX_RADIUS)
            
            self.obstacles.append(Obstacle(x, y, speed, radius))

        # 2. Spawn Collectibles (Gems)
        self.gem_spawn_timer += dt * 1000
        scaled_gem_interval = settings.GEM_SPAWN_INTERVAL * spawn_mult
        if self.gem_spawn_timer >= scaled_gem_interval:
            self.gem_spawn_timer = 0.0
            
            x = sys_random.randint(settings.GEM_RADIUS, settings.SCREEN_WIDTH - settings.GEM_RADIUS)
            y = -settings.GEM_RADIUS
            speed = settings.GEM_SPEED * speed_mult
            
            self.collectibles.append(Collectible(x, y, speed))

        # Update and filter out off-screen obstacles
        self.obstacles = [o for o in self.obstacles if not o.update(dt)]
        
        # Update and filter out off-screen gems
        self.collectibles = [c for c in self.collectibles if not c.update(dt)]

    def check_collisions(self, player) -> tuple[bool, int]:
        """
        Checks collisions of the player with obstacles and collectibles.
        Returns:
            - hit (bool): True if collided with an obstacle (taking damage)
            - points (int): Points from collected gems
        """
        hit = False
        points = 0

        # Collision with Obstacles (circle collision detection)
        for o in self.obstacles[:]:
            dist_sq = (player.x - o.x) ** 2 + (player.y - o.y) ** 2
            col_dist = player.radius + o.radius
            if dist_sq < col_dist ** 2:
                # Player gets hit
                self.obstacles.remove(o)
                # Apply player damage
                damaged = player.take_damage()
                if damaged:
                    hit = True

        # Collision with Collectibles
        for c in self.collectibles[:]:
            dist_sq = (player.x - c.x) ** 2 + (player.y - c.y) ** 2
            col_dist = player.radius + c.radius
            if dist_sq < col_dist ** 2:
                self.collectibles.remove(c)
                points += c.points

        return hit, points

    def reset(self):
        """Clears all obstacles and collectibles."""
        self.obstacles.clear()
        self.collectibles.clear()
        self.obstacle_spawn_timer = 0.0
        self.gem_spawn_timer = 0.0

    def draw(self, screen: pygame.Surface):
        """Draws all active items."""
        for o in self.obstacles:
            o.draw(screen)
        for c in self.collectibles:
            c.draw(screen)
