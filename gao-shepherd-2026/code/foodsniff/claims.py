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

PAPER = {
    "doi": "10.1126/sciadv.aed3610",
    "title": "Dexterous single sniffs for ethological active olfaction",
    "citation": "Gao et al., Sci. Adv. 12, eaed3610 (2026)",
}
DANDISET = {"identifier": "000463", "archive": "https://dandi.emberarchive.org", "version": "draft"}
REPOSITORY = "https://github.com/brain-bbqs/reproforce"
OUTCOMES = ("reproduced", "qualitatively reproduced", "not reproduced", "not testable")
CONTEXT = {
    "schema": "https://schema.org/",
    "prov": "http://www.w3.org/ns/prov#",
    "dandiasset": "https://api-dandi.emberarchive.org/api/assets/",
    "doi": "https://doi.org/",
    "reproforce": f"{REPOSITORY}/tree/main/shepherd/capsules/",
}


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


def linked_data(*, capsule: str, claims: dict[str, dict], assets: list[dict]) -> dict:
    """The claims as a JSON-LD graph: each claim, the paper it is about, and the run and assets behind it."""
    run = f"reproforce:{capsule}#run"
    graph = [
        {
            "@id": f"doi:{PAPER['doi']}",
            "@type": "schema:ScholarlyArticle",
            "schema:name": PAPER["title"],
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
                    "@id": f"{DANDISET['archive']}/dandiset/{DANDISET['identifier']}/{DANDISET['version']}"
                },
            }
        )
    for key, claim in claims.items():
        node = {
            "@id": f"reproforce:{capsule}#{key}",
            "@type": "schema:Claim",
            "schema:text": claim["statement"],
            "schema:appearance": {"@id": f"doi:{PAPER['doi']}"},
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
    document = {"@context": CONTEXT, "@graph": graph}
    return document


def write_claims(*, out: pathlib.Path, capsule: str, claims: dict[str, dict], assets: list[dict]) -> None:
    for key in claims:
        if not re.fullmatch(r"[a-z0-9-]+", key):
            raise ValueError(f"Claim ID {key!r} must be lowercase letters, digits, and hyphens")
    out.mkdir(parents=True, exist_ok=True)
    document = {"capsule": capsule, "paper": PAPER, "dandiset": DANDISET, "claims": claims}
    (out / "claims.json").write_text(json.dumps(document, indent=2, ensure_ascii=False) + "\n")
    linked = linked_data(capsule=capsule, claims=claims, assets=assets)
    (out / "claims.jsonld").write_text(json.dumps(linked, indent=2, ensure_ascii=False) + "\n")


def grade(*, reproduced: bool, qualitatively: bool) -> str:
    """The outcome of an agreement criterion that has a strict and a qualitative form."""
    if reproduced:
        return "reproduced"
    outcome = "qualitatively reproduced" if qualitatively else "not reproduced"
    return outcome
