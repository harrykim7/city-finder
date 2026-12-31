"""Places to eat, drink, shop and go out within 5 km of the centre, from Overture Maps. build.py joins it with the people living there."""
import json

from common import cities, row, write_tidy
from sources.overture_extra import OUT


def main():
    rows = []
    for c in cities():
        n = dict(json.loads((OUT / "streets" / f"{c['id']}.json").read_text()))
        rows.append(row(c["id"], "places_near", sum(n.values()), 2026, "city", "overture_places",
                        " / ".join(f"{k} {v}" for k, v in sorted(n.items()))))
    write_tidy("lively", rows)


if __name__ == "__main__":
    main()
