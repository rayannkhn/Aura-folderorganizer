import numpy as np
import matplotlib.pyplot as plt
import matplotlib.patches as patches
from datetime import datetime, timedelta
from collections import Counter

class ActivityHeatmap:
    """Feature 6: File Activity Heatmap.
    Visualizes file creation or modification activity over the past year.
    """
    def __init__(self):
        self.colors = {
            0: '#1E1E1E',   # No activity
            1: '#c084fc',   # 1-5 files (Light purple)
            2: '#9333ea',   # 6-15 files (Medium purple)
            3: '#6C63FF'    # 15+ files (Bright purple)
        }

    def generate_data(self, files_data, mode='modified'):
        """Aggregates activity by date."""
        dates = []
        for f in files_data:
            if f.get('is_dir'): continue
            
            ts = f.get('last_modified' if mode == 'modified' else 'created_at', 0)
            dt = datetime.fromtimestamp(ts).date()
            dates.append(dt)
        
        return Counter(dates)

    def draw_heatmap(self, activity_counts):
        """Draws a GitHub-style heatmap using matplotlib."""
        fig, ax = plt.subplots(figsize=(12, 3), facecolor='#1E1E1E')
        ax.set_facecolor('#1E1E1E')
        
        now = datetime.now().date()
        start_date = now - timedelta(days=364)
        # Find the preceding Sunday to start the grid
        start_date -= timedelta(days=(start_date.weekday() + 1) % 7)
        
        # 52 weeks x 7 days
        for week in range(53):
            for day in range(7):
                curr_date = start_date + timedelta(weeks=week, days=day)
                if curr_date > now:
                    continue
                
                count = activity_counts.get(curr_date, 0)
                if count == 0: color_idx = 0
                elif count <= 5: color_idx = 1
                elif count <= 15: color_idx = 2
                else: color_idx = 3
                
                rect = patches.Rectangle((week, 6-day), 0.8, 0.8, 
                                        facecolor=self.colors[color_idx],
                                        edgecolor='#333', linewidth=0.5)
                ax.add_patch(rect)

        ax.set_xlim(-1, 54)
        ax.set_ylim(-1, 8)
        ax.axis('off')
        
        # Add month labels
        for m in range(12):
            # Approximate week for each month
            m_date = (now - timedelta(days=30*m)).replace(day=1)
            # Find which week this month starts in
            delta = m_date - start_date
            week_idx = delta.days // 7
            if 0 <= week_idx <= 52:
                ax.text(week_idx, 7.2, m_date.strftime('%b'), color='#888', fontsize=8)

        plt.tight_layout()
        return fig

    def get_stats(self, activity_counts):
        """Calculates busiest day, month, and current streak."""
        if not activity_counts:
            return "No activity", "No activity", 0
        
        busiest_day = max(activity_counts, key=activity_counts.get)
        
        # Monthly aggregation
        months = Counter()
        for d, count in activity_counts.items():
            months[d.strftime('%B %Y')] += count
        busiest_month = max(months, key=months.get)
        
        # Current streak
        streak = 0
        curr = datetime.now().date()
        while curr in activity_counts:
            streak += 1
            curr -= timedelta(days=1)
            
        return busiest_day.strftime('%Y-%m-%d'), busiest_month, streak
