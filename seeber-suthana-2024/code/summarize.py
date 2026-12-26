"""
Collect the claims of every capsule into one table.

Reads ``capsules/*/derivatives/claims.json`` and ``untested_claims.tsv``, and writes ``claims.tsv``, one row per
claim, and ``claims.md``, the same as a Markdown table with the counts of each outcome. Run it from the repository
root after capsules run:

    PYTHONPATH=seeber-suthana-2024/code python seeber-suthana-2024/code/summarize.py

Taken from ``gao-shepherd-2026/code/summarize.py``. The title of ``claims.md`` comes from ``project.json``.
"""

import collections
import csv
import json

import stamped.project

PROJECT = stamped.project.PROJECT
COLUMNS = ("capsule", "claim", "location", "statement", "reported", "found", "outcome")
ORDER = ("reproduced", "qualitatively reproduced", "not reproduced", "not testable")


def reported_text(reported: dict, /) -> str:
    """What the paper gives for a claim, in a few words."""
    if "text" in reported:
        return str(reported["text"])
    unit = f" {reported['unit']}" if reported.get("unit") else ""
    if "value" in reported:
        spread = next((f" ± {reported[key]}" for key in ("mad", "sd", "spread", "bin") if key in reported), "")
        return f"{reported['value']}{spread}{unit}"
    if "mean" in reported:
        return f"{reported['minimum']} to {reported['maximum']}, mean {reported['mean']}"
    parts = [
        f"{key} {reported[key]}" if str(reported[key]).startswith("<") else f"{key} = {reported[key]}"
        for key in ("W", "D", "r", "beta", "d", "p", "P")
        if key in reported
    ]
    return ", ".join(parts)


def main() -> None:
    project = stamped.project.read()
    rows = []
    for path in sorted((PROJECT / "capsules").glob("*/derivatives/claims.json")):
        document = json.loads(path.read_text())
        for key, claim in document["claims"].items():
            rows.append(
                {
                    "capsule": document["capsule"],
                    "claim": key,
                    "location": claim["location"],
                    "statement": claim["statement"],
                    "reported": reported_text(claim["reported"]),
                    "found": claim["text"],
                    "outcome": claim["agreement"]["outcome"],
                }
            )
    with (PROJECT / "untested_claims.tsv").open(newline="") as file:
        for claim in csv.DictReader(file, delimiter="\t"):
            rows.append(
                {
                    "capsule": "",
                    "claim": claim["claim"],
                    "location": claim["location"],
                    "statement": claim["statement"],
                    "reported": claim["reported"],
                    "found": claim["missing"],
                    "outcome": "not testable",
                }
            )
    with (PROJECT / "claims.tsv").open("w", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=COLUMNS, delimiter="\t", lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)

    counts = collections.Counter(row["outcome"] for row in rows)
    lines = [
        f"# Claims of {project['paper']['citation']} against EMBER Dandiset {project['dandiset']['identifier']}",
        "",
        f"Written by `{project['name']}/code/summarize.py` from the capsules' `derivatives/claims.json` and `untested_claims.tsv`.",
        "Do not edit it by hand.",
        "",
        "| Outcome | Claims |",
        "| --- | --- |",
        *[f"| {outcome} | {counts[outcome]} |" for outcome in ORDER],
        "",
        "| Capsule | Claim | Paper reports | Found here | Outcome |",
        "| --- | --- | --- | --- | --- |",
    ]
    for row in rows:
        capsule = f"[`{row['capsule']}`](capsules/{row['capsule']}/)" if row["capsule"] else "none"
        lines.append(f"| {capsule} | {row['statement']} | {row['reported']} | {row['found']} | {row['outcome']} |")
    (PROJECT / "claims.md").write_text("\n".join(lines) + "\n")
    print(dict(counts))


if __name__ == "__main__":
    main()
