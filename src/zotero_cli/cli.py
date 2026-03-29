import json
import sys
import os
from typing import Optional
import click
from pathlib import Path

from .paths import find_zotero_data_dir
from .database import Database, DatabaseError, DatabaseNotFoundError, DatabaseLockedError
from .library import LibraryManager
from .items import ItemManager
from .search import SearchManager

def get_config_path() -> Path:
    """Get the path to the config file."""
    config_dir = Path.home() / ".zotero-cli"
    config_dir.mkdir(exist_ok=True)
    return config_dir / "config.json"

def load_config() -> dict:
    """Load the config file."""
    config_path = get_config_path()
    if config_path.exists():
        with open(config_path, "r") as f:
            return json.load(f)
    return {}

def save_config(config: dict):
    """Save the config file."""
    config_path = get_config_path()
    with open(config_path, "w") as f:
        json.dump(config, f, indent=2)

def get_stored_data_dir() -> Optional[str]:
    """Get the stored data directory from config."""
    config = load_config()
    return config.get("data_dir")

def set_stored_data_dir(path: str):
    """Set the stored data directory in config."""
    config = load_config()
    config["data_dir"] = path
    save_config(config)

def prompt_for_data_dir() -> str:
    """Prompt the user for the Zotero data directory."""
    click.echo(json.dumps({
        "message": "Zotero data directory not found. Please enter the path to your Zotero data directory."
    }))
    while True:
        path = click.prompt("Zotero data directory", type=str)
        path_obj = Path(path)
        if (path_obj / "zotero.sqlite").exists():
            set_stored_data_dir(str(path_obj))
            click.echo(json.dumps({
                "message": f"Data directory saved to {get_config_path()}"
            }))
            return str(path_obj)
        else:
            click.echo(json.dumps({
                "error": f"zotero.sqlite not found in {path}. Please try again."
            }))

class Context:
    def __init__(self):
        self.data_dir: Optional[str] = None
        self.db: Optional[Database] = None
        self.current_library: int = 1
        self.current_collection: Optional[int] = None

pass_context = click.make_pass_decorator(Context, ensure=True)

def get_db(ctx: Context) -> Database:
    if ctx.db is None:
        if not ctx.data_dir:
            # Try in order: --data-dir, stored config, auto-detect, prompt
            ctx.data_dir = get_stored_data_dir()
            if not ctx.data_dir:
                ctx.data_dir = find_zotero_data_dir()
            if not ctx.data_dir:
                ctx.data_dir = prompt_for_data_dir()
        ctx.db = Database(ctx.data_dir)
    return ctx.db

def print_json(data):
    click.echo(json.dumps(data, indent=2))

@click.group(invoke_without_command=True)
@click.option("--data-dir", help="Path to Zotero data directory")
@click.option("--config", is_flag=True, help="Show current configuration")
@click.option("--set-path", help="Set the default Zotero data directory path")
@pass_context
def cli(ctx, data_dir, config, set_path):
    """Zotero CLI - Read-only access to your Zotero library."""
    if config:
        # Show config
        stored_path = get_stored_data_dir()
        print_json({
            "config_file": str(get_config_path()),
            "data_dir": stored_path or "not set"
        })
        return

    if set_path:
        # Set the default path
        path_obj = Path(set_path)
        if (path_obj / "zotero.sqlite").exists():
            set_stored_data_dir(str(path_obj))
            print_json({
                "message": f"Data directory set to {path_obj}",
                "config_file": str(get_config_path())
            })
        else:
            print_json({
                "error": f"zotero.sqlite not found in {set_path}"
            })
        return

    if data_dir:
        ctx.data_dir = data_dir

    if click.get_current_context().invoked_subcommand is None:
        click.echo(json.dumps({"message": "Welcome to Zotero CLI. Type '--help' for commands."}))

@cli.group()
def library():
    """Library operations."""
    pass

@library.command("list")
@pass_context
def library_list(ctx):
    """List all libraries."""
    try:
        db = get_db(ctx)
        manager = LibraryManager(db)
        libraries = manager.get_libraries()
        print_json({"count": len(libraries), "results": libraries})
    except (DatabaseError, DatabaseNotFoundError, DatabaseLockedError) as e:
        print_json({"error": str(e)})
        sys.exit(1)

