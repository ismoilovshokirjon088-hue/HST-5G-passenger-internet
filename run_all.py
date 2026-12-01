"""One-command entry point: regenerate figures, then validate against the
manuscript.  Steps for Figures 6-7 and sensitivity analysis will be added
once those modules pass their own deep audit."""
import subprocess, sys, os

HERE = os.path.dirname(os.path.abspath(__file__))

STEPS = [
    ["python3", "generate_figures.py"],
    ["python3", "validate.py"],
]

if __name__ == "__main__":
    for step in STEPS:
        print(f"\n$ {' '.join(step)}")
        r = subprocess.run(step, cwd=HERE)
        if r.returncode != 0:
            sys.exit(r.returncode)
