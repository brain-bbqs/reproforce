"""Write what a capsule found as claims that a knowledge graph can take in.

A capsule tests one statement of the paper. Its ``derivatives/claims.json`` holds one entry per number or test
behind that statement, in the shape the capsules of the NWB Benchmarks manuscript use (``statement``, ``value``,
``text``, ``test``, ``supported``, ``evidence``), with three additions:

- ``location``, where the paper makes the statement;
- ``reported``, the value the paper gives;
- ``agreement``, the criterion that compares the two and its outcome.

``derivatives/claims.jsonld`` says the same in JSON-LD, with schema.org and PROV-O terms, and links each claim to
the paper, to the capsule run that produced it, and to the Dandiset assets that run read.
"""

import json
import pathlib
import re

from . import project as project_module

OUTCOMES = ("reproduced", "qualitatively reproduced", "not reproduced", "not testable")


def context(project: dict, /) -> dict:
    """The prefixes of the JSON-LD document of a project's capsules."""
    api = project["dandiset"]["archive"].replace("https://", "https://api-")
    prefixes = {
        "schema": "https://schema.org/",
        "prov": "http://www.w3.org/ns/prov#",
        "dandiasset": f"{api}/api/assets/",
        "doi": "https://doi.org/",
        "reproforce": f"{project['repository']}/tree/main/{project['name']}/capsules/",
    }
    return prefixes


def within(*, value: float, reported: float, tolerance: float) -> bool:
    """Whether a reproduced value lies within an absolute tolerance of the reported one."""
    agrees = abs(value - reported) <= tolerance
    return bool(agrees)


def number_claim(
    *,
    statement: str,
    location: str,
    value: float | int,
    text: str,
    unit: str | None,
    reported: dict,
    criterion: str,
    outcome: str,
    evidence: str,
    detail: dict | None = None,
) -> dict:
    """A number the paper reports, with the number this capsule computed for it."""
    if outcome not in OUTCOMES:
        raise ValueError(f"outcome {outcome!r} is not one of {OUTCOMES}")
    claim = {
        "statement": statement,
        "location": location,
        "value": value,
        "text": text,
        "unit": unit,
        "reported": reported,
        "agreement": {"criterion": criterion, "outcome": outcome},
        "evidence": evidence,
    }
    if detail:
        claim["detail"] = detail
    return claim


def test_claim(
    *,
    statement: str,
    location: str,
    text: str,
    test: dict,
    supported: bool,
    reported: dict,
    criterion: str,
    outcome: str,
    evidence: str,
) -> dict:
    """A qualitative statement of the paper, decided here by ``test``."""
    if outcome not in OUTCOMES:
        raise ValueError(f"outcome {outcome!r} is not one of {OUTCOMES}")
    claim = {
        "statement": statement,
        "location": location,
        "text": text,
        "test": test,
        "supported": bool(supported),
        "reported": reported,
        "agreement": {"criterion": criterion, "outcome": outcome},
        "evidence": evidence,
    }
    return claim


def linked_data(*, capsule: str, claims: dict[str, dict], assets: list[dict], project: dict) -> dict:
    """The claims as a JSON-LD graph: each claim, the paper it is about, and the run and assets behind it."""
    paper, dandiset = project["paper"], project["dandiset"]
    run = f"reproforce:{capsule}#run"
    graph = [
        {
            "@id": f"doi:{paper['doi']}",
            "@type": "schema:ScholarlyArticle",
            "schema:name": paper["title"],
        },
        {
            "@id": run,
            "@type": "prov:Activity",
            "schema:name": f"Run of the capsule {capsule}",
            "prov:used": [{"@id": f"dandiasset:{asset['asset_id']}"} for asset in assets],
        },
    ]
    for asset in assets:
        graph.append(
            {
                "@id": f"dandiasset:{asset['asset_id']}",
                "@type": "schema:DataDownload",
                "schema:name": asset["path"],
                "schema:contentUrl": asset["url"],
                "schema:sha256": asset["sha256"],
                "schema:contentSize": asset["size"],
                "schema:isPartOf": {
                    "@id": f"{dandiset['archive']}/dandiset/{dandiset['identifier']}/{dandiset['version']}"
                },
            }
        )
    for key, claim in claims.items():
        node = {
            "@id": f"reproforce:{capsule}#{key}",
            "@type": "schema:Claim",
            "schema:text": claim["statement"],
            "schema:appearance": {"@id": f"doi:{paper['doi']}"},
            "schema:citation": claim["location"],
            "prov:wasGeneratedBy": {"@id": run},
            "schema:reviewRating": claim["agreement"]["outcome"],
            "schema:reviewBody": claim["agreement"]["criterion"],
            "schema:description": claim["evidence"],
        }
        if "value" in claim:
            node["schema:value"] = claim["value"]
            if claim.get("unit"):
                node["schema:unitText"] = claim["unit"]
        if "supported" in claim:
            node["schema:result"] = "supported" if claim["supported"] else "not supported"
        node["schema:claimReviewed"] = json.dumps(claim["reported"], ensure_ascii=False, sort_keys=True)
        graph.append(node)
    document = {"@context": context(project), "@graph": graph}
    return document


def write_claims(*, out: pathlib.Path, capsule: str, claims: dict[str, dict], assets: list[dict]) -> None:
    for key in claims:
        if not re.fullmatch(r"[a-z0-9-]+", key):
            raise ValueError(f"Claim ID {key!r} must be lowercase letters, digits, and hyphens")
    out.mkdir(parents=True, exist_ok=True)
    project = project_module.read()
    document = {"capsule": capsule, "paper": project["paper"], "dandiset": project["dandiset"], "claims": claims}
    (out / "claims.json").write_text(json.dumps(document, indent=2, ensure_ascii=False) + "\n")
    linked = linked_data(capsule=capsule, claims=claims, assets=assets, project=project)
    (out / "claims.jsonld").write_text(json.dumps(linked, indent=2, ensure_ascii=False) + "\n")


def grade(*, reproduced: bool, qualitatively: bool) -> str:
    """The outcome of an agreement criterion that has a strict and a qualitative form."""
    if reproduced:
        return "reproduced"
    outcome = "qualitatively reproduced" if qualitatively else "not reproduced"
    return outcome


def rounds_to(*, value: float, reported: float | str) -> bool:
    """Whether a value, rounded to the decimals the paper prints, is the number the paper prints."""
    printed = str(reported)
    places = len(printed.partition(".")[2])
    agrees = round(float(value), places) == round(float(printed), places)
    return bool(agrees)


def probability_text(probability: float, /, *, floor: float) -> str:
    """A permutation P value as text, with the smallest value the number of permutations can give."""
    bound = float(f"{floor:.1g}")
    text = f"P < {bound:g}" if probability <= floor else f"P = {probability:.3g}"
    return text
