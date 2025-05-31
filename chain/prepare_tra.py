import sys
from pathlib import Path

# Import our components
from document_hash import hash_research_outputs
from json_to_md import json_to_md
from tra_metadata import save_tra_metadata

def prepare_tra(project_folder: str, storage_type: str = "HASH_ONLY") -> dict:
    """Complete TRA preparation workflow."""
    
    folder = Path(project_folder)
    results = {}
    
    final_json = folder / 'final_idea.json'
    final_md = folder / 'final_idea.md'
    
    if final_json.exists() and not final_md.exists():
        print("Converting JSON to markdown...")
        json_to_md(str(final_json))
    
    print("Calculating document hashes...")
    hashes = hash_research_outputs(project_folder)
    results.update(hashes)
    
    if 'final_idea_md_hash' in hashes:
        print("Generating TRA metadata...")
        doc_hash = hashes['final_idea_md_hash']
        metadata_file = save_tra_metadata(project_folder, doc_hash, storage_type=storage_type)
        results['tra_metadata_file'] = metadata_file
        results['document_hash'] = doc_hash
    
    
    results['storage_type'] = storage_type
    results['project_folder'] = project_folder
    
    return results

if __name__ == "__main__":
    if len(sys.argv) > 1:
        project_path = sys.argv[1]
        storage = sys.argv[2] if len(sys.argv) > 2 else "HASH_ONLY"
        
        print(f"Preparing TRA for project: {project_path}")
        print(f"Storage type: {storage}")
        print("-" * 50)
        
        results = prepare_tra(project_path, storage)
        
        print("\nTRA Preparation Complete!")
        print("-" * 50)
        for key, value in results.items():
            print(f"{key}: {value}")
            
        print("\nNext steps:")
        print("1. Review the generated TRA metadata")
        print("2. Follow instructions in solana_mint_instructions.txt")
        print("3. Your TRA will be timestamped on Solana!")
    else:
        print("Usage: python prepare_tra.py <project_folder> [storage_type]") 