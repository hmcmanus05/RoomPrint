"""Rebuild the filter design and every report figure from data/raw/.
Run from the project folder:  python3 scripts/make_all.py
Needs Python 3 with numpy, scipy, soundfile and matplotlib.
  1. design_filter.py        target, biquad fit, coefficients (data/filter/), Figs. 5-7, 12-14
  2. make_starter_figures.py measurement figures, Figs. 1, 4, 8-11
  3. analyze_post.py         before/after analysis of the post-filter recordings, Figs. 15-17
Figs. 2 and 3 are block diagrams drawn in TikZ (report/archive/v2_slots/sections/04_approach.tex)."""
import subprocess, sys
from pathlib import Path
here = Path(__file__).resolve().parent
for script in ["design_filter.py", "make_starter_figures.py", "analyze_post.py"]:
    print(f"== {script}", flush=True)
    subprocess.run([sys.executable, str(here/script)], check=True, cwd=here.parent)
print("Done: figures in figures/, filter outputs in data/filter/")
