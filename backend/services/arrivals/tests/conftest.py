import sys
from pathlib import Path

# The workspace runs pytest in importlib mode, which leaves test helpers off the path.
sys.path.insert(0, str(Path(__file__).parent))
