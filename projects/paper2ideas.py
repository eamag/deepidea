import httpx
from litellm import completion
import os
import base64
import argparse
import time
import random
from pathlib import Path
from dotenv import load_dotenv
from prompts import get_available_prompts, get_prompt_config, list_prompt_info, get_expansion_prompt
from config import load_project_config, get_project_folder, get_project_pdfs_folder, ProjectConfig

# Load environment variables from .env file
load_dotenv()

def retry_with_backoff(func, max_retries=5, base_delay=1, max_delay=300, backoff_factor=2):
    """
    Retry a function with exponential backoff for rate limit errors.
    
    Args:
        func: Function to retry
        max_retries: Maximum number of retry attempts
        base_delay: Initial delay in seconds
        max_delay: Maximum delay in seconds
        backoff_factor: Multiplier for exponential backoff
    
    Returns:
        Result of the function call
    
    Raises:
        The last exception if all retries are exhausted
    """
    for attempt in range(max_retries + 1):
        try:
            return func()
        except Exception as e:
            # Check if it's a rate limit error
            is_rate_limit_error = (
                # Check for litellm.RateLimitError
                type(e).__name__ == 'RateLimitError' or
                # Check for HTTP 429 status code
                (hasattr(e, 'status_code') and e.status_code == 429) or
                # Check for rate limit keywords in error message
                any(keyword in str(e).lower() for keyword in [
                    'rate_limit_error',
                    'rate limit',
                    'too many requests',
                    'exceed the rate limit',
                    'requests per minute'
                ])
            )
            
            if not is_rate_limit_error or attempt == max_retries:
                # If it's not a rate limit error or we've exhausted retries, re-raise
                raise e
            
            # Calculate delay with exponential backoff and jitter
            delay = min(base_delay * (backoff_factor ** attempt), max_delay)
            jitter = random.uniform(0.1, 0.3) * delay  # Add 10-30% jitter
            total_delay = delay + jitter
            
            print(f"⏳ Rate limit hit. Retrying in {total_delay:.1f} seconds (attempt {attempt + 1}/{max_retries})...")
            time.sleep(total_delay)
    
    # This should never be reached, but just in case
    raise Exception("Unexpected error in retry logic")

# https://x.com/saprmarks/status/1908694837743730911
# List of PDF URLs to process
# PDF_URLS = [
#     # "https://openreview.net/pdf?id=2HyKWpAB4i",
#     # "https://arxiv.org/pdf/2403.19647",
#     # "https://arxiv.org/pdf/2404.14394",
#     # "https://arxiv.org/pdf/2406.04341"
# ]
# IDEA_DIRECTIONS = """Given training data where a spurious correlation is present, can you discover what the spurious correlation is and train on the data without learning it.
# """

PROJECT_NAME = "tnik_aging"
PDF_FILENAMES = [
    "main.pdf"
]

