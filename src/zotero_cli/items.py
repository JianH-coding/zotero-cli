from typing import List, Dict, Any, Optional
from .database import Database

class ItemManager:
    def __init__(self, db: Database):
        self.db = db

    def get_item(self, item_id: int) -> Optional[Dict[str, Any]]:
        query = """
            SELECT itemID as id, key, itemTypeID, dateAdded, dateModified
            FROM items WHERE itemID = ?
        """
        rows = self.db.execute(query, [item_id])
        if not rows:
            return None

        item = dict(rows[0])
        item["itemType"] = self._get_item_type_name(item["itemTypeID"])
        del item["itemTypeID"]
        item.update(self._get_item_fields(item_id))
        item["creators"] = self._get_item_creators(item_id)
        item["tags"] = self._get_item_tags(item_id)
        item["collections"] = self._get_item_collections(item_id)
        return item

    def get_abstract(self, item_id: int) -> Optional[str]:
        query = """
            SELECT v.value
            FROM itemData d
            JOIN itemDataValues v ON d.valueID = v.valueID
            JOIN fields f ON d.fieldID = f.fieldID
            WHERE d.itemID = ? AND f.fieldName = 'abstractNote'
        """
        rows = self.db.execute(query, [item_id])
        return rows[0]["value"] if rows else None

    def search_items(self, query: str, field: Optional[str] = None) -> List[Dict[str, Any]]:
        search_query = """
            SELECT DISTINCT i.itemID as id, i.key
            FROM items i
            JOIN itemData d ON i.itemID = d.itemID
            JOIN itemDataValues v ON d.valueID = v.valueID
            JOIN itemTypes it ON i.itemTypeID = it.itemTypeID
            WHERE v.value LIKE ?
            AND it.typeName != 'attachment'
            ORDER BY i.dateAdded DESC
        """
        like_query = f"%{query}%"
        rows = self.db.execute(search_query, [like_query])

        # Enrich each item with title, first author, date, and publication
        items = []
        for row in rows:
            item_data = dict(row)

            # Get title
            title_query = """
                SELECT v.value
                FROM itemData d
                JOIN itemDataValues v ON d.valueID = v.valueID
                JOIN fields f ON d.fieldID = f.fieldID
                WHERE d.itemID = ? AND f.fieldName = 'title'
            """
            title_rows = self.db.execute(title_query, [row["id"]])
            item_data["title"] = title_rows[0]["value"] if title_rows else ""

            # Get first author
            author_query = """
                SELECT c.firstName, c.lastName
                FROM itemCreators ic
                JOIN creators c ON ic.creatorID = c.creatorID
                JOIN creatorTypes ct ON ic.creatorTypeID = ct.creatorTypeID
                WHERE ic.itemID = ? AND ct.creatorType = 'author'
                ORDER BY ic.orderIndex
                LIMIT 1
            """
            author_rows = self.db.execute(author_query, [row["id"]])
            if author_rows:
                first = author_rows[0]["firstName"] or ""
                last = author_rows[0]["lastName"] or ""
                item_data["firstAuthor"] = f"{first} {last}".strip()
            else:
                item_data["firstAuthor"] = ""

            # Get date
            date_query = """
                SELECT v.value
                FROM itemData d
                JOIN itemDataValues v ON d.valueID = v.valueID
                JOIN fields f ON d.fieldID = f.fieldID
                WHERE d.itemID = ? AND f.fieldName = 'date'
            """
            date_rows = self.db.execute(date_query, [row["id"]])
            item_data["date"] = date_rows[0]["value"] if date_rows else ""

            # Get publication
            pub_query = """
                SELECT v.value
                FROM itemData d
                JOIN itemDataValues v ON d.valueID = v.valueID
                JOIN fields f ON d.fieldID = f.fieldID
                WHERE d.itemID = ? AND f.fieldName = 'publicationTitle'
            """
            pub_rows = self.db.execute(pub_query, [row["id"]])
            item_data["publicationTitle"] = pub_rows[0]["value"] if pub_rows else ""

            items.append(item_data)

        return items

    def _get_item_type_name(self, type_id: int) -> str:
        query = "SELECT typeName FROM itemTypes WHERE itemTypeID = ?"
        rows = self.db.execute(query, [type_id])
        return rows[0]["typeName"] if rows else "unknown"

    def _get_item_fields(self, item_id: int) -> Dict[str, Any]:
        query = """
            SELECT f.fieldName, v.value
            FROM itemData d
            JOIN itemDataValues v ON d.valueID = v.valueID
            JOIN fields f ON d.fieldID = f.fieldID
            WHERE d.itemID = ?
        """
        rows = self.db.execute(query, [item_id])
        return {row["fieldName"]: row["value"] for row in rows}

    def _get_item_creators(self, item_id: int) -> List[Dict[str, Any]]:
        query = """
            SELECT c.firstName, c.lastName, ct.creatorType
            FROM itemCreators ic
            JOIN creators c ON ic.creatorID = c.creatorID
            JOIN creatorTypes ct ON ic.creatorTypeID = ct.creatorTypeID
            WHERE ic.itemID = ?
            ORDER BY ic.orderIndex
        """
        rows = self.db.execute(query, [item_id])
        return [dict(row) for row in rows]

    def _get_item_tags(self, item_id: int) -> List[str]:
        query = """
            SELECT t.name
            FROM itemTags it
            JOIN tags t ON it.tagID = t.tagID
            WHERE it.itemID = ?
        """
        rows = self.db.execute(query, [item_id])
        return [row["name"] for row in rows]

    def _get_item_collections(self, item_id: int) -> List[str]:
        """Get collections for an item."""
        # Just return empty list for now to avoid collectionKeys dependency
        return []
