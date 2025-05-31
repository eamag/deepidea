import json
from pathlib import Path
from datetime import datetime
import argparse
import subprocess
import sys
from document_hash import calculate_document_hash

DEFAULT_IMAGE_URI = "https://arweave.net/eR4wgSnWusIG-xF2BZzsiOwVehQsvfCT8VAUC4NHQ5Y"


def get_solana_address_cli() -> str | None:
    """Attempt to get Solana address using 'solana address' CLI command."""
    try:
        process = subprocess.run(
            ["solana", "address"], capture_output=True, text=True, check=True
        )
        address = process.stdout.strip()
        if address:
            print(f"Successfully fetched Solana address from CLI: {address}")
            return address
        else:
            print("Solana address from CLI is empty.")
            return None
    except FileNotFoundError:
        print(
            "Error: 'solana' CLI tool not found. Make sure it's installed and in your PATH."
        )
        return None
    except subprocess.CalledProcessError as e:
        print(f"Error running 'solana address': {e}")
        print(f"Stdout: {e.stdout}")
        print(f"Stderr: {e.stderr}")
        return None
    except Exception as e:
        print(f"An unexpected error occurred while fetching Solana address: {e}")
        return None


def generate_tra_metadata(
    project_folder_path: str,
    doc_hash: str,
    creator_wallet: str,
    image_uri: str,
    symbol: str = "TRA",
    storage_type: str = "HASH_ONLY",
) -> dict:
    """Generate TRA metadata compliant with Metaplex standards."""

    folder = Path(project_folder_path)

    final_json_path = folder / "final_idea.json"
    project_name_from_json = folder.name
    title_from_json = "Research Idea Title (Not Found)"

    if final_json_path.exists():
        try:
            with open(final_json_path, "r", encoding="utf-8") as f:
                data = json.load(f)
                if "enhanced_research_idea" in data and isinstance(
                    data["enhanced_research_idea"], dict
                ):
                    idea_data_source = data["enhanced_research_idea"]
                elif "research_idea" in data and isinstance(
                    data["research_idea"], dict
                ):
                    idea_data_source = data["research_idea"]
                else:
                    idea_data_source = data

                project_name_from_json = idea_data_source.get(
                    "Name", idea_data_source.get("Project Name", folder.name)
                )[:20]
                title_from_json = idea_data_source.get(
                    "Title", "Research Idea Title (Not Found)"
                )
        except json.JSONDecodeError:
            print(
                f"Warning: Could not decode JSON from {final_json_path}. Using defaults for name/title."
            )
        except Exception as e:
            print(
                f"Warning: Error reading {final_json_path}: {e}. Using defaults for name/title."
            )
    else:
        print(f"Warning: {final_json_path} not found. Using defaults for name/title.")

    metadata = {
        "name": f"TRA: {project_name_from_json}",
        "symbol": symbol,
        "description": f"An early-stage research idea: {title_from_json}. This TRA serves as a timestamped record on Solana. Document hash (SHA-256 of .md): {doc_hash[:12]}...",
        "seller_fee_basis_points": 500,
        "uri": image_uri,
        "external_url": ""
        if storage_type == "HASH_ONLY"
        else "TBD",
        "attributes": [
            {"trait_type": "Document Hash (SHA-256)", "value": doc_hash},
            {"trait_type": "Storage Solution", "value": storage_type},
            {
                "trait_type": "Storage Pointer",
                "value": "N/A" if storage_type == "HASH_ONLY" else "TBD",
            },
            {"trait_type": "Project Name", "value": project_name_from_json},
            {"trait_type": "Generation Date", "value": datetime.now().isoformat()},
            {"trait_type": "Original Idea Title", "value": title_from_json},
        ],
        "properties": {
            "files": [
                {
                    "uri": image_uri,
                    "type": "image/png",
                }
            ],
            "category": "science",
            "creators": [
                {
                    "address": creator_wallet,
                    "verified": True,
                    "share": 100,
                }
            ],
        },
    }

    return metadata


def save_metadata_to_file(metadata: dict, output_filepath: str):
    """Save metadata dictionary to a JSON file."""
    try:
        output_path = Path(output_filepath)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        with open(output_path, "w", encoding="utf-8") as f:
            json.dump(metadata, f, indent=2)
        print(f"TRA metadata successfully saved to: {output_path}")
    except Exception as e:
        print(f"Error saving metadata to {output_filepath}: {e}")
        sys.exit(1)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Generate Metaplex-compliant TRA metadata JSON. Calculates final_idea.md hash internally."
    )
    parser.add_argument(
        "--project_folder",
        type=str,
        default="/home/eamag/deepidea/projects/tnik_aging/",
        help="Path to the project folder. Defaults to TNIK aging project.",
    )
    parser.add_argument(
        "--output_file",
        type=str,
        default="tra_metadata.json",
        help="Full path for the output metadata JSON file. Defaults to TNIK aging TRA workspace.",
    )
    parser.add_argument(
        "--creator_wallet",
        type=str,
        default=None,
        help="Solana creator wallet address. If not provided, attempts to fetch via 'solana address'.",
    )
    parser.add_argument(
        "--image_uri",
        type=str,
        default=DEFAULT_IMAGE_URI,
        help=f"URI for the NFT image. Defaults to: {DEFAULT_IMAGE_URI}",
    )
    parser.add_argument(
        "--symbol", type=str, default="TRA", help="NFT symbol (default: TRA)."
    )
    parser.add_argument(
        "--storage_type",
        type=str,
        default="HASH_ONLY",
        choices=["HASH_ONLY", "IPFS", "ARWEAVE"],
        help="Storage type (default: HASH_ONLY).",
    )

    args = parser.parse_args()

    final_md_path = Path(args.project_folder) / "final_idea.md"
    print(f"Calculating SHA-256 hash for {final_md_path}...")
    if not final_md_path.exists():
        print(f"Error: {final_md_path} not found for hash calculation.")
        sys.exit(1)
    try:
        doc_hash_value = calculate_document_hash(str(final_md_path))
    except Exception as e:
        print(f"Error calculating document hash using imported function: {e}")
        sys.exit(1)
    print(f"Calculated MD Hash: {doc_hash_value}")

    creator_address = args.creator_wallet
    if not creator_address:
        print(
            "Creator wallet not provided via argument, attempting to fetch from 'solana address'..."
        )
        creator_address = get_solana_address_cli()
        if not creator_address:
            print(
                "Error: Creator wallet address could not be determined. Please provide it using --creator_wallet or ensure 'solana address' works."
            )
            sys.exit(1)

    print(f"Using creator wallet address: {creator_address}")

    generated_metadata = generate_tra_metadata(
        project_folder_path=args.project_folder,
        doc_hash=doc_hash_value,
        creator_wallet=creator_address,
        image_uri=args.image_uri,
        symbol=args.symbol,
        storage_type=args.storage_type,
    )

    save_metadata_to_file(generated_metadata, args.output_file)