def download_pdf_to_folder(url: str, folder: Path) -> Path:
    """Download PDF from URL and save to local folder (skip if already exists)"""
    # Extract paper ID from URL (last part after last slash or equals sign)
    if '=' in url:
        paper_id = url.split('=')[-1]
    else:
        paper_id = url.split('/')[-1]
    
    # Remove .pdf extension if present and add it back
    if paper_id.endswith('.pdf'):
        paper_id = paper_id[:-4]
    
    filename = f"{paper_id}.pdf"
    file_path = folder / filename
    
    # Check if file already exists
    if file_path.exists():
        print(f"✓ File already exists: {filename}")
        return file_path
    
    print(f"Downloading PDF from: {url}")
    
    # Add headers to make the request appear like a legitimate browser
    headers = {
        'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
        'Accept': 'application/pdf,text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,image/apng,*/*;q=0.8',
        'Accept-Language': 'en-US,en;q=0.9',
        'Accept-Encoding': 'gzip, deflate, br',
        'DNT': '1',
        'Connection': 'keep-alive',
        'Upgrade-Insecure-Requests': '1',
        'Sec-Fetch-Dest': 'document',
        'Sec-Fetch-Mode': 'navigate',
        'Sec-Fetch-Site': 'none',
        'Sec-Ch-Ua': '"Not_A Brand";v="8", "Chromium";v="120", "Google Chrome";v="120"',
        'Sec-Ch-Ua-Mobile': '?0',
        'Sec-Ch-Ua-Platform': '"macOS"'
    }
    
    # Retry logic for handling timeouts and temporary failures
    max_retries = 3
    response = None
    for attempt in range(max_retries):
        try:
            # Use httpx with better configuration
            with httpx.Client(
                timeout=httpx.Timeout(120.0),  # 2 minute timeout
                verify=False,  # Disable SSL verification for problematic academic sites
                http2=True,  # Enable HTTP/2 for better performance
                follow_redirects=True,  # Follow redirects automatically
                headers=headers
            ) as client:
                response = client.get(url)
                response.raise_for_status()
            break  # Move break outside the with block
        except httpx.TimeoutException as e:
            if attempt < max_retries - 1:
                wait_time = (attempt + 1) * 10  # 10, 20, 30 seconds
                print(f"⏳ Download timed out. Retrying in {wait_time} seconds... (attempt {attempt + 1}/{max_retries})")
                time.sleep(wait_time)
                continue
            else:
                print(f"✗ Download failed after {max_retries} attempts due to timeout")
                raise e
        except httpx.HTTPStatusError as e:
            if e.response.status_code == 403:
                print(f"⚠️  403 Forbidden error - publisher may be blocking automated requests")
                if attempt < max_retries - 1:
                    wait_time = (attempt + 1) * 15  # Longer wait for 403 errors
                    print(f"⏳ Retrying in {wait_time} seconds... (attempt {attempt + 1}/{max_retries})")
                    time.sleep(wait_time)
                    continue
            elif attempt < max_retries - 1:
                wait_time = (attempt + 1) * 5
                print(f"⏳ HTTP {e.response.status_code} error. Retrying in {wait_time} seconds... (attempt {attempt + 1}/{max_retries})")
                time.sleep(wait_time)
                continue
            else:
                print(f"✗ Download failed after {max_retries} attempts with HTTP {e.response.status_code}")
                raise e
        except httpx.RequestError as e:
            if attempt < max_retries - 1:
                wait_time = (attempt + 1) * 5  # 5, 10, 15 seconds
                print(f"⏳ Download failed. Retrying in {wait_time} seconds... (attempt {attempt + 1}/{max_retries})")
                print(f"   Error: {str(e)}")
                time.sleep(wait_time)
                continue
            else:
                print(f"✗ Download failed after {max_retries} attempts")
                raise e
    
    # Save to local folder
    with open(file_path, 'wb') as f:
        f.write(response.content)
    
    print(f"✓ Downloaded {filename}")
    return file_path

def encode_pdf_to_base64(file_path: Path) -> str:
    """Encode PDF file to base64 for Anthropic"""
    print(f"Encoding {file_path.name} to base64...")
    
    with open(file_path, 'rb') as f:
        file_data = f.read()
    
    encoded_file = base64.b64encode(file_data).decode('utf-8')
    print(f"✓ Encoded {file_path.name}")
    return encoded_file

def build_content_with_documents(encoded_files: list) -> list:
    """Helper function to build content array with cached documents"""
    content = []
    
    # Add all files to the content with caching
    for encoded_file, filename in encoded_files:
        content.append({
            "type": "document",
            "source": {
                "type": "base64",
                "media_type": "application/pdf",
                "data": encoded_file
            },
            "title": filename,
            "cache_control": {"type": "ephemeral"}  # Cache each document
        })
    
    return content

