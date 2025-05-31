import json
from pathlib import Path
from typing import List, Optional, Union
from dataclasses import dataclass

@dataclass
class ProjectConfig:
    """Configuration for a research project"""
    name: str
    pdf_urls: List[str]
    pdf_files: List[str]
    idea_directions: Optional[str] = None
    description: Optional[str] = None

def load_project_config(config_path: Union[str, Path]) -> ProjectConfig:
    """Load project configuration from JSON file"""
    config_path = Path(config_path)
    
    if not config_path.exists():
        raise FileNotFoundError(f"Configuration file not found: {config_path}")
    
    with open(config_path, 'r', encoding='utf-8') as f:
        config_data = json.load(f)
    
    # Validate required fields
    if 'name' not in config_data:
        raise ValueError("Configuration must include 'name' field")
    
    # Set defaults for optional fields
    config_data.setdefault('pdf_urls', [])
    config_data.setdefault('pdf_files', [])
    config_data.setdefault('idea_directions', None)
    config_data.setdefault('description', None)
    
    # Validate that at least one PDF source is provided
    if not config_data['pdf_urls'] and not config_data['pdf_files']:
        raise ValueError("Configuration must include either 'pdf_urls' or 'pdf_files' (or both)")
    
    return ProjectConfig(**config_data)

def get_project_folder(project_name: str, base_dir: Union[str, Path] = "projects") -> Path:
    """Get the project folder path, creating it if it doesn't exist"""
    base_dir = Path(base_dir)
    project_folder = base_dir / project_name
    project_folder.mkdir(parents=True, exist_ok=True)
    return project_folder

def get_project_pdfs_folder(project_name: str, base_dir: Union[str, Path] = "projects") -> Path:
    """Get the project's PDFs folder path, creating it if it doesn't exist"""
    project_folder = get_project_folder(project_name, base_dir)
    pdfs_folder = project_folder / "pdfs"
    pdfs_folder.mkdir(exist_ok=True)
    return pdfs_folder 