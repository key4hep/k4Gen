# k4Gen

Gaudi Components for Generators in the Key4HEP software framework. See the
[FCC Tutorials](https://hep-fcc.github.io/fcc-tutorials/) for documentation on
the usage in FCC / Key4hep.

The pre-compiled components are available in the Key4hep stack on machines with
CVMFS:
```
source /cvmfs/sw.hsf.org/key4hep/setup.sh
```


## Dependencies

* Gaudi
* ROOT
* k4FWCore
* EDM4hep
* Pythia8
* EvtGen
* HepMC3
* HepPDT


## Building

After fetching the repository, do

```
source /cvmfs/sw.hsf.org/key4hep/setup.sh
mkdir build install
cd build
cmake -DCMAKE_INSTALL_PREFIX=install ..
make -j4
make install
cd ..
k4_local_repo  # will update all necessary environment variables
```

## Filtering EDM4hep events before simulation

`FCCTruthEventFilter` reads a complete MCParticle collection and makes one
decision per input event. In the [steering example](k4Gen/options/functionalEventFilter.py),
Delphes follows the filter in a short-circuiting AND sequence. Rejected events
are skipped without generating replacements. The input event limit therefore
does not specify the number of accepted events.

After building and loading the local plugin, use a fresh output path for the skim:

```bash
FCC_FILTER_INPUT=input.root FCC_FILTER_OUTPUT=skim.root FCC_FILTER_RULE=stable_muon \
  k4run k4Gen/options/functionalEventFilter.py
```

The rule name selects a set of Gaudi properties. Choose it explicitly.
Change the values in the steering to adapt the cuts without rebuilding.

* `stable_muon` uses `Mode="Particle"`, `AbsPdgId=13`, `GeneratorStatus=1`,
  `MinPt=5.0` (inclusive, GeV) and `MinCount=1`. Either charge counts.
  `two_muons` selects at least two status-1 muons, each with pT ≥ 2 GeV.
* `z_mumu` uses `Mode="DaughterPair"`, `ParentAbsPdgId=23` and `AbsPdgId=13`.
  One parent must have both +13 and -13 as direct daughters. Additional
  daughters are allowed. Keep the decay graph in the input.
* `all` and `none` are control runs. New kinds of selection require compiled code.

To run Delphes, also set `FCC_FILTER_DELPHES_CARD` and
`FCC_FILTER_DELPHES_OUTPUT_SETTINGS` to the two card paths. The optional
integration test requires k4SimDelphes and is enabled at configure time
with `-DK4GEN_TEST_FILTER_DELPHES=ON`. Run the filter tests with
`ctest --test-dir build -R '^FunctionalEventFilter' --output-on-failure`.
