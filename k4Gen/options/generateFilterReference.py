"""Generate a small, unfiltered Z-pole sample with a fixed Pythia seed."""

import os
from pathlib import Path

from Configurables import EventDataSvc, GenAlg, HepMCToEDMConverter, PythiaInterface
from Gaudi.Configuration import INFO
from k4FWCore import ApplicationMgr, IOSvc

output = Path(os.environ["FCC_FILTER_GEN_OUTPUT"]).resolve()
if output.exists():
    raise FileExistsError(f"Choose a fresh FCC_FILTER_GEN_OUTPUT: {output}")
events = int(os.environ.get("FCC_FILTER_GEN_EVENTS", "100"))
if events < 1:
    raise ValueError("FCC_FILTER_GEN_EVENTS must be positive.")

pythia = PythiaInterface()
pythia.pythiacard = str(Path(__file__).with_name("z_ee_mumu.cmd").resolve())
pythia.doEvtGenDecays = False
gen = GenAlg("Pythia8")
gen.SignalProvider = pythia
gen.hepmc.Path = "hepmc"

convert = HepMCToEDMConverter()
convert.hepmc.Path = "hepmc"
convert.hepmcStatusList = []  # Keep the entire decay graph.
convert.GenParticles.Path = "MCParticles"
try:
    convert.EventHeader.Path = "EventHeader"
    convert.runNumber = 42
except AttributeError as exc:
    raise RuntimeError(
        "This k4Gen lacks the HepMCToEDMConverter EventHeader/runNumber support "
        "needed to preserve the generator weights. Use a stack with these properties "
        "or run the twelve-event fixture on this stack."
    ) from exc

io = IOSvc("IOSvc")
io.Output = str(output)
io.outputCommands = ["keep *"]
ApplicationMgr(
    TopAlg=[gen, convert],
    EvtSel="NONE",
    EvtMax=events,
    ExtSvc=["RndmGenSvc", EventDataSvc("EventDataSvc")],
    OutputLevel=INFO,
)
