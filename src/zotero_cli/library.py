from typing import List, Dict, Any, Optional
from .database import Database

class LibraryManager:
    def __init__(self, db: Database):
        self.db = db

    def get_libraries(self) -> List[Dict[str, Any]]:
        return [{"id": 1, "name": "My Library", "type": "personal"}]

    def get_collections(self, library_id: int = 1) -> List[Dict[str, Any]]:
        query = """
            SELECT collectionID as id, collectionName as name, parentCollectionID as parent_id
            FROM collections
            ORDER BY collectionName
        """
        rows = self.db.execute(query)
        return [
            {
                "id": row["id"],
                "key": "",  # Removed collectionKeys dependency
                "name": row["name"],
                "parent_id": row["parent_id"]
            }
            for row in rows
        ]

    def get_collection_tree(self, library_id: int = 1) -> List[Dict[str, Any]]:
        collections = self.get_collections(library_id)
        parent_map: Dict[Optional[int], List[Dict[str, Any]]] = {}
        for coll in collections:
            parent_id = coll["parent_id"]
            if parent_id not in parent_map:
                parent_map[parent_id] = []
            parent_map[parent_id].append(coll)

        def build_tree(parent_id: Optional[int] = None) -> List[Dict[str, Any]]:
            children = parent_map.get(parent_id, [])
            for child in children:
                child["children"] = build_tree(child["id"])
            return children

        return build_tree(None)

    def get_collection_items(self, collection_id: int) -> List[Dict[str, Any]]:
        query = """
            SELECT i.itemID as id, i.key, i.dateAdded, i.dateModified
            FROM items i
            JOIN collectionItems ci ON i.itemID = ci.itemID
            WHERE ci.collectionID = ?
            ORDER BY i.dateAdded DESC
        """
        rows = self.db.execute(query, [collection_id])
        return [dict(row) for row in rows]
