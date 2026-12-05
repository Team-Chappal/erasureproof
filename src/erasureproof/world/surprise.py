"""A store nobody declared: a warehouse partner's export dropped into the inbound folder at demo time.

Different schema, different spellings. The agent has no code for it; discovery must find it.
"""

import json

from erasureproof.config import Config


def drop_surprise(cfg: Config) -> str:
    data = {
        "exported_by": "northwest-fulfilment",
        "consignments": [
            {
                "ref": "WH-88213",
                "consignee": "A. Murphy",
                "contact": "alice dot murphy at example dot test",
                "deliver_to": "Flat 4, 12 Rosewood Ln, Manchester M14 5TQ",
                "tel": "+44 161 496 0123",
            },
            {
                "ref": "WH-88214",
                "consignee": "D. Okafor",
                "contact": "dave.okafor@example.test",
                "deliver_to": "9 Elm Grove, York YO1 7HH",
                "tel": "+44 191 498 0654",
            },
        ],
    }
    p = cfg.path(cfg.discovery["inbound"]) / "warehouse_export.json"
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(data, indent=2), encoding="utf-8")
    return str(p)
