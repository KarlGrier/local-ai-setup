#!/usr/bin/env python3
"""submit.py PACK NOTES - Karl 11-11: queue ONE local deep-research job (deep mode, local Qwen through the research
runner; no cloud key anywhere) exactly as Jan's research_start does (research-mcp.py t_start), with the profile pack and
NOTES attached. Prints the runner's queue message (the job id). Writes nothing else."""
import importlib.util, sys
from pathlib import Path
MCP = Path.home() / "ai/deep-research/tools/research-mcp.py"
Q = ("Find new, untried, lossless ideas to make this Strata setup faster, that would also carry over to Qwen4 Flash.")
sys.path.insert(0, str(MCP.parent))
spec = importlib.util.spec_from_file_location("research_mcp", MCP)
m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)   # main() runs only under __main__
files = [str(Path(a).resolve()) for a in sys.argv[1:3]]
for f in files:
    assert Path(f).is_file(), f
print(m.t_start({"question": Q, "files": files, "time_budget_minutes": 180}))
