#!/usr/bin/env python3
import sys
from prompts import get_available_prompts
from paper2ideas import run_prompt_analysis

config_path = sys.argv[1] if len(sys.argv) > 1 else "projects/tnik_aging/config.json"

for prompt_type in get_available_prompts():
    print(f"Running {prompt_type}...")
    run_prompt_analysis(config_path, prompt_type)
    print(f"Completed {prompt_type}") 