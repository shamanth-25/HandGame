# ruff: noqa: E402
import os
import sys
import unittest
import tempfile
import numpy as np

# Force Pygame to use the dummy video driver for headless testing
os.environ["SDL_VIDEODRIVER"] = "dummy"

# Add src directory to path so we can import project modules
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))

import settings
# Redirect high score file path to a temp location during tests
temp_dir = tempfile.TemporaryDirectory()
settings.HIGH_SCORE_FILE = os.path.join(temp_dir.name, "test_highscore.json")

from hand_tracker import OneEuroFilter, HandTracker
from score_manager import ScoreManager
from player import Player
from obstacle_manager import ObstacleManager, Obstacle, Collectible
from game_engine import GameEngine, GameState

class TestSmoothingFilter(unittest.TestCase):
    def test_one_euro_filter_reduction(self):
        """Verify that the filter reduces variance on a noisy signal."""
        filt = OneEuroFilter(freq=30, mincutoff=1.0, beta=0.01, dcutoff=1.0)
        
        # Static value with high-frequency noise
        base_val = 10.0
        noisy_inputs = [base_val + np.sin(i) * 2.0 for i in range(50)]
        
        filtered_outputs = []
        for val in noisy_inputs:
            filtered_outputs.append(filt(val))
            
        # The variance of the filtered outputs should be significantly less than the inputs
        input_var = np.var(noisy_inputs)
        output_var = np.var(filtered_outputs[10:]) # Skip warm-up samples
        
        self.assertLess(output_var, input_var * 0.4)

    def test_filter_reset(self):
        """Verify resetting the filter clears previous state."""
        filt = OneEuroFilter(freq=30, mincutoff=1.0, beta=0.01)
        val1 = filt(100.0)
        self.assertEqual(val1, 100.0)
        
        filt(200.0)
        filt.reset()
        
        # After reset, the next output should be exactly the input (no history dragging)
        val3 = filt(50.0)
        self.assertEqual(val3, 50.0)


class TestScoringAndPersistence(unittest.TestCase):
    def setUp(self):
        # Clear score file before each test
        if os.path.exists(settings.HIGH_SCORE_FILE):
            os.remove(settings.HIGH_SCORE_FILE)
        self.score_manager = ScoreManager()

    def tearDown(self):
        if os.path.exists(settings.HIGH_SCORE_FILE):
            os.remove(settings.HIGH_SCORE_FILE)

    def test_score_add_and_reset(self):
        self.score_manager.add_score(10)
        self.assertEqual(self.score_manager.score, 10)
        
        self.score_manager.add_score(settings.OBSTACLE_POINTS_PENALTY) # -5 points
        self.assertEqual(self.score_manager.score, 5)
        
        self.score_manager.add_score(-100) # Check bottom floor at 0
        self.assertEqual(self.score_manager.score, 0)
        
        self.score_manager.reset()
        self.assertEqual(self.score_manager.score, 0)

    def test_high_score_saving(self):
        self.score_manager.add_score(50)
        self.assertEqual(self.score_manager.high_score, 50)
        self.assertTrue(self.score_manager.is_new_high_score)
        
        saved = self.score_manager.check_and_save_high_score()
        self.assertTrue(saved)
        self.assertTrue(os.path.exists(settings.HIGH_SCORE_FILE))
        
        # Create a new score manager to test loading
        new_manager = ScoreManager()
        self.assertEqual(new_manager.high_score, 50)


class TestCollisions(unittest.TestCase):
    def test_obstacle_collision(self):
        player = Player()
        player.x = 100
        player.y = 100
        player.invulnerable = False
        player.lives = 3
        
        manager = ObstacleManager()
        # Add obstacle directly overlapping player
        obs = Obstacle(100.0, 100.0, speed=5.0, radius=20.0)
        manager.obstacles.append(obs)
        
        hit, points = manager.check_collisions(player)
        self.assertTrue(hit)
        self.assertEqual(points, 0)
        self.assertEqual(player.lives, 2)
        self.assertEqual(len(manager.obstacles), 0) # Collided obstacle should be removed

    def test_gem_collision(self):
        player = Player()
        player.x = 100
        player.y = 100
        
        manager = ObstacleManager()
        # Add gem directly overlapping player
        gem = Collectible(100.0, 100.0, speed=4.0)
        manager.collectibles.append(gem)
        
        hit, points = manager.check_collisions(player)
        self.assertFalse(hit)
        self.assertEqual(points, settings.GEM_POINTS)
        self.assertEqual(len(manager.collectibles), 0)


class TestStateTransitions(unittest.TestCase):
    def test_game_states(self):
        engine = GameEngine()
        self.assertEqual(engine.state, GameState.START)
        
        # Trigger start
        engine._start_game()
        self.assertEqual(engine.state, GameState.PLAYING)
        self.assertEqual(engine.player.lives, settings.PLAYER_MAX_LIVES)
        self.assertEqual(engine.score_manager.score, 0)
        
        # Trigger pause
        engine.state = GameState.PAUSED
        self.assertEqual(engine.state, GameState.PAUSED)
        
        # Trigger resume
        engine.state = GameState.PLAYING
        self.assertEqual(engine.state, GameState.PLAYING)


class TestHandTracker(unittest.TestCase):
    def test_tracker_empty_frame(self):
        """Verify hand tracker doesn't crash on an empty frame and returns negative detection."""
        tracker = HandTracker()
        empty_frame = np.zeros((settings.CAM_HEIGHT, settings.CAM_WIDTH, 3), dtype=np.uint8)
        
        detected, coords, landmarks = tracker.process_frame(empty_frame)
        self.assertFalse(detected)
        self.assertIsNone(coords)
        self.assertEqual(len(landmarks), 0)
        
        tracker.close()


if __name__ == "__main__":
    unittest.main()
