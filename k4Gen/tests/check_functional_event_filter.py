#!/usr/bin/env python3
"""Check filtered event IDs, weights and stored truth against the source file."""

import argparse
import re
from itertools import islice
from math import fsum, hypot, isfinite
from pathlib import Path

import edm4hep  # Load the EDM4hep dictionaries before reading the frames.
from podio.reading import get_reader


EXPECTED = {
    "all": tuple(range(101, 113)),
    "none": (),
    "stable_muon": (102, 103, 106, 108, 109, 110),
    "z_mumu": (106, 107, 112),
    "two_muons": (106, 108, 112),
}
WEIGHTS = dict(zip(range(101, 113),
                   (1.0, 0.5, 2.0, 1.5, 0.25, -1.0, 0.75, 1.25, 1.0, 2.0, 0.5, 1.75)))


def event_records(path, collection, max_events=None):
    reader = get_reader(str(path))
    records = {}
    if "events" not in reader.categories:
        return records
    for frame in islice(reader.get("events"), max_events):
        headers = frame.get("EventHeader")
        if headers.size() != 1:
            raise ValueError(f"{path}: expected one EventHeader, found {headers.size()}")
        header = headers.at(0)
        key = (int(header.getRunNumber()), int(header.getEventNumber()))
        if key in records:
            raise ValueError(f"{path}: duplicate event {key}")
        truth = []
        for particle in frame.get(collection):
            p = particle.getMomentum()
            parents = tuple((int(parent.getObjectID().index), int(parent.getPDG()))
                            for parent in particle.getParents())
            daughters = tuple((int(child.getObjectID().index), int(child.getPDG()))
                              for child in particle.getDaughters())
            truth.append((int(particle.getPDG()), int(particle.getGeneratorStatus()),
                          float(p.x), float(p.y), float(p.z), parents, daughters))
        variations = tuple(float(weight) for weight in header.getWeights())
        records[key] = (float(header.getWeight()), variations, truth)
    return records


def passes(rule, truth):
    if rule in ("stable_muon", "two_muons"):
        threshold, count = (5, 1) if rule == "stable_muon" else (2, 2)
        momenta = (hypot(px, py) for pdg, status, px, py, *_ in truth
                   if abs(pdg) == 13 and status == 1)
        return sum(isfinite(pt) and pt >= threshold for pt in momenta) >= count
    if rule == "z_mumu":
        for pdg, _, _, _, _, _, daughters in truth:
            if abs(pdg) == 23 and {13, -13} <= {child_pdg for _, child_pdg in daughters}:
                return True
        return False
    if rule in ("all", "none"):
        return rule == "all"
    raise ValueError(f"Unknown filter rule {rule!r}")


def describe(label, records):
    weights = [row[0] for row in records.values()]
    print(f"{label}: N={len(weights)}, sumW={fsum(weights):g}, "
          f"sumW2={fsum(w * w for w in weights):g}")


def check_execution(log_path, seen, accepted):
    log = re.sub(r"\x1b\[[0-9;]*m", "", log_path.read_text(errors="replace"))
    filter_counts = re.findall(r"FCC filter counts: seen=(\d+) accepted=(\d+)", log)
    if filter_counts != [(str(seen), str(accepted))]:
        raise ValueError(f"{log_path}: unexpected filter counters {filter_counts}.")
    downstream = re.findall(r"^.*FCCDownstream[^\n]*?Processed (\d+) events\b", log, re.M)
    if downstream != [str(accepted)]:
        raise ValueError(f"{log_path}: expected {accepted} downstream executions, got {downstream}.")
    print(f"Gaudi examined {seen} events, accepted {accepted}, ran downstream {accepted} times.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("rule", choices=EXPECTED)
    parser.add_argument("--sample", action="store_true",
                        help="Validate a real input instead of the hand-labelled fixture.")
    parser.add_argument("--max-events", type=int,
                        help="For a real sample, inspect this many input events (same as Gaudi).")
    parser.add_argument("--collection", default="MCParticles")
    parser.add_argument("--log", type=Path, help="Also verify filter and downstream execution counts.")
    args = parser.parse_args()
    if args.max_events is not None and (not args.sample or args.max_events < 1):
        parser.error("--max-events requires --sample and a positive number.")
    if not args.input.is_file() or not args.output.is_file():
        parser.error("Both the fixture and the output must exist.")
    if args.input.samefile(args.output):
        parser.error("Supply separate input and output files.")

    generated = event_records(args.input, args.collection, args.max_events)
    if not generated:
        raise ValueError("No input events found.")
    accepted = {key: row for key, row in generated.items() if passes(args.rule, row[2])}
    if not args.sample:
        actual_weights = {key: record[0] for key, record in generated.items()}
        if actual_weights != {(42, number): weight for number, weight in WEIGHTS.items()}:
            raise ValueError("The input event IDs or weights differ from the 12-event fixture.")
        expected_ids = {(42, number) for number in EXPECTED[args.rule]}
        if accepted.keys() != expected_ids:
            raise ValueError("The input truth disagrees with the hand-labelled fixture.")
    written = event_records(args.output, args.collection)
    describe("Generated", generated)
    describe("Expected to pass", accepted)
    describe("Written", written)
    if written.keys() != accepted.keys():
        missing = sorted(accepted.keys() - written.keys())
        extra = sorted(written.keys() - accepted.keys())
        raise ValueError(f"Event ID mismatch. Missing {missing}. Unexpected {extra}.")
    for key in accepted:
        if written[key] != accepted[key]:
            raise ValueError(f"Event {key}: weight, particle content, or relations changed.")
    if args.log:
        check_execution(args.log, len(generated), len(accepted))
    print(f"PASS {args.rule}. Written run/event IDs: {sorted(written)}")


if __name__ == "__main__":
    main()
