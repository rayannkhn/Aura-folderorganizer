"""
Feature 2: File Relationship Graph
Builds a graph of related files using BFS to find connected components.
Edges are created when files share: name pattern, creation date,
same type in same folder, or are detected duplicates.
"""
from collections import defaultdict, deque
from pathlib import Path
from datetime import datetime


class RelationshipGraph:
    def __init__(self):
        self.adjacency = defaultdict(set)   # path → set of related paths
        self.nodes = {}                      # path → file_data dict
        self.components = []                 # list of sets of paths

    def build(self, files_data, duplicates=None):
        """Build the relationship graph from scanned file data."""
        self.adjacency.clear()
        self.nodes.clear()
        self.components.clear()

        file_items = [f for f in files_data if not f.get('is_dir', False)]
        for f in file_items:
            self.nodes[f['path']] = f

        paths = list(self.nodes.keys())

        # --- Edge: same name stem ---
        stem_map = defaultdict(list)
        for p in paths:
            stem = Path(p).stem.lower().split('_')[0].split('-')[0].split('(')[0].strip()
            if len(stem) > 2:
                stem_map[stem].append(p)
        for stem, group in stem_map.items():
            if len(group) > 1:
                for i in range(len(group)):
                    for j in range(i + 1, len(group)):
                        self._add_edge(group[i], group[j])

        # --- Edge: created on same date ---
        date_map = defaultdict(list)
        for p in paths:
            f = self.nodes[p]
            day = datetime.fromtimestamp(f.get('created_at', 0)).strftime('%Y-%m-%d')
            date_map[day].append(p)
        for day, group in date_map.items():
            if 1 < len(group) <= 50:  # skip huge groups
                for i in range(len(group)):
                    for j in range(i + 1, len(group)):
                        self._add_edge(group[i], group[j])

        # --- Edge: same extension in same folder ---
        folder_ext_map = defaultdict(list)
        for p in paths:
            f = self.nodes[p]
            key = (str(Path(p).parent), f.get('extension', '').lower())
            folder_ext_map[key].append(p)
        for key, group in folder_ext_map.items():
            if 1 < len(group) <= 30:
                for i in range(len(group)):
                    for j in range(i + 1, len(group)):
                        self._add_edge(group[i], group[j])

        # --- Edge: duplicates ---
        if duplicates:
            for dup_group in duplicates:
                dup_paths = [f['path'] for f in dup_group.get('files', [])]
                for i in range(len(dup_paths)):
                    for j in range(i + 1, len(dup_paths)):
                        self._add_edge(dup_paths[i], dup_paths[j])

        # --- BFS to find connected components ---
        visited = set()
        for p in paths:
            if p not in visited:
                component = self._bfs(p, visited)
                if len(component) > 1:
                    self.components.append(component)

    def _add_edge(self, a, b):
        self.adjacency[a].add(b)
        self.adjacency[b].add(a)

    def _bfs(self, start, visited):
        """BFS traversal from start node, returns the connected component."""
        queue = deque([start])
        component = set()
        while queue:
            node = queue.popleft()
            if node in visited:
                continue
            visited.add(node)
            component.add(node)
            for neighbor in self.adjacency.get(node, []):
                if neighbor not in visited:
                    queue.append(neighbor)
        return component

    def get_neighbors(self, path):
        """Return all files directly related to the given path."""
        return list(self.adjacency.get(path, []))
