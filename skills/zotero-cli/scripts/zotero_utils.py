"""
Zotero search and matching utilities.
Provides functions for searching the Zotero library via zotero-cli
and comparing results against text references.
"""
import subprocess
import json
import re


def search_zotero(search_type, query):
    """Search Zotero by type ('title', 'author', 'all', 'tag').
    
    Note: zotero-cli search uses PHRASE matching, not keyword matching.
    For example, "angle of reach" finds results but "angle reach mobility" does not.
    Use progressively shorter substrings when full phrases don't match.
    
    Returns list of result dicts with keys: id, key, title, firstAuthor, date, publicationTitle.
    """
    try:
        clean = re.sub(r'[\u2013\u2014\u2018\u2019\u201c\u201d]', ' ', query)
        clean = re.sub(r'\s+', ' ', clean).strip()
        result = subprocess.run(
            ["zotero-cli", "search", search_type, clean],
            capture_output=True, text=True, timeout=30
        )
        if result.returncode != 0:
            return []
        data = json.loads(result.stdout)
        return data.get("results", [])
    except Exception:
        return []


def get_item_details(item_id):
    """Get full item details by Zotero item ID. Returns dict or None."""
    try:
        result = subprocess.run(
            ["zotero-cli", "item", "get", str(item_id)],
            capture_output=True, text=True, timeout=30
        )
        if result.returncode != 0:
            return None
        return json.loads(result.stdout)
    except Exception:
        return None


def get_item_abstract(item_id):
    """Get the abstract of a Zotero item. Returns string or None."""
    try:
        result = subprocess.run(
            ["zotero-cli", "item", "abstract", str(item_id)],
            capture_output=True, text=True, timeout=30
        )
        if result.returncode != 0:
            return None
        data = json.loads(result.stdout)
        return data.get("abstract", None)
    except Exception:
        return None


def normalize_title(s):
    """Normalize a title for comparison: lowercase, remove punctuation/dashes."""
    s = s.lower()
    s = re.sub(r'[\u2013\u2014\u2018\u2019\u201c\u201d\-]', ' ', s)
    s = re.sub(r'[^a-z0-9\s]', '', s)
    s = re.sub(r'\s+', ' ', s).strip()
    return s


def titles_match(title_a, title_b, threshold=0.55):
    """Check if two titles refer to the same work via exact, containment, or word overlap."""
    t1 = normalize_title(title_a)
    t2 = normalize_title(title_b)
    if not t1 or not t2:
        return False
    if t1 == t2:
        return True
    if t1 in t2 or t2 in t1:
        return True
    w1 = set(t1.split())
    w2 = set(t2.split())
    if not w1 or not w2:
        return False
    overlap = len(w1 & w2) / max(len(w1), len(w2))
    return overlap > threshold


def search_by_title_progressive(title):
    """Search Zotero by progressively shorter title phrases.
    
    Returns (found, item_id, zotero_title) or (False, None, None).
    """
    if not title:
        return False, None, None

    clean_title = re.sub(r'[\u2013\u2014\u2018\u2019\u201c\u201d]', '-', title)
    words = clean_title.split()
    phrases = [clean_title]
    if len(words) > 6:
        phrases.append(" ".join(words[:6]))
    if len(words) > 4:
        phrases.append(" ".join(words[:4]))
    if len(words) >= 3:
        phrases.append(" ".join(words[:3]))

    for phrase in phrases:
        results = search_zotero("title", phrase)
        for r in results:
            if titles_match(title, r["title"]):
                return True, r["id"], r["title"]
    return False, None, None


def search_by_author_and_title(author_last_name, title):
    """Search Zotero by author last name, then verify title match.
    
    Returns (found, item_id, zotero_title) or (False, None, None).
    """
    if not author_last_name or len(author_last_name) <= 2:
        return False, None, None
    results = search_zotero("author", author_last_name)
    for r in results:
        if titles_match(title, r["title"]):
            return True, r["id"], r["title"]
    return False, None, None


def find_paper_in_zotero(title="", author_last_name=""):
    """Combined search: try title phrases first, then author + title.
    
    Returns (found, item_id, zotero_title) or (False, None, None).
    """
    found, item_id, ztitle = search_by_title_progressive(title)
    if found:
        return True, item_id, ztitle
    return search_by_author_and_title(author_last_name, title)
