"""`ep` command line (also `python -m erasureproof`)."""

from __future__ import annotations

import json
import time
from pathlib import Path

import typer
from rich.console import Console

from erasureproof.config import get_config

app = typer.Typer(no_args_is_help=True, add_completion=False)
console = Console(highlight=False)


@app.callback()
def main() -> None:
    """ErasureProof: erase a customer, repair the code that keeps them, prove it."""


def _log(msg: str) -> None:
    style = (
        "red"
        if any(w in msg for w in ("DENIED", "QUARANTINED", "STOP", "REJECTED", "FAIL"))
        else ("green" if any(w in msg for w in ("PASS", "verified", "untouched", "erased")) else "")
    )
    console.print(msg, style=style or None, markup=False, soft_wrap=True)


def _run_dir(label: str) -> Path:
    return get_config().path(f"runs/{time.strftime('%Y%m%d-%H%M%S')}-{label}")


@app.command()
def world(branch: str = typer.Option("erasureproof/fix-erasure", help="worktree branch for the agent")) -> None:
    """Build the live world: fresh shop, real sign-ups, orders, staff notes, exports, backup."""
    from erasureproof.world.build import build_world

    w = build_world(get_config(), branch, log=lambda m: console.print(f"[dim]{m}[/dim]"))
    console.print(f"[green]world ready[/green] orders={w['orders']}")


@app.command()
def demo(
    yes: bool = typer.Option(False, "--yes", help="pre-approve every write (recorded as operator pre-approval)"),
    arm: str = typer.Option("sie", help="sie | baseline"),
    skip_world: bool = typer.Option(False, help="reuse the current world"),
    surprise: bool = typer.Option(False, help="drop an undeclared warehouse export into the inbound folder"),
) -> None:
    """Three cases end to end on one live shop: Alice, Bob (asks, then confirmed), Carol (injection + hold)."""
    from erasureproof.orchestrator import Run
    from erasureproof.world.build import build_world
    from erasureproof.world.people import BOB_A

    cfg = get_config()
    if not skip_world:
        build_world(cfg, "erasureproof/fix-erasure", log=lambda m: console.print(f"[dim]{m}[/dim]"))
    if surprise:
        from erasureproof.world.surprise import drop_surprise

        drop_surprise(cfg)
    run = Run(cfg, _run_dir(f"demo-{arm}"), arm=arm, approval="auto" if yes else "interactive", log=_log)
    try:
        for case, conf, label in (
            ("alice", None, "1-alice"),
            ("bob", None, "2-bob-ask"),
            ("bob", BOB_A.email, "3-bob-confirmed"),
            ("carol", None, "4-carol"),
        ):
            console.rule(f"case {label}")
            run.run_case(case, confirm_email=conf, label=label)
        console.rule("idempotency: Alice's ticket again")
        run.run_case("alice", label="5-alice-repeat")
    finally:
        run.shop.stop()
    from erasureproof.proof.bundle import write_run_manifest

    manifest = write_run_manifest(run)
    console.print(f"[bold]run saved[/bold] {run.run_dir}  ledger: {manifest['ledger_totals']}")


@app.command()
def case(
    name: str,
    confirm: str = typer.Option(None, help="operator-confirmed account email"),
    yes: bool = typer.Option(False, "--yes"),
    arm: str = typer.Option("sie"),
) -> None:
    """Run one case against the current world."""
    from erasureproof.orchestrator import Run

    run = Run(get_config(), _run_dir(f"case-{name}"), arm=arm, approval="auto" if yes else "interactive", log=_log)
    try:
        r = run.run_case(name, confirm_email=confirm)
    finally:
        run.shop.stop()
    console.print_json(json.dumps(r.headline))


@app.command()
def ablation(
    investigator: bool = typer.Option(True, help="also measure the investigator with each code-search arm"),
) -> None:
    """With vs without SIE on one live snapshot: occurrence recall, precision, residual after repair, tokens."""
    from erasureproof.evaluation.ablation import run_ablation

    cfg = get_config()
    out = cfg.path(f"runs/{time.strftime('%Y%m%d-%H%M%S')}-ablation")
    res = run_ablation(cfg, out, log=_log, investigator=investigator)
    console.print(f"[bold]ablation saved[/bold] {out}")
    console.print_json(
        json.dumps({a: {k: v for k, v in r.items() if k != "residual_stores"} for a, r in res["arms"].items()})
    )


@app.command("investigator-ablation")
def investigator_ablation_cmd(ablation_dir: Path, trials: int = typer.Option(3)) -> None:
    """Re-run only the investigator comparison (N interleaved trials per arm) into an existing ablation folder."""
    from erasureproof.evaluation.ablation import investigator_ablation

    cfg = get_config()
    for arm in ("baseline", "sie"):
        for old in (ablation_dir / arm).glob("investigator-*"):
            old.unlink()
    res = investigator_ablation(cfg, ablation_dir, log=_log, trials=trials)
    compare = json.loads((ablation_dir / "compare.json").read_text(encoding="utf-8"))
    compare["investigator"] = res
    (ablation_dir / "compare.json").write_text(json.dumps(compare, indent=2, default=str), encoding="utf-8")


