from __future__ import annotations

import asyncio
import os
import sys
from pathlib import Path

import click

from tradutor.core.translator import Translator


@click.group(invoke_without_command=True)
@click.pass_context
def cli(ctx):
    """DeepSeek Translation Harness — professional translation pipeline."""
    if ctx.invoked_subcommand is None:
        click.echo(ctx.get_help())


@cli.command()
@click.argument("input_path", required=False)
@click.option("--to", "target", default="pt-BR", help="Target language (e.g. pt-BR, en, es)")
@click.option("--from", "source", default="auto", help="Source language (default: auto-detect)")
@click.option("--profile", default="auto", help="Translation profile (auto, technical, documentation, code, general, marketing)")
@click.option("--config", "config_path", default="config.yaml", help="Path to config.yaml")
@click.option("--stdin", is_flag=True, help="Read from stdin")
@click.option("--output", "-o", "output_path", default=None, help="Write translation to file")
@click.option("--verbose", "-v", is_flag=True, help="Show metadata and validation details")
def translate(input_path, target, source, profile, config_path, stdin, output_path, verbose):
    """Translate text or a file."""
    if stdin:
        text = sys.stdin.read()
    elif input_path:
        input_p = Path(input_path)
        if input_p.is_dir():
            _translate_directory(input_p, target, source, profile, config_path, output_path, verbose)
            return
        try:
            text = input_p.read_text(encoding="utf-8")
        except FileNotFoundError:
            click.echo(f"Error: file not found: {input_path}", err=True)
            sys.exit(1)
    else:
        click.echo("Error: provide a file path or use --stdin", err=True)
        sys.exit(1)

    if not text.strip():
        click.echo("Error: empty input", err=True)
        sys.exit(1)

    translator = Translator(config_path)
    result = asyncio.run(translator.translate(text, target, source, profile))

    if output_path:
        Path(output_path).write_text(result.translated, encoding="utf-8")
        click.echo(f"Written to {output_path}", err=True)
    else:
        click.echo(result.translated)

    if verbose:
        _print_metadata(result)


def _translate_directory(dir_path, target, source, profile, config_path, output_dir, verbose):
    """Translate all supported files in a directory."""
    extensions = {".md", ".txt", ".json", ".yaml", ".yml", ".html", ".py", ".js", ".ts"}
    files = sorted(f for f in dir_path.rglob("*") if f.is_file() and f.suffix in extensions)

    if not files:
        click.echo(f"No translatable files found in {dir_path}", err=True)
        return

    if output_dir:
        out = Path(output_dir)
        out.mkdir(parents=True, exist_ok=True)
    else:
        out = None

    translator = Translator(config_path)
    total = len(files)

    for i, f in enumerate(files, 1):
        rel = f.relative_to(dir_path)
        click.echo(f"[{i}/{total}] {rel}", err=True)

        text = f.read_text(encoding="utf-8")
        if not text.strip():
            click.echo(f"  skipped (empty)", err=True)
            continue

        result = asyncio.run(translator.translate(text, target, source, profile))

        if out:
            dest = out / rel
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_text(result.translated, encoding="utf-8")
            status = "PASS" if (result.validation and result.validation.passed) else "WARN"
            click.echo(f"  -> {dest} [{status}]", err=True)
        else:
            click.echo(f"\n--- {rel} ---")
            click.echo(result.translated)

        if verbose:
            _print_metadata(result)

    click.echo(f"\nDone: {total} files translated.", err=True)


@cli.command()
def interactive():
    """Interactive translation mode — type text, get translation."""
    click.echo("DeepSeek Translation Harness — Interactive Mode")
    click.echo("Type text to translate. Empty line submits. Ctrl+C to exit.")
    click.echo("Commands: :to <lang>  :from <lang>  :profile <name>  :quit")
    click.echo("")

    target = "pt-BR"
    source = "auto"
    profile = "auto"
    translator = Translator()

    while True:
        try:
            click.echo(f"[{source} -> {target} | {profile}]")
            lines = []
            while True:
                line = input("> " if not lines else "  ")
                if line == "":
                    break
                if line.startswith(":"):
                    parts = line.split(maxsplit=1)
                    cmd = parts[0]
                    arg = parts[1] if len(parts) > 1 else ""
                    if cmd == ":to":
                        target = arg or "pt-BR"
                        click.echo(f"  Target set to: {target}")
                    elif cmd == ":from":
                        source = arg or "auto"
                        click.echo(f"  Source set to: {source}")
                    elif cmd == ":profile":
                        profile = arg or "auto"
                        click.echo(f"  Profile set to: {profile}")
                    elif cmd in (":quit", ":exit", ":q"):
                        raise KeyboardInterrupt
                    else:
                        click.echo(f"  Unknown command: {cmd}")
                    continue
                lines.append(line)

            if not lines:
                continue

            text = "\n".join(lines)
            result = asyncio.run(translator.translate(text, target, source, profile))
            click.echo("")
            click.echo(result.translated)
            if result.validation and not result.validation.passed:
                click.echo(f"  [validation: {len(result.validation.failures)} issue(s)]", err=True)
            click.echo("")

        except (KeyboardInterrupt, EOFError):
            click.echo("\nBye.")
            break


