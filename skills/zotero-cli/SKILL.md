---
name: zotero-cli
description: Read-only CLI for accessing Zotero libraries, collections, items, and search with JSON output
version: 1.0.0
command: zotero-cli
author: Zotero CLI Team
license: MIT
---
# zotero-cli Skill

A read-only command-line interface for accessing your Zotero bibliography database directly via SQLite. Provides JSON output for easy integration with AI agents.

## Command Groups

### Library Operations

```bash
# List libraries
zotero-cli library list
```

### Collection Operations

```bash
# List all collections
zotero-cli collection list

# Show collection tree hierarchy
zotero-cli collection tree

# List items in a specific collection (by collection ID)
zotero-cli collection items <collection_id>
```

### Item Operations

```bash
# Get full item details by item ID
zotero-cli item get <item_id>

# Get just the abstract of an item
zotero-cli item abstract <item_id>
```

### Search Operations

```bash
# Search across all fields (excludes PDFs/attachments)
zotero-cli search all "<query>"

# Search by title
zotero-cli search title "<query>"

# Search by author
zotero-cli search author "<query>"

# Search by tag
zotero-cli search tag "<query>"
```

## Output Format

All commands return JSON:

```json
{
  "count": 2,
  "results": [
    {
      "id": 1234,
      "key": "ABC123DEF",
      "title": "Paper Title",
      "firstAuthor": "First Last",
      "date": "2023",
      "publicationTitle": "Journal Name"
    }
  ]
}
```

## Agent Usage Guide

### Getting Started

1. **First-time setup**: If not configured, use `zotero-cli --config` to check, or `zotero-cli --set-path <path>` to set the data directory. The default Zotero path on Windows is `C:\Users\<User>\Zotero`.
2. **Workflow pattern**:

   - List collections with `zotero-cli collection list` to find collection IDs
   - Browse collection items with `zotero-cli collection items <id>`
   - Search with `zotero-cli search all "<terms>"`
   - Get full details with `zotero-cli item get <item_id>`

### Common Tasks

**Find a paper by title:**

```bash
zotero-cli search title "AI"
```

**Get abstract of a specific paper:**

```bash
zotero-cli item abstract 2434
```

**Browse all papers in a collection:**

```bash
zotero-cli collection list          # Find collection ID
zotero-cli collection items 16      # List items in that collection
```

## Notes

- **Read-only**: This tool never modifies your Zotero database
- **No PDFs**: Search results exclude attachments/PDFs, only returning metadata
- **SQLite access**: Uses read-only SQLite connection to `zotero.sqlite`
- **Config file**: Stored at `~/.zotero-cli/config.json`


## Utility Scripts

Reusable Python modules are located in the `scripts/` subfolder of this skill:

- **`scripts/zotero_utils.py`** — Zotero search and matching:

  - `search_zotero(search_type, query)` — Search by "title", "author", "all", or "tag". Returns list of result dicts.
  - `get_item_details(item_id)` — Full metadata for an item.
  - `get_item_abstract(item_id)` — Abstract text for an item.
  - `normalize_title(s)` — Lowercase, strip punctuation/dashes for comparison.
  - `titles_match(title_a, title_b, threshold=0.55)` — Fuzzy title comparison (exact, containment, or word overlap).
  - `search_by_title_progressive(title)` — Try full title, then 6-word, 4-word, 3-word prefixes. Returns `(found, item_id, zotero_title)`.
  - `search_by_author_and_title(author_last_name, title)` — Author search + title verification.
  - `find_paper_in_zotero(title, author_last_name)` — Combined strategy: title-progressive then author fallback.
- **`scripts/ref_parser.py`** — Reference parsing and BibTeX conversion:

  - `read_references(text_file)` — Extract raw entries from `## References` section of a Markdown file.
  - `parse_chicago_entry(entry)` — Parse a Chicago 17th ed. reference into structured fields.
  - `generate_cite_key(info)` — Create BibTeX key from first author last name + year.
  - `to_bibtex(info)` — Convert parsed info dict to BibTeX entry string.
  - `extract_first_author_last_name(authors_raw)` — Get last name of first author.

**Important**: `zotero-cli search title` uses **phrase matching**, not keyword matching. `"angle of reach"` works but `"angle reach mobility"` returns nothing. Always use `search_by_title_progressive()` or try progressively shorter substrings.


## Usage

### Usage 1: Check Reference List Against Zotero

**When to use:** The user asks to verify, audit, or cross-check a reference list against the Zotero library.

**Workflow:**

