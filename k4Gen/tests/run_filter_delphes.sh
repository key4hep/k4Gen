#!/usr/bin/env bash
# Run in the k4Gen build environment with k4SimDelphes available.
set -euo pipefail

tests=$(cd "$(dirname "$0")" && pwd)
options="$tests/../options"
export FCC_FILTER_DELPHES_CARD=${FCC_FILTER_DELPHES_CARD:-${DELPHES_DIR:-}/cards/delphes_card_IDEA.tcl}
export FCC_FILTER_DELPHES_OUTPUT_SETTINGS=${FCC_FILTER_DELPHES_OUTPUT_SETTINGS:-${K4SIMDELPHES:-}/edm4hep_output_config.tcl}
for path in "$FCC_FILTER_DELPHES_CARD" "$FCC_FILTER_DELPHES_OUTPUT_SETTINGS"; do
    if [[ ! -r "$path" ]]; then
        echo "Cannot read $path. Set FCC_FILTER_DELPHES_CARD and FCC_FILTER_DELPHES_OUTPUT_SETTINGS to the card paths." >&2
        exit 1
    fi
done

run_dir=$(mktemp -d "$PWD/filter-delphes.XXXXXX")
echo "GEN and Delphes logs and output: $run_dir"
export FCC_FILTER_GEN_OUTPUT="$run_dir/zgen.root" FCC_FILTER_GEN_EVENTS=100
export FCC_FILTER_INPUT="$FCC_FILTER_GEN_OUTPUT" FCC_FILTER_OUTPUT="$run_dir/zsim.root"
export FCC_FILTER_RULE=stable_muon FCC_FILTER_COLLECTION=MCParticles
sha256sum "$options/generateFilterReference.py" "$options/z_ee_mumu.cmd" \
    "$options/functionalEventFilter.py" "$FCC_FILTER_DELPHES_CARD" \
    "$FCC_FILTER_DELPHES_OUTPUT_SETTINGS" > "$run_dir/configuration.sha256"

if ! k4run "$options/generateFilterReference.py" > "$run_dir/generate.log" 2>&1; then
    tail -n 50 "$run_dir/generate.log" >&2
    exit 1
fi
if ! k4run "$options/functionalEventFilter.py" -n 100 > "$run_dir/delphes.log" 2>&1; then
    tail -n 50 "$run_dir/delphes.log" >&2
    exit 1
fi
python3 "$tests/check_filter_delphes.py" "$FCC_FILTER_INPUT" "$FCC_FILTER_OUTPUT" \
    "$run_dir/delphes.log" --unit-weights --expected-inputs 100 | tee "$run_dir/validation.txt"
