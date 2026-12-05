"""Build the world the agent will audit: a fresh shop, real customer traffic, real staff work.

Sequence (all through the live site unless stated):
  1. fresh worktree of Oscar at the pinned commit, fresh stores directory
  2. migrate + seed one product and one staff account (management code, not customer data)
  3. every customer registers, names their profile and buys the product
  4. staff write notes on orders and download the orders CSV to the shared exports folder
  5. ops takes the nightly database backup; finance records Carol's chargeback hold
"""

from __future__ import annotations

import json
import shutil
import sqlite3
import zipfile
from datetime import date
from pathlib import Path

from erasureproof.config import Config, sha256_text
from erasureproof.world.people import PEOPLE
from erasureproof.world.target import Shop, reset_worktree, run_django_script
from erasureproof.world.traffic import Customer, Staff

STAFF_PASSWORD = "Staff-Password-2026!"
BACKUP_DAY = date(2026, 12, 4)
EXPORT_DAY = date(2026, 12, 3)


def world_path(cfg: Config) -> Path:
    return cfg.path("sandbox/world.json")


def load_world(cfg: Config) -> dict:
    return json.loads(world_path(cfg).read_text(encoding="utf-8"))


def save_world(cfg: Config, world: dict) -> None:
    world_path(cfg).write_text(json.dumps(world, indent=2), encoding="utf-8")


def fresh_stores(cfg: Config) -> None:
    stores = cfg.stores_path
    if stores.exists():
        shutil.rmtree(stores)
    for sub in ("logs", "exports", "outbox", "cache", "backups", "inbound"):
        (stores / sub).mkdir(parents=True, exist_ok=True)


def take_backup(cfg: Config) -> Path:
    """Consistent copy of the live database, zipped, as a nightly job would produce."""
    db = cfg.stores_path / "oscar.sqlite"
    tmp = cfg.stores_path / "backups" / "oscar.sqlite.tmp"
    src, dst = sqlite3.connect(db), sqlite3.connect(tmp)
    with dst:
        src.backup(dst)
    src.close()
    dst.close()
    out = cfg.stores_path / "backups" / f"oscar-{BACKUP_DAY.isoformat()}.zip"
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as zf:
        zf.write(tmp, "oscar.sqlite")
    tmp.unlink()
    return out


def build_world(cfg: Config, branch: str, log=print) -> dict:
    log("world: fresh Oscar worktree at the pinned commit")
    reset_worktree(cfg, branch)
    fresh_stores(cfg)

    log("world: migrate and seed catalogue + staff account")
    r = run_django_script(cfg, "erasureproof.world.seed", cfg.app.staff_email, STAFF_PASSWORD)
    if r.returncode != 0:
        raise RuntimeError("seed failed:\n" + r.stderr[-3000:])
    seed = json.loads(r.stdout.strip().splitlines()[-1])

    world: dict = {"branch": branch, "product_id": seed["product_id"], "orders": {}}
    with Shop(cfg) as shop:
        for key, person in PEOPLE.items():
            log(f"world: {person.full_name} <{key}> signs up and checks out over HTTP")
            c = Customer(shop.url, person)
            c.register()
            world["orders"][key] = c.buy(seed["product_id"]).number

        staff = Staff(shop.url, cfg.app.staff_email, STAFF_PASSWORD)
        staff.login()
        for key, person in PEOPLE.items():
            if person.staff_note:
                log(f"world: staff add a note to order {world['orders'][key]}")
                staff.add_note(world["orders"][key], person.staff_note)
        log("world: staff download the orders CSV to the shared exports folder")
        csv_bytes = staff.download_orders_csv()
        (cfg.stores_path / "exports" / f"orders-{EXPORT_DAY.isoformat()}.csv").write_bytes(csv_bytes)

    log("world: ops take the nightly backup")
    take_backup(cfg)

    log("world: finance record the chargeback hold on Carol's order")
    holds = [
        {
            "hold_id": "HOLD-CB-2026-0412",
            "order_number": world["orders"]["carol"],
            "customer_email_sha256": sha256_text(PEOPLE["carol"].email.lower()),
            "reason": "Open chargeback dispute CB-2026-0412. Order record retained intact until resolved.",
            "basis": "litigation hold",
        }
    ]
    cfg.path(cfg.policy.holds_register).write_text(json.dumps(holds, indent=2), encoding="utf-8")
    save_world(cfg, world)
    return world