@cli.group()
def collection():
    """Collection operations."""
    pass

@collection.command("list")
@pass_context
def collection_list(ctx):
    """List collections."""
    try:
        db = get_db(ctx)
        manager = LibraryManager(db)
        collections = manager.get_collections(ctx.current_library)
        print_json({"count": len(collections), "results": collections})
    except (DatabaseError, DatabaseNotFoundError, DatabaseLockedError) as e:
        print_json({"error": str(e)})
        sys.exit(1)

@collection.command("tree")
@pass_context
def collection_tree(ctx):
    """Show collection hierarchy as tree."""
    try:
        db = get_db(ctx)
        manager = LibraryManager(db)
        tree = manager.get_collection_tree(ctx.current_library)
        print_json(tree)
    except (DatabaseError, DatabaseNotFoundError, DatabaseLockedError) as e:
        print_json({"error": str(e)})
        sys.exit(1)

@collection.command("items")
@click.argument("collection_id", type=int)
@pass_context
def collection_items(ctx, collection_id):
    """List items in a collection."""
    try:
        db = get_db(ctx)
        manager = LibraryManager(db)
        items = manager.get_collection_items(collection_id)
        print_json({"count": len(items), "results": items})
    except (DatabaseError, DatabaseNotFoundError, DatabaseLockedError) as e:
        print_json({"error": str(e)})
        sys.exit(1)

@cli.group()
def item():
    """Individual item operations."""
    pass

@item.command("get")
@click.argument("item_id", type=int)
@pass_context
def item_get(ctx, item_id):
    """Get a specific item by ID."""
    try:
        db = get_db(ctx)
        manager = ItemManager(db)
        item = manager.get_item(item_id)
        if item:
            print_json(item)
        else:
            print_json({"error": f"Item not found: {item_id}"})
            sys.exit(1)
    except (DatabaseError, DatabaseNotFoundError, DatabaseLockedError) as e:
        print_json({"error": str(e)})
        sys.exit(1)

@item.command("abstract")
@click.argument("item_id", type=int)
@pass_context
def item_abstract(ctx, item_id):
    """Show just the abstract of an item."""
    try:
        db = get_db(ctx)
        manager = ItemManager(db)
        abstract = manager.get_abstract(item_id)
        print_json({"item_id": item_id, "abstract": abstract or ""})
    except (DatabaseError, DatabaseNotFoundError, DatabaseLockedError) as e:
        print_json({"error": str(e)})
        sys.exit(1)

@cli.group()
def search():
    """Search operations."""
    pass

@search.command("all")
@click.argument("query")
@pass_context
def search_all(ctx, query):
    """Search across all items."""
    try:
        db = get_db(ctx)
        manager = SearchManager(db)
        results = manager.search_all(query)
        print_json(results)
    except (DatabaseError, DatabaseNotFoundError, DatabaseLockedError) as e:
        print_json({"error": str(e)})
        sys.exit(1)

@search.command("title")
@click.argument("query")
@pass_context
def search_title(ctx, query):
    """Search by title."""
    try:
        db = get_db(ctx)
        manager = SearchManager(db)
        results = manager.search_by_title(query)
        print_json(results)
    except (DatabaseError, DatabaseNotFoundError, DatabaseLockedError) as e:
        print_json({"error": str(e)})
        sys.exit(1)

@search.command("author")
@click.argument("query")
@pass_context
def search_author(ctx, query):
    """Search by author."""
    try:
        db = get_db(ctx)
        manager = SearchManager(db)
        results = manager.search_by_author(query)
        print_json(results)
    except (DatabaseError, DatabaseNotFoundError, DatabaseLockedError) as e:
        print_json({"error": str(e)})
        sys.exit(1)

@search.command("tag")
@click.argument("query")
@pass_context
def search_tag(ctx, query):
    """Search by tag."""
    try:
        db = get_db(ctx)
        manager = SearchManager(db)
        results = manager.search_by_tag(query)
        print_json(results)
    except (DatabaseError, DatabaseNotFoundError, DatabaseLockedError) as e:
        print_json({"error": str(e)})
        sys.exit(1)

if __name__ == "__main__":
    cli()