1. Import the utility modules (adjust path to the skill's `scripts/` folder):

   ```python
   import sys
   sys.path.insert(0, r"<path-to-skill>/scripts")
   from ref_parser import read_references, parse_chicago_entry, to_bibtex, extract_first_author_last_name
   from zotero_utils import find_paper_in_zotero
   ```
2. Read the references section from the manuscript:

   ```python
   raw_entries = read_references("Text.md")
   ```
3. For each entry, parse it, check Zotero, and build BibTeX output:

   ```python
   for raw in raw_entries:
       info = parse_chicago_entry(raw)
       author_last = extract_first_author_last_name(info.get("authors_raw", ""))
       found, zid, ztitle = find_paper_in_zotero(
           title=info.get("title", ""),
           author_last_name=author_last
       )
       bib = to_bibtex(info)
       if not found:
           bib = f"[NOT FOUND]\n{bib}"
   ```
4. Write all entries to `ref.bib` with a summary header:

   ```
   % Total: N | Found in Zotero: X | Not found: Y
   ```
5. **Manual verification is recommended** for matches with short or generic titles (e.g., "Risk Assessment and Management") to detect false positives. Use `zotero-cli item get <id>` to inspect matched items.

---

### Usage 2: Find Citation for Selected Text

**When to use:** The user selects a passage in the manuscript and asks to find the corresponding citation(s) from Zotero. The goal is to identify papers whose content matches the claims made in the selected text and insert proper in-text citations and reference list entries.

**Workflow:**

1. **Extract key concepts** from the selected text. Identify:

   - Core technical claims or findings (e.g., "rainfall threshold for debris flow initiation")
   - Specific methods or models mentioned (e.g., "physics-informed neural networks")
   - Author names, if any are mentioned but not cited
   - Domain-specific terms (e.g., "factor of safety", "runout distance")
2. **Search Zotero** using the extracted concepts. Try multiple strategies:

   ```bash
   # Try the most specific technical phrase first
   zotero-cli search title "rainfall threshold debris flow"

   # Try author name if mentioned in text
   zotero-cli search author "Guzzetti"

   # Try broader terms if specific search returns nothing
   zotero-cli search all "debris flow initiation rainfall"
   ```

   Remember: search uses **phrase matching**. If a long phrase returns nothing, shorten it progressively. Use 3–6 word phrases that are distinctive.
3. **Verify candidates by reading abstracts.** For each promising result:

   ```bash
   zotero-cli item abstract <item_id>
   ```

   Check whether the abstract content aligns with the specific claim in the selected text. A match requires that:

   - The paper's topic directly relates to the claim
   - The abstract (or title) supports the specific finding or method described
   - The year and author are plausible for the context
4. **Get full details** of confirmed matches for formatting the reference:

   ```bash
   zotero-cli item get <item_id>
   ```
5. **Insert the citation** into the text in the appropriate format (e.g., Chicago author-date: `(Guzzetti et al. 2008)`), and add the full reference to the References section if not already present.
6. **If no match is found in Zotero**, inform the user that the Zotero library does not contain a matching paper and suggest keywords for manual literature search.

---

### Usage 3: Fill Placeholders with Data from Papers

**When to use:** The user selects a sentence containing placeholder values (marked as `PLACEHOLDER`, `X`, `XX`, `[?]`, or similar) and wants the actual numbers filled in from the source paper.

**Workflow:**

1. **Identify the placeholders** in the selected text. For example:

   > "The empirical rainfall threshold proposed by Caine (1980) is I = X × D^(−X), where I is intensity in mm/h and D is duration in hours."
   >

   Here, the two `X` values are placeholders for numerical constants.
2. **Extract context clues** to find the source paper:

   - Author names and years cited in the sentence (e.g., "Caine (1980)")
   - Technical terms describing the result (e.g., "rainfall threshold", "intensity–duration")
   - The type of data expected (coefficients, percentages, counts, etc.)
3. **Search Zotero** for the source paper:

   ```bash
   # If author and year are given, search by author
   zotero-cli search author "Caine"

   # Or search by the technical concept
   zotero-cli search title "rainfall threshold"
   ```
4. **Read the abstract** to find the placeholder values:

   ```bash
   zotero-cli item abstract <item_id>
   ```
   Scan the abstract for the specific numbers. If the abstract contains the equation or values, extract them. In this example, the abstract might state: "I = 14.82 × D^(−0.39)".
5. **If the abstract does not contain the needed numbers**, inform the user:

   - Report what paper was found and its Zotero item ID
   - State that the abstract does not contain the specific values
   - Suggest the user check the full text of the paper
6. **Replace the placeholders** with the actual values found and ensure the citation is properly formatted.
