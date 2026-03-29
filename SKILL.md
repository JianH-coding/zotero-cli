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

## Examples

### Search for AI-related papers

```bash
zotero-cli search all "AI"
```

### Get a specific paper's full details

```bash
zotero-cli item get 2434
```

### List all collections

```bash
zotero-cli collection list
```
