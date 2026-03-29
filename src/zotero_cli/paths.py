import os
import sys
from pathlib import Path

def find_zotero_data_dir(custom_path=None):
    if custom_path:
        path = Path(custom_path)
        if (path / "zotero.sqlite").exists():
            return str(path)
        return None

    if sys.platform == "win32":
        base = os.environ.get("APPDATA", "")
        if base:
            path = Path(base) / "Zotero" / "Zotero"
            if (path / "zotero.sqlite").exists():
                return str(path)

    elif sys.platform == "darwin":
        home = os.environ.get("HOME", "")
        if home:
            path = Path(home) / "Library" / "Application Support" / "Zotero" / "Profiles"
            if path.exists():
                for profile in path.iterdir():
                    if profile.is_dir() and (profile / "zotero.sqlite").exists():
                        return str(profile)

    else:
        home = os.environ.get("HOME", "")
        if home:
            path = Path(home) / ".zotero" / "Profiles"
            if path.exists():
                for profile in path.iterdir():
                    if profile.is_dir() and (profile / "zotero.sqlite").exists():
                        return str(profile)

    return None