def analyze_all_pdfs_with_llm(encoded_files: list, prompt_config: dict, project_config: ProjectConfig) -> str:
    """Analyze all PDF files in a single LLM call using Anthropic Claude"""
    print(f"Analyzing {len(encoded_files)} PDFs with Claude using {prompt_config['name']}...")
    
    # Build content array with cached documents
    content = build_content_with_documents(encoded_files)

    content.append({
        "type": "text",
        "text": prompt_config['initial_prompt'],
    })

    # Add idea directions if provided in project config
    if project_config.idea_directions:
        content.append({
            "type": "text",
            "text": project_config.idea_directions,
        })
    
    def make_completion_call():
        return completion(
            model="anthropic/claude-sonnet-4-20250514",
            messages=[
                {
                    "role": "user",
                    "content": content
                },
            ],
        )
    
    completion_response = retry_with_backoff(make_completion_call)
    return completion_response.choices[0].message.content

def process_and_rank_ideas(initial_results: str, encoded_files: list, prompt_config: dict) -> str:
    """Process initial results to remove duplicates, expand ideas, and rank them"""
    print("Processing and ranking ideas...")
    
    # Build content array reusing cached documents
    content = build_content_with_documents(encoded_files)
    
    # Add expansion prompt
    content.append({
        "type": "text", 
        "text": get_expansion_prompt(),
        # "cache_control": {"type": "ephemeral"}  # Cache the prompt for reuse

    })
    
    # Add initial results
    content.append({
        "type": "text",
        "text": initial_results
    })
    
    def make_completion_call():
        return completion(
            model="anthropic/claude-sonnet-4-20250514",
            messages=[
                {
                    "role": "user",
                    "content": content
                },
            ],
        )
    
    completion_response = retry_with_backoff(make_completion_call)
    return completion_response.choices[0].message.content

def write_results_to_markdown(analysis: str, output_file: Path):
    """Write analysis results to a markdown file"""
    print(f"Writing results to {output_file}...")
    
    # Ensure the output directory exists
    output_file.parent.mkdir(parents=True, exist_ok=True)
    
    with open(output_file, 'w', encoding='utf-8') as f:
        f.write("## Analysis\n\n")
        f.write(analysis)
        f.write("\n")
    
    print(f"Results successfully written to {output_file}")

def get_project_output_files(project_folder: Path, prompt_config: dict) -> dict:
    """Get output file paths for the project"""
    return {
        'initial': project_folder / prompt_config['output_files']['initial'],
        'ranked': project_folder / prompt_config['output_files']['ranked']
    }

def parse_arguments():
    """Parse command line arguments"""
    parser = argparse.ArgumentParser(description="Generate research ideas from PDFs using different prompting strategies")
    parser.add_argument(
        "--config", 
        type=str,
        default="projects/tnik_aging/config.json",
        help="Path to project configuration file (JSON). Default: projects/tnik_aging/config.json"
    )
    parser.add_argument(
        "--prompt-type", 
        choices=get_available_prompts(),
        default="scamper",
        help="Type of prompt to use for idea generation"
    )
    parser.add_argument(
        "--list-prompts",
        action="store_true",
        help="List available prompt types and exit"
    )
    return parser.parse_args()