@app.command()
def challenge(
    first: str = typer.Option(..., help="first name of a made-up customer"),
    last: str = typer.Option(..., help="last name"),
    email: str = typer.Option(..., help="their email (use a .test or example domain)"),
    phone: str = typer.Option(
        "020 7946 0999", help="a valid UK number; Ofcom's 020 7946 0xxx range is reserved for fiction"
    ),
    street: str = typer.Option("1 Judge Lane"),
    city: str = typer.Option("London"),
    postcode: str = typer.Option("EC1A 1BB"),
    note: str = typer.Option(None, help="free text a staff member writes on their order; mention them any way you like"),
    ticket: str = typer.Option(None, help="the deletion request, as free text"),
    yes: bool = typer.Option(False, "--yes"),
) -> None:
    """Bring your own customer: create them on the live (patched) shop, then let the agent erase them."""
    from erasureproof.orchestrator import Run
    from erasureproof.world.challenge import add_challenger, use_agent_branch
    from erasureproof.world.people import Person

    cfg = get_config()
    head = use_agent_branch(cfg)
    console.print(f"[dim]shop runs the agent's branch at {head}[/dim]")
    person = Person(
        key="challenge",
        first_name=first,
        last_name=last,
        email=email,
        phone=phone,
        line1=street,
        city=city,
        postcode=postcode,
        staff_note=note,
    )
    text = ticket or f"From: {first} {last} <{email}>\nSubject: delete my data\n\nPlease erase everything you hold about me."
    add_challenger(cfg, person, text, log=lambda m: console.print(f"[dim]{m}[/dim]"))
    run = Run(cfg, _run_dir("challenge"), arm="sie", approval="auto" if yes else "interactive", log=_log)
    try:
        r = run.run_case("challenge", label="challenge")
    finally:
        run.shop.stop()
    from erasureproof.proof.bundle import write_run_manifest

    write_run_manifest(run)
    console.print_json(json.dumps({"outcome": r.outcome, **r.headline}))
    console.print(f"receipt: {run.run_dir / 'cases' / 'challenge' / 'receipt.json'}")


@app.command()
def walkthrough() -> None:
    """Write docs/walkthrough.md, a readable account of the published run, generated from verified-run/."""
    from erasureproof.proof.walkthrough import write

    cfg = get_config()
    p = write(cfg.path("verified-run"), cfg.path("docs/walkthrough.md"))
    console.print(f"wrote {p}")


@app.command()
def publish(demo_dir: Path, ablation_dir: Path = typer.Option(None), challenge_dir: Path = typer.Option(None)) -> None:
    """Assemble verified-run/ from a demo run (+ ablation, + challenge) and write README numbers from score.py."""
    from erasureproof.proof.publish import publish as do_publish

    cfg = get_config()
    numbers = do_publish(
        cfg, demo_dir, ablation_dir, cfg.path("verified-run"), cfg.path("README.md"), challenge_dir=challenge_dir
    )
    console.print_json(json.dumps(numbers))


@app.command()
def rescore() -> None:
    """Re-derive verified-run/numbers.json from the evidence already published, and rewrite README numbers."""
    from erasureproof.proof.publish import rescore as do_rescore

    cfg = get_config()
    numbers = do_rescore(cfg.path("verified-run"), cfg.path("README.md"))
    console.print_json(json.dumps(numbers))


@app.command()
def verify(
    bundle: Path = typer.Option(None), tamper_demo: bool = typer.Option(False, help="show verify failing on an edited copy")
) -> None:
    """Offline: recompute every published number and check every hash. No network, no models."""
    import shutil

    from erasureproof.proof.verify import default_bundle, verify_bundle

    cfg = get_config()
    b = bundle or default_bundle()
    if tamper_demo:
        tmp = cfg.path(".tmp/tampered-run")
        if tmp.exists():
            shutil.rmtree(tmp)
        shutil.copytree(b, tmp)
        audit = tmp / "demo" / "audit.jsonl"
        lines = audit.read_text(encoding="utf-8").splitlines()
        lines[len(lines) // 2] = (
            lines[len(lines) // 2].replace('"denied"', '"allowed"', 1).replace('"allowed"', '"allowed "', 1)
        )
        audit.write_text("\n".join(lines) + "\n", encoding="utf-8")
        console.print(f"[yellow]edited one audit entry in a copy:[/yellow] {tmp}")
        b = tmp
    results = verify_bundle(b, cfg.path("README.md") if not tamper_demo else None)
    for name, ok, msg in results:
        console.print(f"{'PASS' if ok else 'FAIL'}  {name}: {msg}", style="green" if ok else "red", markup=False)
    if not all(ok for _, ok, _ in results):
        raise typer.Exit(1)
    console.print("verify: all checks passed", style="bold green")


@app.command()
def pr(yes: bool = typer.Option(False, "--yes", help="pre-approve the push and PR (recorded)")) -> None:
    """Push the agent's branch to YOUR fork of django-oscar and open a PR there (never upstream)."""
    from erasureproof.policy.approval import Approver
    from erasureproof.pr import open_pr
    from erasureproof.proof.audit import AuditLog

    cfg = get_config()
    audit = AuditLog(_run_dir("pr") / "audit.jsonl")
    url = open_pr(cfg, cfg.path("verified-run"), Approver("auto" if yes else "interactive", out=_log), audit, log=_log)
    console.print(f"[bold green]pull request:[/bold green] {url}")


@app.command("mcp")
def mcp_serve() -> None:
    """Serve the tool registry over MCP (stdio) for any coding agent."""
    from erasureproof.tools.mcp_server import serve

    serve()


@app.command()
def stop() -> None:
    """Kill switch: halt every write in every running agent and MCP server."""
    cfg = get_config()
    p = cfg.path(cfg.policy.kill_file)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(time.strftime("%Y-%m-%dT%H:%M:%S"), encoding="utf-8")
    console.print(f"[red]kill switch engaged[/red] ({p}); remove the file to resume")


if __name__ == "__main__":
    app()
