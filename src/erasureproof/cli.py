"""`ep` command line."""

from __future__ import annotations

import typer
from rich.console import Console

from erasureproof.config import get_config

app = typer.Typer(no_args_is_help=True, add_completion=False, help="ErasureProof: erase, repair, prove.")
console = Console()


@app.callback()
def main() -> None:
    """ErasureProof: erase, repair, prove."""


@app.command()
def world(branch: str = typer.Option("erasureproof/fix-erasure", help="Worktree branch for the agent")) -> None:
    """Build the live world: fresh shop, real sign-ups, orders, staff notes, exports, backup."""
    from erasureproof.world.build import build_world

    w = build_world(get_config(), branch, log=lambda m: console.print(f"[dim]{m}[/dim]"))
    console.print(f"[green]world ready[/green] orders={w['orders']}")


if __name__ == "__main__":
    app()
