#!/usr/bin/env python3
"""Verify that Delphes ran for each accepted event and produced new reco data."""

import argparse
import re
from math import isfinite
from pathlib import Path

import edm4hep  # Load dictionaries before using podio frames.
from podio.reading import get_reader

from check_functional_event_filter import EXPECTED, check_execution, event_records, passes


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("log", type=Path)
    parser.add_argument("--rule", choices=[name for name in EXPECTED if name != "none"],
                        default="stable_muon")
    parser.add_argument("--collection", default="MCParticles")
    parser.add_argument("--reco-collection", default="ReconstructedParticles")
    parser.add_argument("--max-events", type=int)
    parser.add_argument("--expected-inputs", type=int, help="Require this number of input events.")
    parser.add_argument("--unit-weights", action="store_true",
                        help="Require unit nominal generator weights, as expected for the supplied Pythia card.")
    args = parser.parse_args()
    if args.max_events is not None and args.max_events < 1:
        parser.error("--max-events must be positive.")
    if args.input.resolve() == args.output.resolve():
        parser.error("Use a new output file.")

    generated = event_records(args.input, args.collection, args.max_events)
    if args.expected_inputs is not None and len(generated) != args.expected_inputs:
        raise ValueError(f"Expected {args.expected_inputs} input events, found {len(generated)}.")
    accepted = {key: event for key, event in generated.items() if passes(args.rule, event[2])}
    if not accepted:
        raise ValueError("This reconstruction test requires some accepted events.")
    if args.rule != "all" and len(accepted) == len(generated):
        raise ValueError("Use a sample with both passing and rejected events to test Delphes gating.")
    for key, (weight, variations, _) in generated.items():
        if not isfinite(weight) or (args.unit_weights and weight != 1.0):
            raise ValueError(f"Unexpected nominal generator weight for event {key}: {weight}")
        if args.unit_weights and variations and variations[0] != weight:
            raise ValueError(f"First generator weight for {key} differs from its nominal weight.")

    written = event_records(args.output, args.collection)
    if written != accepted:
        raise ValueError("Filtered generator event IDs, weights, particle records, or relations differ.")
    check_execution(args.log, len(generated), len(accepted))
    lines = re.sub(r"\x1b\[[0-9;]*m", "", args.log.read_text(errors="replace"))
    calls = len(re.findall(r"^\s*FCCDelphes\s+VERBOSE\s+Running delphes simulation\s*$", lines, re.M))
    if calls != len(accepted):
        raise ValueError(f"{calls} Delphes processing calls for {len(accepted)} accepted events.")

    source = get_reader(str(args.input))
    if args.reco_collection in source.get("events")[0].getAvailableCollections():
        raise ValueError(f"{args.reco_collection} was already present in the input.")
    simulation = get_reader(str(args.output))
    n_reconstructed = 0
    for frame in simulation.get("events"):
        reco = frame.get(args.reco_collection)
        value_type = reco.getValueTypeName()
        value_type = str(value_type.data() if hasattr(value_type, "data") else value_type)
        if value_type != "edm4hep::ReconstructedParticle":
            raise ValueError(f"{args.reco_collection} has unexpected type {value_type}.")
        n_reconstructed += len(reco)
    if n_reconstructed == 0:
        raise ValueError("The reconstructed-particle collection is empty in every accepted event.")
    print(f"PASS: {len(generated)} inputs, {len(accepted)} accepted, {calls} Delphes calls, "
          f"{len(written)} output events, {n_reconstructed} reconstructed particles.")


if __name__ == "__main__":
    main()
