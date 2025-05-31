import json
from pathlib import Path

def dict_to_md(data, level=1):
    """Convert dict to markdown recursively."""
    md = ""
    for key, value in data.items():
        md += f"{'#' * level} {key.replace('_', ' ').title()}\n\n"
        
        if isinstance(value, dict):
            md += dict_to_md(value, level + 1)
        elif isinstance(value, list):
            for item in value:
                if isinstance(item, str):
                    md += f"- {item}\n"
                else:
                    md += f"- {item}\n"
            md += "\n"
        else:
            md += f"{value}\n\n"
    
    return md

def json_to_md(json_path: str, output_path: str = None) -> str:
    """Convert JSON to markdown format."""
    json_file = Path(json_path)
    
    if not output_path:
        output_path = json_file.parent / 'final_idea.md'
    
    with open(json_file, 'r') as f:
        data = json.load(f)
    
    md_content = dict_to_md(data)
    
    with open(output_path, 'w') as f:
        f.write(md_content)
    
    return str(output_path)

if __name__ == "__main__":
    import sys
    if len(sys.argv) > 1:
        json_path = sys.argv[1]
        md_path = json_to_md(json_path)
        print(f"Converted to: {md_path}") 