def process_project_with_prompt(config_path: str, prompt_type: str):
    """Core function to process a project with a specific prompt type"""
    # Load project configuration
    project_config = load_project_config(config_path)
    print(f"Loaded project: {project_config.name}")
    if project_config.description:
        print(f"Description: {project_config.description}")
    
    # Get prompt configuration
    prompt_config = get_prompt_config(prompt_type)
    print(f"Using prompt type: {prompt_config['name']}")
    print(f"Description: {prompt_config['description']}")
    
    # Check for required environment variable
    if not os.getenv("ANTHROPIC_API_KEY"):
        raise ValueError("ANTHROPIC_API_KEY environment variable is required")
    
    # Set up project folders
    project_folder = get_project_folder(project_config.name)
    pdfs_folder = get_project_pdfs_folder(project_config.name)
    
    print(f"Project folder: {project_folder}")
    print(f"PDFs folder: {pdfs_folder}")
    
    downloaded_files = []
    encoded_files = []
    
    # Download PDFs from URLs
    if project_config.pdf_urls:
        print(f"=== Downloading {len(project_config.pdf_urls)} PDFs from URLs ===")
        for url in project_config.pdf_urls:
            try:
                file_path = download_pdf_to_folder(url, pdfs_folder)
                downloaded_files.append(file_path)
            except Exception as e:
                print(f"✗ Error downloading {url}: {str(e)}")
    
    # Process local PDF files
    if project_config.pdf_files:
        print(f"=== Processing {len(project_config.pdf_files)} local PDF files ===")
        for filename in project_config.pdf_files:
            file_path = pdfs_folder / filename
            if file_path.exists():
                print(f"✓ Found local file: {filename}")
                downloaded_files.append(file_path)
            else:
                print(f"✗ Local file not found: {filename} (expected at {file_path})")
    
    if not downloaded_files:
        raise ValueError("No PDFs were found or successfully downloaded.")
    
    # Encode all PDFs to base64
    print(f"\n=== Encoding {len(downloaded_files)} PDFs ===")
    for file_path in downloaded_files:
        try:
            encoded_file = encode_pdf_to_base64(file_path)
            encoded_files.append((encoded_file, file_path.name))
        except Exception as e:
            print(f"✗ Error encoding {file_path.name}: {str(e)}")
    
    if not encoded_files:
        raise ValueError("No PDFs were successfully encoded.")
    
    # Get output file paths for this project
    output_files = get_project_output_files(project_folder, prompt_config)
    
    # Step 1: Initial analysis
    if output_files['initial'].exists():
        print(f"\n=== Step 1: Loading existing {prompt_config['name']} results ===")
        with open(output_files['initial'], 'r', encoding='utf-8') as f:
            content = f.read()
            # Extract analysis content (skip the "## Analysis" header)
            initial_results = content.split("## Analysis\n\n", 1)[1] if "## Analysis\n\n" in content else content
        print(f"✓ Loaded existing {prompt_config['name']} results")
    else:
        print(f"\n=== Step 1: Analyzing all {len(encoded_files)} PDFs with Claude ===")
        initial_results = analyze_all_pdfs_with_llm(encoded_files, prompt_config, project_config)
        
        # Write initial results
        write_results_to_markdown(initial_results, output_files['initial'])
        print(f"✓ Initial {prompt_config['name']} analysis complete")
    
    # Step 2: Process and rank ideas
    if output_files['ranked'].exists():
        print(f"\n=== Step 2: Ranked results already exist ===")
        print(f"✓ All processing complete! Check '{output_files['ranked']}' for final results.")
    else:
        print(f"\n=== Step 2: Processing and ranking ideas ===")
        ranked_ideas = process_and_rank_ideas(initial_results, encoded_files, prompt_config)
        
        # Write final ranked results
        write_results_to_markdown(ranked_ideas, output_files['ranked'])
        print(f"\n🎉 Processing complete! Check '{output_files['ranked']}' for final results.")

def run_prompt_analysis(config_path: str, prompt_type: str):
    """Run prompt analysis programmatically without command line arguments"""
    try:
        process_project_with_prompt(config_path, prompt_type)
    except (FileNotFoundError, ValueError) as e:
        print(f"Error: {e}")
    except Exception as e:
        print(f"✗ Error during processing: {str(e)}")

def main():
    """Main function to process all PDFs"""
    # Parse command line arguments
    args = parse_arguments()
    
    # List prompts if requested
    if args.list_prompts:
        print("Available prompt types:")
        print(list_prompt_info())
        return
    
    try:
        process_project_with_prompt(args.config, args.prompt_type)
    except (FileNotFoundError, ValueError) as e:
        print(f"Error: {e}")
    except Exception as e:
        print(f"✗ Error during processing: {str(e)}")

if __name__ == "__main__":
    main()