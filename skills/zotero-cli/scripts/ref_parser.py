"""
Reference parsing and BibTeX conversion utilities.
Handles Chicago 17th edition formatted references.
"""
import re


def read_references(text_file):
    """Read the References section from a Markdown file.
    
    Expects a '## References' heading. Returns list of raw entry strings.
    """
    with open(text_file, "r", encoding="utf-8") as f:
        content = f.read()
    match = re.search(r'^## References\s*\n', content, re.MULTILINE)
    if not match:
        raise ValueError("Could not find ## References section")
    ref_text = content[match.end():]
    return [e.strip() for e in re.split(r'\n\n+', ref_text) if e.strip()]


def parse_chicago_entry(entry):
    """Parse a Chicago 17th ed. reference entry into structured fields.
    
    Returns dict with keys: raw, doi, url, year, year_suffix, authors_raw,
    title, journal, volume, issue, pages, editor, address, publisher, cite_key.
    """
    info = {"raw": entry}

    # DOI / URL
    doi_match = re.search(r'https://doi\.org/(\S+?)\.?\s*$', entry)
    if doi_match:
        info["doi"] = doi_match.group(1).rstrip(".")
    url_match = re.search(r'(https?://\S+?)\.?\s*$', entry)
    if url_match and "doi" not in info:
        info["url"] = url_match.group(1).rstrip(".")

    # Year (with optional a/b suffix)
    year_match = re.search(r'\.\s*(\d{4})([a-b])?\.\s', entry)
    if year_match:
        info["year"] = year_match.group(1)
        if year_match.group(2):
            info["year_suffix"] = year_match.group(2)

    # Authors (everything before the year)
    if year_match:
        info["authors_raw"] = entry[:year_match.start()].rstrip(",. ")

    # Title (quoted or italic)
    if year_match:
        after_year = entry[year_match.end():]
        quoted = re.match(r'\s*["\u201c](.+?)["\u201d]', after_year)
        italic = re.match(r'\s*\*(.+?)\*', after_year)
        if quoted:
            info["title"] = quoted.group(1).rstrip(".")
        elif italic:
            info["title"] = italic.group(1).rstrip(".")

    # Journal (italic, not the title)
    all_italics = re.findall(r'\*([^*]+)\*', entry)
    title_val = info.get("title", "")
    for it in all_italics:
        if it != title_val and not it.startswith("Proceedings"):
            info["journal"] = it
            break

    # Volume / issue / pages
    vol_match = re.search(r'\*\s*(\d+)\s*(?:\(([^)]+)\))?\s*:\s*(\S+?)\.', entry)
    if vol_match:
        info["volume"] = vol_match.group(1)
        if vol_match.group(2):
            info["issue"] = vol_match.group(2)
        info["pages"] = vol_match.group(3)

    # Book chapter fields
    if "In " in entry and "edited by" in entry:
        editor_match = re.search(r'edited by\s+(.+?),\s+(\d+)', entry)
        if editor_match:
            info["editor"] = editor_match.group(1)
        place_pub = re.search(r'(\d+[\u2013\-]\d+)\.\s+([^:]+):\s+([^.]+)', entry)
        if place_pub:
            info["address"] = place_pub.group(2).strip()
            info["publisher"] = place_pub.group(3).strip()

    info["cite_key"] = generate_cite_key(info)
    return info


def generate_cite_key(info):
    """Generate a BibTeX citation key from first author last name + year."""
    raw = info.get("authors_raw", "Unknown")
    year = info.get("year", "0000")
    suffix = info.get("year_suffix", "")
    first_author = raw.split(",")[0].strip()
    if "(" in first_author:
        first_author = first_author.split("(")[0].strip()
    last_name = re.sub(r'[^a-zA-Z]', '', first_author.split()[-1] if first_author else "Unknown")
    return f"{last_name}{year}{suffix}"


def to_bibtex(info):
    """Convert parsed reference info to a BibTeX entry string."""
    raw = info["raw"]
    entry_type = "article"
    if " In " in raw and ("Proceedings" in raw or "edited by" in raw):
        entry_type = "incollection"
    elif re.search(r'\d{4}[a-b]?\.\s*\*[^*]+\*\.', raw) and "journal" not in info:
        entry_type = "book"
    elif "arXiv" in raw:
        entry_type = "misc"
    elif "Report" in raw or "Map" in raw or "Scientific Investigations" in raw:
        entry_type = "techreport"

    lines = [f"@{entry_type}{{{info['cite_key']},"]
    field_map = [
        ("title", "title"), ("authors_raw", "author"), ("year", "year"),
        ("journal", "journal"), ("volume", "volume"), ("issue", "number"),
        ("pages", "pages"), ("doi", "doi"), ("url", "url"),
        ("publisher", "publisher"), ("address", "address"),
    ]
    for src_key, bib_key in field_map:
        if src_key in info:
            lines.append(f"  {bib_key} = {{{info[src_key]}}},")
    lines.append("}")
    return "\n".join(lines)


def extract_first_author_last_name(authors_raw):
    """Extract the last name of the first author from a raw author string."""
    first_part = authors_raw.split(",")[0].strip()
    if "(" in first_part:
        first_part = first_part.split("(")[0].strip()
    parts = first_part.split()
    return parts[-1] if parts else ""
