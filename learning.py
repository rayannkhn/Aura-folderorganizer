import json
import os
from datetime import datetime
from utils import PREFERENCES_FILE

class LearningSystem:
    """
    Handles logging of user decisions and triggering model retraining.
    """
    def __init__(self):
        self.decisions = []
        self.learning_log = []
        self.decisions_since_last_train = 0
        self.load_preferences()

    def load_preferences(self):
        """Loads user preferences from JSON."""
        if PREFERENCES_FILE.exists():
            try:
                with open(PREFERENCES_FILE, "r") as f:
                    data = json.load(f)
                    self.decisions = data.get("decisions", [])
                    self.learning_log = data.get("learning_log", [])
            except json.JSONDecodeError:
                self.decisions = []
                self.learning_log = []

    def save_preferences(self):
        """Saves user preferences to JSON."""
        with open(PREFERENCES_FILE, "w") as f:
            json.dump({
                "decisions": self.decisions,
                "learning_log": self.learning_log
            }, f, indent=4)

    def log_decision(self, file_features, action):
        """
        Logs a user decision.
        
        Args:
            file_features (dict): The features of the file (extension, size, etc.)
            action (str): The action taken ('kept', 'deleted', 'moved', 'rejected')
        """
        decision_entry = {
            "timestamp": datetime.now().isoformat(),
            "features": file_features,
            "action": action
        }
        self.decisions.append(decision_entry)
        self.decisions_since_last_train += 1
        
        # Check if we should retrain
        if self.decisions_since_last_train >= 10:
            self._trigger_retrain()
            
        self.save_preferences()

    def _trigger_retrain(self):
        """
        Records a retraining event in the learning log.
        The actual KNN retraining is handled by ml_engine.py.
        """
        log_entry = {
            "timestamp": datetime.now().isoformat(),
            "event": "Retrained KNN Model",
            "total_decisions": len(self.decisions)
        }
        self.learning_log.append(log_entry)
        self.decisions_since_last_train = 0
        # The ML engine would hook into this or check periodically
        
    def get_training_data(self):
        """Returns the collected decisions for model training."""
        return self.decisions
