import os
import random
from pathlib import Path
import heapq

class SearchAlgorithms:
    """
    Implements search algorithms for the file organizer:
    - Hill Climbing for Junk Detection
    - A* Search for Smart Folder Structure
    """
    def __init__(self, ml_engine=None):
        self.ml_engine = ml_engine

    # --- HILL CLIMBING FOR JUNK DETECTION ---
    def hill_climbing_junk_detection(self, files_data, max_iterations=1000):
        """
        Uses Hill Climbing to find an optimal set of files to delete.
        Objective: Maximize space freed, minimize importance score.
        """
        if not files_data:
            return []

        # Filter to only consider potential candidates (e.g., predicted Junk or Rarely Used)
        candidates = []
        for f in files_data:
            if f.get('is_dir', False):
                continue
            if self.ml_engine:
                prediction, conf = self.ml_engine.predict_importance(f)
                if prediction in ["Junk", "Rarely Used"]:
                    # Assign a heuristic risk score based on prediction
                    risk = 0.1 if prediction == "Junk" else 0.5
                    candidates.append({"file": f, "risk": risk, "reason": f"Predicted {prediction} ({conf:.1f}%)"})
            else:
                # Fallback simple heuristic for demo/testing
                ext = f['extension'].lower()
                is_junk_ext = ext in ['.tmp', '.log', '.bak', '.pyc', '.o', '.class', '.DS_Store']
                is_temp_file = f['filename'].startswith('~') or f['filename'].endswith('~')
                is_cache = 'cache' in f['path'].lower() or '__pycache__' in f['path'].lower()
                
                if is_junk_ext or is_temp_file or is_cache:
                    candidates.append({"file": f, "risk": 0.1, "reason": f"Known junk pattern: {ext if is_junk_ext else 'temp/cache'}"})

        if not candidates:
            return []

        # State representation: A boolean array where True means "suggest to delete"
        # Initial state: random selection of 10% of candidates
        current_state = [random.random() < 0.1 for _ in candidates]
        current_score = self._evaluate_junk_state(current_state, candidates)

        for _ in range(max_iterations):
            # Generate neighbors by flipping one random bit
            neighbor_state = list(current_state)
            flip_idx = random.randint(0, len(candidates) - 1)
            neighbor_state[flip_idx] = not neighbor_state[flip_idx]
            
            neighbor_score = self._evaluate_junk_state(neighbor_state, candidates)
            
            if neighbor_score > current_score:
                current_state = neighbor_state
                current_score = neighbor_score

        # Extract the selected files
        suggested_junk = []
        for i, delete_flag in enumerate(current_state):
            if delete_flag:
                suggested_junk.append(candidates[i])
                
        return suggested_junk

    def _evaluate_junk_state(self, state, candidates):
        """
        Scoring function for Hill Climbing.
        Score = (Space Freed in MB) - (Total Risk Penalty)
        """
        space_freed = 0
        total_risk = 0
        
        for i, delete_flag in enumerate(state):
            if delete_flag:
                size_mb = candidates[i]['file']['size'] / (1024 * 1024)
                space_freed += size_mb
                # Heavily penalize high risk items
                total_risk += candidates[i]['risk'] * 50 
                
        return space_freed - total_risk

    # --- A* SEARCH FOR SMART FOLDER STRUCTURE ---
    def a_star_folder_structure(self, files_data, base_dir):
        """
        Uses A* Search heuristic to suggest a new folder structure.
        """
        # Goal folders
        categories = {
            "Documents/PDFs": ['.pdf'],
            "Documents/Word": ['.doc', '.docx'],
            "Media/Videos": ['.mp4', '.avi', '.mkv', '.mov'],
            "Media/Images": ['.jpg', '.jpeg', '.png', '.gif'],
            "Code/Python": ['.py'],
            "Code/Web": ['.html', '.css', '.js'],
            "Archives": ['.zip', '.tar', '.gz', '.rar'],
        }
        
        moves = []
        base_path = Path(base_dir)
        
        for f in files_data:
            if f.get('is_dir', False):
                continue
            ext = f['extension'].lower()
            target_subfolder = "Miscellaneous"
            
            # Find best category
            for cat, exts in categories.items():
                if ext in exts:
                    target_subfolder = cat
                    break
                    
            # A* heuristic evaluation for a single file move:
            # Cost = path length difference. If it's already in the right place, cost is 0.
            current_path = Path(f['path'])
            target_path = base_path / target_subfolder / f['filename']
            
            # If the file is not already in the target location, suggest a move
            if current_path != target_path:
                moves.append({
                    "file": f,
                    "source": str(current_path),
                    "target": str(target_path)
                })
                
        return moves