@cli.command()
@click.option("--config", "config_path", default="config.yaml", help="Path to config.yaml")
def profiles(config_path):
    """List available translation profiles."""
    from tradutor.profiles.loader import ProfileLoader
    loader = ProfileLoader()
    click.echo("Available profiles:")
    for name in loader.list_profiles():
        p = loader.load(name)
        click.echo(f"  {name:20s} tone={p.tone:12s} strategy={p.strategy}")


@cli.command()
@click.option("--config", "config_path", default="config.yaml", help="Path to config.yaml")
def check(config_path):
    """Check configuration and provider connectivity."""
    click.echo("Checking configuration...")
    try:
        t = Translator(config_path)
        click.echo("  Config: OK")
        click.echo(f"  Provider: {t._config.get('provider', {}).get('name', '?')}")
        click.echo(f"  Model: {t._config.get('provider', {}).get('model', '?')}")

        has_key = bool(t._config.get("provider", {}).get("api_key"))
        click.echo(f"  API Key: {'set' if has_key else 'NOT SET'}")

        from tradutor.terminology.loader import DictionaryLoader
        dl = DictionaryLoader()
        dicts = dl.load_all()
        total_terms = sum(len(v) for v in dicts.values())
        click.echo(f"  Dictionaries: {total_terms} terms loaded")
        for name, d in dicts.items():
            click.echo(f"    {name}: {len(d)} entries")

        from tradutor.profiles.loader import ProfileLoader
        pl = ProfileLoader()
        click.echo(f"  Profiles: {len(pl.list_profiles())} available")

        if not has_key:
            click.echo("\n  Warning: DEEPSEEK_API_KEY not set. Set it in .env or environment.", err=True)

    except Exception as e:
        click.echo(f"  Error: {e}", err=True)
        sys.exit(1)


@cli.group()
def dict():
    """Manage translation dictionaries."""
    pass


@dict.command("list")
@click.option("--layer", default=None, help="Show only this layer (system, technical, project, user)")
def dict_list(layer):
    """List terms in dictionaries."""
    from tradutor.terminology.loader import DictionaryLoader
    dl = DictionaryLoader()
    dicts = dl.load_all()

    layers = [layer] if layer else ["user", "project", "technical", "system"]
    for name in layers:
        d = dicts.get(name, {})
        if not d:
            continue
        click.echo(f"\n[{name}] ({len(d)} terms)")
        for term, entry in sorted(d.items()):
            locked = " [LOCKED]" if entry.get("locked") else ""
            translation = entry.get("translation", "?")
            click.echo(f"  {term:30s} -> {translation}{locked}")


@dict.command("add")
@click.argument("term")
@click.argument("translation")
@click.option("--layer", default="user", help="Dictionary layer (default: user)")
@click.option("--locked", is_flag=True, help="Mark as locked (never translate)")
@click.option("--type", "term_type", default="technical_term", help="Term type")
def dict_add(term, translation, layer, locked, term_type):
    """Add a term to a dictionary."""
    import json
    path = Path("dictionaries") / f"{layer}.json"
    if not path.exists():
        click.echo(f"Error: dictionary {layer} not found at {path}", err=True)
        sys.exit(1)

    data = json.loads(path.read_text(encoding="utf-8"))
    data[term] = {
        "translation": translation,
        "type": term_type,
        "locked": locked,
        "context": [],
        "aliases": [],
    }
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    locked_str = " [LOCKED]" if locked else ""
    click.echo(f"Added to [{layer}]: {term} -> {translation}{locked_str}")


@dict.command("remove")
@click.argument("term")
@click.option("--layer", default="user", help="Dictionary layer (default: user)")
def dict_remove(term, layer):
    """Remove a term from a dictionary."""
    import json
    path = Path("dictionaries") / f"{layer}.json"
    if not path.exists():
        click.echo(f"Error: dictionary {layer} not found", err=True)
        sys.exit(1)

    data = json.loads(path.read_text(encoding="utf-8"))
    if term not in data:
        click.echo(f"Term '{term}' not found in [{layer}]", err=True)
        sys.exit(1)

    del data[term]
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    click.echo(f"Removed from [{layer}]: {term}")


