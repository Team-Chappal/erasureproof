"""Bring your own customer: a judge-supplied person is created on the live shop, then erased.

The shop runs the agent's branch (the fixes it committed), so this also shows the second
deletion after a repair: code-fixed stores stay clean by construction, and only copies outside
the application (sent mail, a fresh CSV download) need erasing.
"""

from __future__ import annotations

import shutil
from datetime import date

from erasureproof.config import Config
from erasureproof.world.build import STAFF_PASSWORD, load_world
from erasureproof.world.people import PEOPLE, TICKETS, Person
from erasureproof.world.target import Shop, ensure_source, git
from erasureproof.world.traffic import Customer, Staff

AGENT_BRANCH = "erasureproof/fix-erasure"


def use_agent_branch(cfg: Config, branch: str = AGENT_BRANCH) -> str:
    """Point the worktree at the branch holding the agent's verified commits."""
    src = ensure_source(cfg)
    if git(["rev-parse", "--verify", branch], src, check=False).returncode != 0:
        raise RuntimeError(f"no branch {branch}: run the demo first so the agent has committed its fixes")
    wt = cfg.worktree
    git(["worktree", "remove", "--force", str(wt)], src, check=False)
    if wt.exists():
        shutil.rmtree(wt, ignore_errors=True)
    git(["worktree", "prune"], src, check=False)
    git(["worktree", "add", str(wt), branch], src)
    return git(["rev-parse", "--short", "HEAD"], wt).stdout.strip()


def add_challenger(cfg: Config, person: Person, ticket: str, log=print) -> str:
    """Create the person through the live site exactly like the demo customers, and register their ticket."""
    PEOPLE[person.key] = person
    TICKETS[person.key] = ticket
    world = load_world(cfg)
    with Shop(cfg) as shop:
        log(f"challenge: {person.full_name} signs up and checks out over HTTP")
        c = Customer(shop.url, person)
        c.register()
        number = c.buy(world["product_id"]).number
        staff = Staff(shop.url, cfg.app.staff_email, STAFF_PASSWORD)
        staff.login()
        if person.staff_note:
            log(f"challenge: staff add the note to order {number}")
            staff.add_note(number, person.staff_note)
        log("challenge: staff download a fresh orders CSV to the shared exports folder")
        (cfg.stores_path / "exports" / f"orders-{date.today().isoformat()}-challenge.csv").write_bytes(
            staff.download_orders_csv()
        )
    return number
