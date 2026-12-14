#!/usr/bin/env python3
"""Write twelve synthetic events that exercise the example filter rules."""

import argparse
from pathlib import Path

import edm4hep
from podio import Frame
from podio.root_io import Writer


# Each particle is (PDG, generator status, px, py); momenta are in GeV.
# Edges are (parent index, daughter index) within the same event.
EVENTS = [
    (101, 1.0, [(22, 1, 8, 0)], []),
    (102, 0.5, [(-13, 1, 6, 0)], []),
    (103, 2.0, [(13, 1, 3, 4)], []),  # exactly at the pT threshold
    (104, 1.5, [(13, 1, 0, 4.5)], []),
    (105, 0.25, [(13, 2, 8, 0)], []),  # high pT but non-stable
    (106, -1.0, [(23, 2, 0, 0), (13, 1, 7, 0), (-13, 1, 2, 0)], [(0, 1), (0, 2)]),
    (107, 0.75, [(23, 2, 0, 0), (13, 2, 8, 0), (-13, 1, 2, 0)], [(0, 1), (0, 2)]),
    (108, 1.25, [(23, 2, 0, 0), (13, 1, 8, 0), (13, 1, 2, 0)], [(0, 1), (0, 2)]),
    # Opposite-sign muons are indirect descendants of the Z.
    (109, 1.0, [(23, 2, 0, 0), (443, 2, 0, 0), (13, 1, 1, 0), (-13, 1, 7, 0)],
     [(0, 1), (1, 2), (1, 3)]),
    # Each Z has only one muon daughter.
    (110, 2.0, [(23, 2, 0, 0), (23, 2, 0, 0), (13, 1, 5.5, 0), (-13, 1, 1, 0)],
     [(0, 2), (1, 3)]),
    (111, 0.5, [], []),
    (112, 1.75, [(23, 2, 0, 0), (-13, 1, 3, 0), (13, 1, 2, 0)], [(0, 1), (0, 2)]),
]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    if args.output.exists():
        parser.error(f"{args.output} already exists. Choose a new fixture path.")

    writer = Writer(str(args.output))
    for event_number, weight, particle_specs, edges in EVENTS:
        headers = edm4hep.EventHeaderCollection()
        header = headers.create()
        header.setRunNumber(42)
        header.setEventNumber(event_number)
        header.setWeight(weight)
        header.addToWeights(2.0 * weight)

        particles = edm4hep.MCParticleCollection()
        handles = []
        for pdg, status, px, py in particle_specs:
            particle = particles.create()
            particle.setPDG(pdg)
            particle.setGeneratorStatus(status)
            particle.setMomentum(edm4hep.Vector3d(px, py, 0))
            handles.append(particle)
        for parent, daughter in edges:
            handles[parent].addToDaughters(handles[daughter])
            handles[daughter].addToParents(handles[parent])

        frame = Frame()
        frame.put(headers, "EventHeader")
        frame.put(particles, "MCParticles")
        writer.write_frame(frame, "events")
    print(f"Wrote {len(EVENTS)} fixture events to {args.output}")


if __name__ == "__main__":
    main()