@dict.command("search")
@click.argument("query")
def dict_search(query):
    """Search for a term across all dictionaries."""
    from tradutor.terminology.loader import DictionaryLoader
    dl = DictionaryLoader()
    dicts = dl.load_all()
    query_lower = query.lower()
    found = False

    for layer_name in ["user", "project", "technical", "system"]:
        d = dicts.get(layer_name, {})
        for term, entry in d.items():
            if query_lower in term.lower() or query_lower in entry.get("translation", "").lower():
                locked = " [LOCKED]" if entry.get("locked") else ""
                click.echo(f"  [{layer_name}] {term} -> {entry.get('translation', '?')}{locked}")
                found = True

    if not found:
        click.echo(f"No matches for '{query}'")


@cli.group()
def cache():
    """Manage translation cache."""
    pass


@cache.command("stats")
def cache_stats():
    """Show cache statistics."""
    from tradutor.memory.cache import TranslationCache
    import json
    c = TranslationCache()
    cache_path = Path("data/cache")
    if not cache_path.exists():
        click.echo("Cache is empty.")
        return

    files = list(cache_path.rglob("*.json"))
    total_size = sum(f.stat().st_size for f in files)
    click.echo(f"Cache entries: {len(files)}")
    click.echo(f"Cache size: {total_size / 1024:.1f} KB")

    if files:
        import time
        oldest = min(f.stat().st_mtime for f in files)
        newest = max(f.stat().st_mtime for f in files)
        click.echo(f"Oldest: {time.strftime('%Y-%m-%d %H:%M', time.localtime(oldest))}")
        click.echo(f"Newest: {time.strftime('%Y-%m-%d %H:%M', time.localtime(newest))}")


@cache.command("clear")
@click.confirmation_option(prompt="Clear all cached translations?")
def cache_clear():
    """Clear all cached translations."""
    from tradutor.memory.cache import TranslationCache
    c = TranslationCache()
    count = c.clear()
    click.echo(f"Cleared {count} cache entries.")


@cli.group()
def tm():
    """Manage translation memory."""
    pass


@tm.command("stats")
def tm_stats():
    """Show translation memory statistics."""
    tm_path = Path("data/tm")
    if not tm_path.exists():
        click.echo("Translation memory is empty.")
        return

    import json
    files = list(tm_path.glob("*.json"))
    for f in sorted(files):
        try:
            data = json.loads(f.read_text(encoding="utf-8"))
            click.echo(f"  {f.stem}: {len(data)} entries")
        except (json.JSONDecodeError, OSError):
            click.echo(f"  {f.stem}: (corrupt)")

    total = sum(
        len(json.loads(f.read_text(encoding="utf-8")))
        for f in files
        if f.exists()
    )
    click.echo(f"\nTotal: {total} translation pairs")


@tm.command("export")
@click.argument("output_path")
@click.option("--pair", default=None, help="Language pair (e.g. en_pt-BR)")
def tm_export(output_path, pair):
    """Export translation memory to a file."""
    import json
    tm_path = Path("data/tm")

    if pair:
        src = tm_path / f"{pair}.json"
        if not src.exists():
            click.echo(f"No TM for pair {pair}", err=True)
            sys.exit(1)
        data = json.loads(src.read_text(encoding="utf-8"))
    else:
        data = {}
        for f in sorted(tm_path.glob("*.json")):
            entries = json.loads(f.read_text(encoding="utf-8"))
            data[f.stem] = entries

    Path(output_path).write_text(
        json.dumps(data, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    click.echo(f"Exported to {output_path}")


@tm.command("clear")
@click.confirmation_option(prompt="Clear all translation memory?")
def tm_clear():
    """Clear all translation memory."""
    tm_path = Path("data/tm")
    if not tm_path.exists():
        click.echo("Nothing to clear.")
        return
    count = 0
    for f in tm_path.glob("*.json"):
        f.unlink()
        count += 1
    click.echo(f"Cleared {count} TM files.")


def _print_metadata(result):
    """Print translation metadata to stderr."""
    click.echo("---", err=True)
    click.echo(f"Source: {result.source_lang}", err=True)
    click.echo(f"Target: {result.target_lang}", err=True)
    click.echo(f"Cache hit: {result.from_cache}", err=True)
    click.echo(f"TM hit: {result.from_tm}", err=True)
    click.echo(f"Protected tokens: {result.protected_tokens}", err=True)
    click.echo(f"Terms used: {len(result.terms_used)}", err=True)
    if result.validation:
        status = "PASS" if result.validation.passed else "FAIL"
        click.echo(f"Validation: {status} (score: {result.validation.score:.2f})", err=True)
        for f in result.validation.failures:
            click.echo(f"  [{f.severity}] {f.check}: {f.message}", err=True)
    if result.metadata:
        click.echo(f"Format: {result.metadata.get('format', '?')}", err=True)
        click.echo(f"Profile: {result.metadata.get('profile', '?')}", err=True)
        click.echo(f"Strategy: {result.metadata.get('strategy', '?')}", err=True)
        if result.metadata.get("domains"):
            click.echo(f"Domains: {', '.join(result.metadata['domains'])}", err=True)


def __main__():
    cli()


if __name__ == "__main__":
    __main__()
