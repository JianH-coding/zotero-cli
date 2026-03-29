# zotero-cli

Read-only CLI for Zotero bibliography management. Close Zotero before using (database lock).

## Installation

```bash
cd zotero-cli
pip install -e .
```

## Load the skill in Claude Code:

Move the SKILL.md file to your skills directory:

Personal skills: ~/.claude/skills/zotero-cli (available across all your projects)

Project-specific skills: .claude/skills/zotero-cli in your project root (only for that project)

## Configuration

First, set your Zotero data directory:

```bash
zotero-cli --set-path "C:\Users\<User>\Zotero" (where your zotero.sqlite is located)
```

Verify configuration:

```bash
zotero-cli --config
```

## Usage

```bash
# List libraries
zotero-cli library list

# List collections
zotero-cli collection list

# List items in collection
zotero-cli collection items <collection-id>

# Get item details
zotero-cli item get <item-id>

# Get item abstract
zotero-cli item abstract <item-id>

# Search all items
zotero-cli search all "machine learning"

# Search by title
zotero-cli search title "deep learning"

# Search by author
zotero-cli search author "smith"

# Search by tag
zotero-cli search tag "important"
```

## Commands

| Command                   | Description               |
| ------------------------- | ------------------------- |
| `library list`          | List all libraries        |
| `collection list`       | List collections          |
| `collection tree`       | Show collection hierarchy |
| `collection items <id>` | List items in collection  |
| `item get <id>`         | Get item details          |
| `item abstract <id>`    | Get item abstract         |
| `search all <query>`    | Search all items          |
| `search title <query>`  | Search by title           |
| `search author <query>` | Search by author          |
| `search tag <query>`    | Search by tag             |

## Notes

- All output is JSON
- Read-only - no modifications to Zotero database
- Close Zotero before using (database lock)
