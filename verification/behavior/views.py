"""Read-only semantic projections. Mentions do not imply runtime access."""

import json
import re


def objects(node):
    if isinstance(node, dict):
        yield node
        for value in node.values():
            yield from objects(value)
    if isinstance(node, list):
        for value in node:
            yield from objects(value)


def context(program, out):
    result = {}
    for f in program["functions"]:
        nodes = list(objects(f))

        def values(kind, key, nodes=nodes):
            return sorted({n[key] for n in nodes if n.get("kind") == kind})

        result[f["id"]] = {
            "name": f["name"],
            "actions": f["actions"],
            "calls": values("Call", "function"),
            "references": values("Reference", "function"),
            "native": values("NativeOp", "binding"),
            "callbacks": sum(n.get("kind") == "Invoke" for n in nodes),
            "permission_mentions": sorted(
                {
                    n["case"]
                    for n in nodes
                    if n.get("kind") == "Variant"
                    and n["variant"] == "lobo.permissions.Permission"
                }
            ),
        }
    for file, keys in [
        ("dependencies", ["calls", "references", "native"]),
        ("permissions", ["permission_mentions"]),
        ("actions", ["actions"]),
    ]:
        lines = ["flowchart LR"]
        ids = {}

        def node(kind, label, ids=ids, lines=lines):
            key = (kind, label)
            if key not in ids:
                ids[key] = "N" + str(len(ids))
                safe = re.sub(r"[^a-zA-Z0-9_.:-]", "_", label)
                lines.append(f'    {ids[key]}["{safe}"]')
            return ids[key]

        for ident, row in result.items():
            source = node("fn", ident)
            for kind in keys:
                for label in row[kind]:
                    target = node(
                        "fn" if kind in ("calls", "references") else kind, label
                    )
                    lines.append(f"    {source} -->|{kind}| {target}")
        (out / (file + ".mmd")).write_text("\n".join(lines) + "\n")
    return result


def explorer(m, out, template):
    image = ""
    if (out / "states.svg").exists():
        for view in ("states", "portrait"):
            svg = (out / (view + ".svg")).read_text()
            fragment = svg[svg.index("<svg") :].replace('id="', f'id="{view}-')
            image += f'<div class="{view}">{fragment}</div>'
    graph = json.dumps(m.graph(), ensure_ascii=True).replace("<", r"\u003c")
    html = (
        template.read_text()
        .replace("<!--DIAGRAM-->", image)
        .replace("/*GRAPH*/", graph)
    )
    (out / "explorer.html").write_text(html)


def evidence(report, out):
    rows = [
        "flowchart LR",
        f'    B["{report["base"][:12]}"] --> S["{report["status"]}"]',
    ]
    for key in ["lean", "tlc"]:
        if key in report:
            name = "Lean" if key == "lean" else "TLC"
            rows.append(f'    S --> {key}["{name} · {report[key]}"]')
    for backend, count in report.get("native", {}).items():
        rows.append(f'    S --> {backend}["Native {backend} · {count} observations"]')
    (out / "verification.mmd").write_text("\n".join(rows) + "\n")
