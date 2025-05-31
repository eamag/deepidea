import json
import re
from pathlib import Path
from typing import Dict, List, Optional


def extract_json_from_markdown(content: str) -> Optional[Dict]:
    # First try to find JSON blocks between ```json and ```
    json_pattern = r'```json\s*\n(.*?)\n```'
    matches = re.findall(json_pattern, content, re.DOTALL)
    
    if matches:
        try:
            return json.loads(matches[0])
        except json.JSONDecodeError:
            pass
    
    # If no markdown JSON blocks found, look for JSON directly in text
    # Look for patterns starting with {"idea_1": and find the complete JSON object
    # Try multiple patterns to capture different JSON formats
    patterns = [
        r'(\{\"idea_1\".*?\}\})',  # Original pattern for nested objects
        r'(\{\"idea_1\"[^}]*\}(?:\s*,\s*\"idea_\d+\"[^}]*\})*\})',  # Simple objects
        r'(\{[^{}]*\"idea_1\"[^{}]*\{.*?\}\})',  # More flexible pattern
    ]
    
    for pattern in patterns:
        matches = re.findall(pattern, content, re.DOTALL)
        if matches:
            for match in matches:
                try:
                    return json.loads(match)
                except json.JSONDecodeError:
                    continue
    
    # Try to find any JSON-like structure with idea_ keys
    # Look for the start of JSON and try to find the matching closing brace
    start_pattern = r'\{[^{}]*\"idea_1\"'
    start_match = re.search(start_pattern, content)
    if start_match:
        start_pos = start_match.start()
        # Find the matching closing brace
        brace_count = 0
        end_pos = start_pos
        for i, char in enumerate(content[start_pos:], start_pos):
            if char == '{':
                brace_count += 1
            elif char == '}':
                brace_count -= 1
                if brace_count == 0:
                    end_pos = i + 1
                    break
        
        if end_pos > start_pos:
            json_str = content[start_pos:end_pos]
            try:
                return json.loads(json_str)
            except json.JSONDecodeError:
                pass
    
    # Handle the visual file format with **idea_X**: {
    # Look for pattern like **idea_1**: { and extract individual ideas
    visual_pattern = r'\*\*idea_(\d+)\*\*:\s*\{([^}]*(?:\{[^}]*\}[^}]*)*)\}'
    visual_matches = re.findall(visual_pattern, content, re.DOTALL)
    
    if visual_matches:
        ideas_dict = {}
        for idea_num, idea_content in visual_matches:
            try:
                # Clean up the content and make it valid JSON
                idea_content = idea_content.strip()
                if not idea_content.endswith(','):
                    idea_content += ','
                # Remove trailing comma if it exists
                idea_content = re.sub(r',\s*$', '', idea_content)
                
                # Wrap in braces to make valid JSON
                json_str = '{' + idea_content + '}'
                idea_data = json.loads(json_str)
                ideas_dict[f"idea_{idea_num}"] = idea_data
            except json.JSONDecodeError:
                continue
        
        if ideas_dict:
            return ideas_dict
    
    # Handle the lateral thinking format with {"idea_1": { but with formatting issues
    # Look for the pattern and try to fix common JSON issues
    lateral_pattern = r'\{\"idea_1\".*?\}\}'
    lateral_match = re.search(lateral_pattern, content, re.DOTALL)
    
    if lateral_match:
        json_str = lateral_match.group()
        # Try to fix common JSON formatting issues
        # Remove trailing commas before closing braces
        json_str = re.sub(r',(\s*[\}\]])', r'\1', json_str)
        # Fix any missing quotes around property names
        json_str = re.sub(r'(\w+):', r'"\1":', json_str)
        # Fix already quoted property names that got double-quoted
        json_str = re.sub(r'""(\w+)"":', r'"\1":', json_str)
        
        try:
            return json.loads(json_str)
        except json.JSONDecodeError:
            # If that doesn't work, try to extract individual ideas manually
            idea_pattern = r'\"idea_(\d+)\":\s*\{([^}]*(?:\{[^}]*\}[^}]*)*)\}'
            idea_matches = re.findall(idea_pattern, json_str, re.DOTALL)
            
            if idea_matches:
                ideas_dict = {}
                for idea_num, idea_content in idea_matches:
                    try:
                        # Clean up the content
                        idea_content = idea_content.strip()
                        if idea_content.endswith(','):
                            idea_content = idea_content[:-1]
                        
                        # Wrap in braces to make valid JSON
                        test_json = '{' + idea_content + '}'
                        # Fix trailing commas
                        test_json = re.sub(r',(\s*[\}\]])', r'\1', test_json)
                        
                        idea_data = json.loads(test_json)
                        ideas_dict[f"idea_{idea_num}"] = idea_data
                    except json.JSONDecodeError:
                        continue
                
                if ideas_dict:
                    return ideas_dict
    
    return None


def extract_ranking_from_content(content: str) -> Optional[List[str]]:
    # Look for explicit ranking patterns with > separators
    ranking_patterns = [
        # Pattern for **Ranking: idea_X > idea_Y > idea_Z** format
        r'\*\*Ranking:\s*([^*\n]*(?:>\s*[^*\n]*)*)\*\*',
        # Pattern for standalone idea_X > idea_Y > idea_Z format (lateral thinking file)
        r'idea_\d+\s*>\s*idea_\d+\s*>\s*idea_\d+[^>\n]*(?:>\s*idea_\d+[^>\n]*)*',
        # Pattern for "idea_X > idea_Y > idea_Z" format
        r'\*\*idea_\d+[^>]*(?:>\s*idea_\d+[^>]*)*\*\*',
        r'idea_\d+\s*>\s*idea_\d+[^>\n]*(?:>\s*idea_\d+[^>\n]*)*',
        # Pattern for Final Ranking: followed by ranking
        r'Final Ranking[:\s]*([^>\n]*(?:>\s*[^>\n]*)*)',
        r'Ranking[:\s]*([^>\n]*(?:>\s*[^>\n]*)*)',
    ]
    
    for pattern in ranking_patterns:
        matches = re.findall(pattern, content, re.IGNORECASE)
        if matches:
            # Take the last match (most likely to be the final ranking)
            ranking_str = matches[-1].strip()
            
            # Remove markdown formatting
            ranking_str = re.sub(r'\*\*', '', ranking_str)
            
            # Split by > and extract idea numbers
            ideas = [idea.strip() for idea in ranking_str.split('>')]
            ranked_ideas = []
            
            for idea in ideas:
                if idea:
                    # Extract idea_X pattern
                    idea_match = re.search(r'idea_\d+', idea)
                    if idea_match:
                        ranked_ideas.append(idea_match.group())
                    elif idea.startswith('idea_'):
                        ranked_ideas.append(idea.split()[0])
            
            if ranked_ideas:
                return ranked_ideas
    
    return None


def parse_file(file_path: Path) -> Dict:
    with open(file_path, 'r', encoding='utf-8') as f:
        content = f.read()
    
    ideas_json = extract_json_from_markdown(content)
    ranking = extract_ranking_from_content(content)
    
    return {
        'file_name': file_path.name,
        'ideas': ideas_json,
        'ranking': ranking
    }


def main():
    target_dir = Path('projects/tnik_aging')
    ranked_files = list(target_dir.glob('*ranked*.md'))
    
    results = {}
    for file_path in ranked_files:
        result = parse_file(file_path)
        results[file_path.stem] = result
    
    with open('parsed_ranked_ideas.json', 'w', encoding='utf-8') as f:
        json.dump(results, f, indent=2, ensure_ascii=False)


if __name__ == '__main__':
    main() 