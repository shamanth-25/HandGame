import json
import os
import settings

class ScoreManager:
    """Manages the current game score, difficulty timer, high scores, and persistent saving/loading."""
    def __init__(self):
        self.score = 0
        self.high_score = 0
        self.is_new_high_score = False
        
        # Load high score from file on initialization
        self.load_high_score()

    def add_score(self, amount: int):
        """Adds to the current score, capping it at 0 to prevent negative scores."""
        self.score = max(0, self.score + amount)
        if self.score > self.high_score:
            self.high_score = self.score
            self.is_new_high_score = True

    def reset(self):
        """Resets current score, but keeps the high score (unless it needs to be saved)."""
        self.score = 0
        self.is_new_high_score = False

    def check_and_save_high_score(self) -> bool:
        """
        Saves high score to file if the current run surpassed it.
        Returns:
            - True if a new high score was saved, False otherwise.
        """
        if self.is_new_high_score:
            self.save_high_score()
            return True
        return False

    def load_high_score(self):
        """Loads high score from JSON. Recovers gracefully if file is missing, empty, or corrupted."""
        if not os.path.exists(settings.HIGH_SCORE_FILE):
            self.high_score = 0
            return

        try:
            with open(settings.HIGH_SCORE_FILE, "r") as f:
                data = json.load(f)
                # Verify structure and format
                if isinstance(data, dict) and "high_score" in data:
                    self.high_score = int(data["high_score"])
                else:
                    self.high_score = 0
        except (json.JSONDecodeError, ValueError, KeyError, PermissionError, IOError) as e:
            # File is corrupted, unreadable, or missing field. Reset high score.
            print(f"[ScoreManager] Error reading high score file, resetting to 0: {e}")
            self.high_score = 0

    def save_high_score(self):
        """Saves current high score to JSON."""
        try:
            # Ensure the folder containing the file exists
            os.makedirs(os.path.dirname(settings.HIGH_SCORE_FILE), exist_ok=True)
            
            data = {"high_score": self.high_score}
            with open(settings.HIGH_SCORE_FILE, "w") as f:
                json.dump(data, f, indent=4)
        except (PermissionError, IOError) as e:
            print(f"[ScoreManager] Error writing high score file: {e}")
