"""Run the generator-level skim for each rule on the same twelve input events."""

import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

from check_functional_event_filter import EXPECTED


def main():
    tests = Path(__file__).resolve().parent
    options = tests.parent / "options" / "functionalEventFilter.py"
    with TemporaryDirectory(prefix="k4gen-filter-") as work:
        input_path = Path(work) / "input.root"
        subprocess.run([sys.executable, tests / "make_filter_fixture.py", input_path], check=True)

        env = dict(os.environ, FCC_FILTER_INPUT=str(input_path), FCC_FILTER_COLLECTION="MCParticles")
        env.pop("FCC_FILTER_DELPHES_CARD", None)
        env.pop("FCC_FILTER_DELPHES_OUTPUT_SETTINGS", None)
        for rule in EXPECTED:
            output_path = Path(work) / f"{rule}.root"
            log_path = Path(work) / f"{rule}.log"
            env.update(FCC_FILTER_OUTPUT=str(output_path), FCC_FILTER_RULE=rule)
            try:
                with log_path.open("w") as log:
                    subprocess.run(["k4run", options, "-n", "12"], env=env, cwd=work, stdout=log,
                                   stderr=subprocess.STDOUT, check=True)
                subprocess.run([sys.executable, tests / "check_functional_event_filter.py",
                                input_path, output_path, rule, "--log", log_path], check=True)
            except subprocess.CalledProcessError:
                print(log_path.read_text(errors="replace"), file=sys.stderr)
                raise

        # Exercise the compiled component's validation, independently of the steering presets.
        env["FCC_FILTER_RULE"] = "stable_muon"
        for override, diagnostic in (
            ("Mode=Unknown", "Invalid Mode"),
            ("MinPt=-1.0", "MinPt must be finite and non-negative"),
            ("AbsPdgId=0", "AbsPdgId must be positive"),
        ):
            env["FCC_FILTER_OUTPUT"] = str(Path(work) / f"bad-{override}.root")
            result = subprocess.run(["k4run", options, "-n", "1", f"--FCCSelection.{override}"],
                                    env=env, cwd=work, stdout=subprocess.PIPE,
                                    stderr=subprocess.STDOUT, text=True)
            if result.returncode <= 0 or diagnostic not in result.stdout:
                raise RuntimeError(f"Expected initialization failure for {override}.\n{result.stdout}")
            print(f"PASS rejected invalid {override}")


if __name__ == "__main__":
    main()
