"""Render a self-contained comparison using only audited measurements."""

import json

import offline
import trial as t


def render(data):
    rows = []
    for item in data["assignments"]:
        row = {
            k: item.get(k)
            for k in (
                "arm",
                "task",
                "tokens",
                "commands",
                "checks",
                "wall_s",
                "accepted",
                "status",
                "errors",
            )
        }
        row["drafts"] = [
            {k: d.get(k) for k in ("errors", "shown", "sample_passes", "replay")}
            for d in item.get("drafts", [])
        ]
        rows.append(row)
    template = (t.HERE / "view.html.in").read_text()
    return template.replace("@@RESULTS@@", json.dumps(rows).replace("<", r"\u003c"))


if __name__ == "__main__":
    html = render(offline.validate())
    output = t.SNAP / "compare.html"
    if output.exists():
        t.b.require(output.read_text() == html, "view drift")
    else:
        output.write_text(html)
