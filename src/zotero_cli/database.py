import sqlite3
from pathlib import Path
from typing import List, Dict, Any, Optional

class DatabaseError(Exception):
    pass

class DatabaseNotFoundError(DatabaseError):
    pass

class DatabaseLockedError(DatabaseError):
    pass

class Database:
    def __init__(self, data_dir: str):
        self.data_dir = Path(data_dir)
        self.db_path = self.data_dir / "zotero.sqlite"

        if not self.db_path.exists():
            raise DatabaseNotFoundError(f"Database not found: {self.db_path}")

        self._connection: Optional[sqlite3.Connection] = None

    def _connect(self) -> sqlite3.Connection:
        if self._connection is None:
            try:
                uri = f"file:{self.db_path}?mode=ro"
                self._connection = sqlite3.connect(uri, uri=True, check_same_thread=False)
                self._connection.row_factory = sqlite3.Row
            except sqlite3.OperationalError as e:
                if "database is locked" in str(e).lower():
                    raise DatabaseLockedError(
                        "Zotero database is locked. Please close Zotero and try again."
                    )
                raise DatabaseError(str(e))
        return self._connection

    def execute(self, query: str, params: List[Any] = None) -> List[Dict[str, Any]]:
        conn = self._connect()
        cursor = conn.cursor()

        try:
            if params is None:
                params = []
            cursor.execute(query, params)
            rows = cursor.fetchall()
            return [dict(row) for row in rows]
        except sqlite3.Error as e:
            raise DatabaseError(str(e))

    def close(self):
        if self._connection:
            self._connection.close()
            self._connection = None

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.close()
