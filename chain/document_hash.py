#!/usr/bin/env python3

import hashlib
from pathlib import Path

def calculate_document_hash(file_path: str) -> str:
    """Calculate SHA-256 hash of a document."""
    path = Path(file_path)
    content = path.read_text(encoding='utf-8')
    return hashlib.sha256(content.encode('utf-8')).hexdigest()

def hash_research_outputs(project_folder: str) -> dict:
    """Hash final_idea.md and final_idea.json from a project."""
    folder = Path(project_folder)
    
    results = {}
    
    final_md = folder / 'final_idea.md'
    if final_md.exists():
        results['final_idea_md_hash'] = calculate_document_hash(final_md)
    
    final_json = folder / 'final_idea.json'  
    if final_json.exists():
        results['final_idea_json_hash'] = calculate_document_hash(final_json)
    
    return results

if __name__ == "__main__":
    import sys
    if len(sys.argv) > 1:
        project_path = sys.argv[1]
        hashes = hash_research_outputs(project_path)
        for file_type, hash_value in hashes.items():
            print(f"{file_type}: {hash_value}") 