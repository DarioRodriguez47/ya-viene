import sys
from pathlib import Path

# data/ holds a standalone script, not an installed package.
sys.path.insert(0, str(Path(__file__).parents[1]))
