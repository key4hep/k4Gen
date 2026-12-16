"""Skim generator-level EDM4hep events with a Gaudi filter.

For example, set FCC_FILTER_INPUT=input.root, FCC_FILTER_OUTPUT=skim.root and
FCC_FILTER_RULE=stable_muon in the environment, then run k4run on this file.
The predicate examines the full MCParticles collection and returns one decision
per event. Place detector algorithms after the filter in the same sequencer
to run them on accepted events. To enable the example Delphes step, set both
FCC_FILTER_DELPHES_CARD and FCC_FILTER_DELPHES_OUTPUT_SETTINGS to the paths of
the detector card and output configuration. Choose a rule explicitly, including
"all" for an unfiltered control run.
"""

import os
from pathlib import Path

from Configurables import EventCounter, EventDataSvc, FCCTruthEventFilter, Gaudi__Sequencer
from Gaudi.Configuration import INFO, VERBOSE
from k4FWCore import ApplicationMgr, IOSvc

# These are property values for the compiled filter. MinPt is inclusive, in GeV.
# DaughterPair requires both signed PDG IDs among one parent's direct daughters,
# irrespective of their momentum or status. Extra daughters are allowed.
RULES = {
    "all": dict(Mode="All"),
    "none": dict(Mode="None"),
    "stable_muon": dict(Mode="Particle", AbsPdgId=13, GeneratorStatus=1, MinPt=5.0),
    "two_muons": dict(Mode="Particle", AbsPdgId=13, GeneratorStatus=1, MinPt=2.0, MinCount=2),
    "z_mumu": dict(Mode="DaughterPair", ParentAbsPdgId=23, AbsPdgId=13),
}

rule_name = os.environ.get("FCC_FILTER_RULE")
if rule_name not in RULES:
    raise ValueError(f"Set FCC_FILTER_RULE explicitly to one of {', '.join(RULES)}. Got {rule_name!r}.")

input_path = Path(os.environ["FCC_FILTER_INPUT"]).resolve()
output_path = Path(os.environ["FCC_FILTER_OUTPUT"]).resolve()
if input_path == output_path:
    raise ValueError("Choose different paths for FCC_FILTER_INPUT and FCC_FILTER_OUTPUT.")
if output_path.exists():
    raise FileExistsError(f"Output already exists: {output_path}. Choose a fresh output path.")

io = IOSvc("IOSvc")
io.Input = [str(input_path)]
io.Output = str(output_path)

collection = os.environ.get("FCC_FILTER_COLLECTION", "MCParticles")
selection = FCCTruthEventFilter(
    "FCCSelection",
    InputCollection=collection,
    **RULES[rule_name],
)
members = [selection]
detector_card = os.environ.get("FCC_FILTER_DELPHES_CARD")
output_settings = os.environ.get("FCC_FILTER_DELPHES_OUTPUT_SETTINGS")
if bool(detector_card) != bool(output_settings):
    raise ValueError("Set both FCC_FILTER_DELPHES_CARD and FCC_FILTER_DELPHES_OUTPUT_SETTINGS.")
if detector_card:
    from Configurables import k4SimDelphesAlg

    sim = k4SimDelphesAlg("FCCDelphes")
    sim.DelphesCard = str(Path(detector_card).resolve(strict=True))
    sim.DelphesOutputSettings = str(Path(output_settings).resolve(strict=True))
    sim.GenParticles.Path = collection
    sim.OutputLevel = VERBOSE
    members.append(sim)
members.append(EventCounter("FCCDownstream", Frequency=0))
gate = Gaudi__Sequencer(
    "FCCAcceptedPath",
    Members=members,
    Sequential=True,
    ModeOR=False,
    ShortCircuit=True,
)

ApplicationMgr(
    TopAlg=[gate],
    EvtSel="NONE",
    EvtMax=-1,
    ExtSvc=[EventDataSvc("EventDataSvc")],
    OutputLevel=INFO,
)
