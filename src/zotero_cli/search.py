from typing import List, Dict, Any, Optional
from .database import Database
from .items import ItemManager

class SearchManager:
    def __init__(self, db: Database):
        self.db = db
        self.item_manager = ItemManager(db)

    def _enrich_item(self, item_row: Dict[str, Any]) -> Dict[str, Any]:
        """Enrich an item row with title, author, date, and publication."""
        item_data = dict(item_row)

        # Get title
        title_query = """
            SELECT v.value
            FROM itemData d
            JOIN itemDataValues v ON d.valueID = v.valueID
            JOIN fields f ON d.fieldID = f.fieldID
            WHERE d.itemID = ? AND f.fieldName = 'title'
        """
        title_rows = self.db.execute(title_query, [item_row["id"]])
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
        author_rows = self.db.execute(author_query, [item_row["id"]])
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
        date_rows = self.db.execute(date_query, [item_row["id"]])
        item_data["date"] = date_rows[0]["value"] if date_rows else ""

        # Get publication
        pub_query = """
            SELECT v.value
            FROM itemData d
            JOIN itemDataValues v ON d.valueID = v.valueID
            JOIN fields f ON d.fieldID = f.fieldID
            WHERE d.itemID = ? AND f.fieldName = 'publicationTitle'
        """
        pub_rows = self.db.execute(pub_query, [item_row["id"]])
        item_data["publicationTitle"] = pub_rows[0]["value"] if pub_rows else ""

        return item_data

    def search_all(self, query: str) -> Dict[str, Any]:
        items = self.item_manager.search_items(query)
        return {"count": len(items), "results": items}

    def search_by_title(self, query: str) -> Dict[str, Any]:
        search_query = """
            SELECT DISTINCT i.itemID as id, i.key
            FROM items i
            JOIN itemData d ON i.itemID = d.itemID
            JOIN itemDataValues v ON d.valueID = v.valueID
            JOIN fields f ON d.fieldID = f.fieldID
            JOIN itemTypes it ON i.itemTypeID = it.itemTypeID
            WHERE f.fieldName = 'title' AND v.value LIKE ?
            AND it.typeName != 'attachment'
            ORDER BY i.dateAdded DESC
        """
        like_query = f"%{query}%"
        rows = self.db.execute(search_query, [like_query])
        items = [self._enrich_item(row) for row in rows]
        return {"count": len(items), "results": items}

    def search_by_author(self, query: str) -> Dict[str, Any]:
        search_query = """
            SELECT DISTINCT i.itemID as id, i.key
            FROM items i
            JOIN itemCreators ic ON i.itemID = ic.itemID
            JOIN creators c ON ic.creatorID = c.creatorID
            JOIN itemTypes it ON i.itemTypeID = it.itemTypeID
            WHERE (c.firstName LIKE ? OR c.lastName LIKE ?)
            AND it.typeName != 'attachment'
            ORDER BY i.dateAdded DESC
        """
        like_query = f"%{query}%"
        rows = self.db.execute(search_query, [like_query, like_query])
        items = [self._enrich_item(row) for row in rows]
        return {"count": len(items), "results": items}

    def search_by_tag(self, query: str) -> Dict[str, Any]:
        search_query = """
            SELECT DISTINCT i.itemID as id, i.key
            FROM items i
            JOIN itemTags it ON i.itemID = it.itemID
            JOIN tags t ON it.tagID = t.tagID
            JOIN itemTypes ity ON i.itemTypeID = ity.itemTypeID
            WHERE t.name LIKE ?
            AND ity.typeName != 'attachment'
            ORDER BY i.dateAdded DESC
        """
        like_query = f"%{query}%"
        rows = self.db.execute(search_query, [like_query])
        items = [self._enrich_item(row) for row in rows]
        return {"count": len(items), "results": items}
