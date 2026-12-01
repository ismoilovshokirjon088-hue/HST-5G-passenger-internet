"""One-command entry point: regenerate every figure/data file, run the
sensitivity analysis, then validate everything against the manuscript."""
import subprocess, sys, os

HERE = os.path.dirname(os.path.abspath(__file__))

STEPS = [
    ["python3", "generate_figures.py"],
    ["python3", "src/sensitivity.py"],
    ["python3", "validate.py"],
]

if __name__ == "__main__":
    for step in STEPS:
        print(f"\n$ {' '.join(step)}")
        r = subprocess.run(step, cwd=HERE)
        if r.returncode != 0:
            sys.exit(r.returncode)
