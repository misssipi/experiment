"""Guarded v1.0 release entrypoint; no model calls."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from scripts.release_benchmark_v1 import main
if __name__=='__main__':main()
