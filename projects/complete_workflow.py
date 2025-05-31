#!/usr/bin/env python3

import json
import os
import re
import sys
import argparse
import time
from pathlib import Path
from typing import Dict, List, Optional
from dotenv import load_dotenv

from config import load_project_config, get_project_folder, get_project_pdfs_folder, ProjectConfig
from paper2ideas import run_prompt_analysis, download_pdf_to_folder
from prompts import get_available_prompts
from parse_ranked_ideas import parse_file

load_dotenv()

class ResearchWorkflow:
    
    def __init__(self, config_path: Optional[str] = None, project_name: Optional[str] = None, 
                 pdf_url: Optional[str] = None, pdf_file: Optional[str] = None, 
                 idea_directions: Optional[str] = None):
        
        if config_path:
            self.project_config = load_project_config(config_path)
            self.config_path = config_path
        else:
            if not project_name:
                raise ValueError("project_name is required when not using config file")
            
            project_folder = get_project_folder(project_name)
            self.config_path = project_folder / "config.json"
            
            pdf_urls = [pdf_url] if pdf_url else []
            pdf_files = [Path(pdf_file).name] if pdf_file else []
            
            if pdf_file:
                pdfs_folder = get_project_pdfs_folder(project_name)
                source_path = Path(pdf_file)
                if source_path.exists():
                    dest_path = pdfs_folder / source_path.name
                    if not dest_path.exists():
                        import shutil
                        shutil.copy2(source_path, dest_path)
            
            config_data = {
                "name": project_name,
                "pdf_urls": pdf_urls,
                "pdf_files": pdf_files,
                "idea_directions": idea_directions,
                "description": f"Research project: {project_name}"
            }
            
            with open(self.config_path, 'w', encoding='utf-8') as f:
                json.dump(config_data, f, indent=2)
            
            self.project_config = ProjectConfig(**config_data)
        
        self.project_folder = get_project_folder(self.project_config.name)
        self.pdfs_folder = get_project_pdfs_folder(self.project_config.name)
    
    def step1_generate_ideas(self, prompt_types: Optional[List[str]] = None) -> None:
        print("STEP 1: Generating ideas...")
        
        available_prompts = get_available_prompts()
        prompts_to_run = prompt_types if prompt_types else available_prompts
        
        for prompt_type in prompts_to_run:
            try:
                run_prompt_analysis(str(self.config_path), prompt_type)
            except Exception as e:
                print(f"Error running {prompt_type}: {str(e)}")
                continue
    
    def step2_parse_and_rank_ideas(self) -> Dict:
        print("STEP 2: Parsing ideas...")
        
        ranked_files = list(self.project_folder.glob('*ranked*.md'))
        if not ranked_files:
            raise ValueError("No ranked idea files found")
        
        results = {}
        for file_path in ranked_files:
            try:
                result = parse_file(file_path)
                results[file_path.stem] = result
            except Exception as e:
                print(f"Error parsing {file_path.name}: {str(e)}")
                continue
        
        parsed_file = self.project_folder / 'parsed_ranked_ideas.json'
        with open(parsed_file, 'w', encoding='utf-8') as f:
            json.dump(results, f, indent=2, ensure_ascii=False)
        
        return results
    
    def step3_extract_top_ideas(self) -> Dict:
        print("STEP 3: Extracting top ideas...")
        
        parsed_file = self.project_folder / 'parsed_ranked_ideas.json'
        if not parsed_file.exists():
            raise FileNotFoundError("parsed_ranked_ideas.json not found")
        
        with open(parsed_file, 'r') as f:
            data = json.load(f)
        
        top_ideas = {}
        for category, category_data in data.items():
            ranking = category_data.get('ranking', [])
            ideas = category_data.get('ideas', {})
            
            if ranking and ideas:
                top_idea_key = ranking[0]
                top_idea = ideas.get(top_idea_key)
                if top_idea:
                    top_ideas[category] = top_idea
            elif ideas:
                top_idea = list(ideas.values())[0]
                top_ideas[category] = top_idea
        
        top_ideas_file = self.project_folder / 'top_ranked_ideas.json'
        with open(top_ideas_file, 'w') as f:
            json.dump(top_ideas, f, indent=2)
        
        return top_ideas
    
    def step4_select_best_idea(self, top_ideas: Dict) -> tuple:
        print("STEP 4: Selecting best idea...")

        # TODO: Automate it by putting top_ranked_ideas.json into gemini and using EXPANSION_PROMPT
        # This ranking is created from top_reranked_ideas.md
        prompt_priority = [
            'first_principles_ranked_ideas',
            'lateral_thinking_ranked_ideas', 
            'interdisciplinary_ranked_ideas',
            'scamper_ranked_ideas',
            'visual_ranked_ideas',
            'brainwriting_ranked_ideas',
            'swot_ranked_ideas',
            'five_why_ranked_ideas',
            'surprise_ranked_ideas',
            'neel_nanda_ranked_ideas',
            'keogh_guided_sigkdd_ranked_ideas',
            'research_gaps_ranked_ideas'
        ]
        
        selected_key = None
        selected_idea = None
        
        for priority_key in prompt_priority:
            if priority_key in top_ideas:
                selected_key = priority_key
                selected_idea = top_ideas[priority_key]
                break
        
        if not selected_idea and top_ideas:
            selected_key = list(top_ideas.keys())[0]
            selected_idea = top_ideas[selected_key]
        
        if not selected_idea:
            raise ValueError("No valid ideas found for validation")
        
        return selected_key, selected_idea
    
    def step5_validate_with_owl(self, idea: Dict) -> Dict:
        print("STEP 5: OWL validation...")
        
        fh_api_key = os.getenv('FH_API_KEY')
        if not fh_api_key:
            return {"skipped": True, "reason": "No FH_API_KEY"}
        
        try:
            from futurehouse_client import FutureHouseClient, JobNames
            
            client = FutureHouseClient(api_key=fh_api_key)
            
            owl_query = idea.get('Has anyone', '')
            if owl_query.startswith('Has anyone '):
                owl_query = owl_query.replace('Has anyone ', '')
            
            task_data = {"name": JobNames.OWL, "query": owl_query}
            task_id = client.create_task(task_data)
            
            while True:
                task_response = client.get_task(task_id)
                status = task_response.get('status', 'unknown')
                
                if status in ['completed', 'success']:
                    break
                elif status in ['failed', 'error']:
                    raise Exception(f"OWL task failed: {task_response}")
                
                time.sleep(10)
            
            answer = task_response['environment_frame']['state']['state']['response']['answer']
            
            owl_file = self.project_folder / 'owl_validation.json'
            with open(owl_file, 'w') as f:
                json.dump({
                    'task_id': task_id,
                    'query': owl_query,
                    'response': answer,
                    'idea': idea
                }, f, indent=2)
            
            return answer
            
        except ImportError:
            return {"skipped": True, "reason": "futurehouse_client not available"}
        except Exception as e:
            return {"error": str(e)}
    
    def step6_deep_research_with_falcon(self, idea: Dict, owl_answer: Dict) -> Dict:
        print("STEP 6: Falcon research...")
        
        if owl_answer.get('skipped') or owl_answer.get('error'):
            return {"skipped": True, "reason": "OWL validation unavailable"}
        
        try:
            from futurehouse_client import FutureHouseClient, JobNames
            
            client = FutureHouseClient(api_key=os.getenv('FH_API_KEY'))
            
            falcon_query_prompt = """To get more context and validate an idea, write a query for a tool that Produces a long report with many sources, good for literature reviews and evaluating hypotheses.
Example queries: What is the latest research on the physiological benefits and detriments of high levels of coffee consumption?
What genes have been most strongly implicated in causing age-related macular degeneration, and what mutations contribute to those associations?"""
            
            idea_context = json.dumps(idea, indent=2)
            owl_context = owl_answer.get('answer', 'No OWL answer available')
            
            falcon_query = f"{falcon_query_prompt}\n\nIdea: {idea_context}\n\nOWL Answer: {owl_context}"
            
            task_data = {"name": JobNames.FALCON, "query": falcon_query}
            task_id = client.create_task(task_data)
            
            while True:
                task_response = client.get_task(task_id)
                status = task_response.get('status', 'unknown')
                
                if status in ['completed', 'success']:
                    break
                elif status in ['failed', 'error']:
                    raise Exception(f"Falcon task failed: {task_response}")
                
                time.sleep(30)
            
            falcon_answer = task_response['environment_frame']['state']['state']['response']['answer']
            
            falcon_file = self.project_folder / 'falcon_research.json'
            with open(falcon_file, 'w') as f:
                json.dump({
                    'task_id': task_id,
                    'query': falcon_query,
                    'response': falcon_answer,
                    'idea': idea,
                    'owl_answer': owl_answer
                }, f, indent=2)
            
            return falcon_answer
            
        except Exception as e:
            return {"error": str(e)}
    
    def step7_download_reference_pdfs(self, owl_answer: Dict) -> List[Path]:
        print("STEP 7: Downloading PDFs...")
        
        if owl_answer.get('skipped') or owl_answer.get('error'):
            return []
        
        try:
            references = owl_answer.get('references', '').split('\n')
            refs = [re.search(r'\((.*?)\)', ref) for ref in references]
            refs = [x.group(1) for x in refs if x]
            
            texts = [x['text'] for x in owl_answer.get('contexts', [])]
            docs = []
            for ref in refs:
                matching_texts = [t for t in texts if t.get('name') == ref]
                if matching_texts:
                    docs.append(matching_texts[0]['doc'])
            
            pdf_urls = set()
            for doc in docs:
                if 'pdf_url' in doc:
                    pdf_urls.add(doc['pdf_url'])
            
            pdf_paths = []
            for pdf_url in list(pdf_urls):
                try:
                    pdf_path = download_pdf_to_folder(pdf_url, self.pdfs_folder)
                    pdf_paths.append(pdf_path)
                except Exception:
                    continue
            
            return pdf_paths
            
        except Exception:
            return []
    
    def step8_generate_final_idea(self, idea: Dict, owl_answer: Dict, falcon_answer: Dict) -> Dict:
        print("STEP 8: Generating final idea...")
        
        anthropic_key = os.getenv('ANTHROPIC_API_KEY')
        if not anthropic_key:
            return {"skipped": True, "reason": "No ANTHROPIC_API_KEY"}
        
        try:
            from litellm import completion
            
            context_parts = [
                "Original Idea:",
                json.dumps(idea, indent=2),
            ]
            
            if not owl_answer.get('skipped') and not owl_answer.get('error'):
                context_parts.extend([
                    "\n\nOWL Validation Results:",
                    owl_answer.get('answer', 'No answer')
                ])
            
            if not falcon_answer.get('skipped') and not falcon_answer.get('error'):
                context_parts.extend([
                    "\n\nFalcon Research Results:",
                    falcon_answer.get('formatted_answer', 'No formatted answer')
                ])
            
            improvement_prompt = """
You are a panel of research experts tasked with critiquing and improving a research idea based on validation results and deep research.

Given the original idea and the research validation/context provided, create an improved final research idea that:

1. Addresses any concerns or gaps identified in the validation
2. Incorporates insights from the deep research
3. Maintains the core innovative aspects while improving feasibility
4. Provides more specific and actionable research directions

Please provide your improved idea in the following JSON format:
{
    "Final_Idea": {
        "Name": "Improved Concise Project Name",
        "Title": "Refined Formal Research Project Title",
        "Background_and_Motivation": "Why this research is important and timely, incorporating validation insights",
        "Research_Questions": ["Specific research question 1", "Specific research question 2", "Specific research question 3"],
        "Methodology": "Detailed methodology incorporating lessons from validation research",
        "Expected_Outcomes": "What we expect to achieve and contribute",
        "Novel_Contributions": "What makes this research novel and significant",
        "Feasibility_Assessment": "Assessment of feasibility based on available research and resources",
        "Timeline": "Estimated timeline for major milestones",
        "Success_Metrics": "How success will be measured",
        "Risk_Mitigation": "How identified risks will be addressed"
    }
}

Context:
"""
            
            full_prompt = improvement_prompt + "\n".join(context_parts)
            
            response = completion(
                model="anthropic/claude-sonnet-4-20250514",
                messages=[
                    {
                        "role": "user",
                        "content": full_prompt
                    }
                ]
            )
            
            final_idea_text = response.choices[0].message.content
            
            try:
                json_match = re.search(r'\{.*\}', final_idea_text, re.DOTALL)
                if json_match:
                    final_idea_json = json.loads(json_match.group())
                else:
                    final_idea_json = {"raw_response": final_idea_text}
            except:
                final_idea_json = {"raw_response": final_idea_text}
            
            final_idea_file = self.project_folder / 'final_idea.json'
            with open(final_idea_file, 'w') as f:
                json.dump(final_idea_json, f, indent=2)
            
            final_idea_md = self.project_folder / 'final_idea.md'
            with open(final_idea_md, 'w') as f:
                f.write("# Final Improved Research Idea\n\n")
                f.write(final_idea_text)
            
            return final_idea_json
            
        except Exception as e:
            return {"error": str(e)}
    
    def run_complete_workflow(self, prompt_types: Optional[List[str]] = None) -> Dict:
        print("Starting workflow...")
        
        workflow_results = {}
        
        try:
            self.step1_generate_ideas(prompt_types)
            workflow_results['step1'] = "completed"
            
            parsed_ideas = self.step2_parse_and_rank_ideas()
            workflow_results['step2'] = "completed"
            
            top_ideas = self.step3_extract_top_ideas()
            workflow_results['step3'] = "completed"
            
            # TODO: loop here, if owl replies with "No" then select next idea
            selected_key, selected_idea = self.step4_select_best_idea(top_ideas)
            workflow_results['step4'] = {"selected_key": selected_key}
            
            owl_answer = self.step5_validate_with_owl(selected_idea)
            workflow_results['step5'] = "completed" if not owl_answer.get('skipped') else "skipped"
            
            falcon_answer = self.step6_deep_research_with_falcon(selected_idea, owl_answer)
            workflow_results['step6'] = "completed" if not falcon_answer.get('skipped') else "skipped"
            
            ref_pdfs = self.step7_download_reference_pdfs(owl_answer)
            workflow_results['step7'] = f"downloaded {len(ref_pdfs)} PDFs"
            
            final_idea = self.step8_generate_final_idea(selected_idea, owl_answer, falcon_answer)
            workflow_results['step8'] = "completed" if not final_idea.get('skipped') else "skipped"
            
            print(f"Workflow completed: {self.project_folder / 'final_idea.md'}")
            
            return workflow_results
            
        except Exception as e:
            workflow_results['error'] = str(e)
            return workflow_results


def parse_arguments():
    parser = argparse.ArgumentParser(
        description="Complete research idea generation and validation workflow",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python complete_workflow.py --config projects/my_project/config.json
  python complete_workflow.py --url https://arxiv.org/pdf/2403.19647.pdf --project-name "test"
  python complete_workflow.py --pdf-file /path/to/paper.pdf --project-name "my_research"
        """
    )
    
    parser.add_argument("--config", type=str, help="Path to existing project configuration file")
    parser.add_argument("--project-name", type=str, help="Name for new project")
    parser.add_argument("--url", type=str, help="URL of PDF to download and analyze")
    parser.add_argument("--pdf-file", type=str, help="Path to local PDF file")
    parser.add_argument("--idea-directions", type=str, help="Optional guidance for idea generation")
    parser.add_argument("--prompts", nargs='+', help="Specific prompt types to run (default: all)")
    parser.add_argument("--skip-steps", nargs='+', type=int, help="Skip specific steps (1-8)")
    
    return parser.parse_args()


def main():
    args = parse_arguments()
    
    if not args.config and not args.project_name:
        print("Error: Either --config or --project-name is required")
        sys.exit(1)
    
    if args.project_name and not (args.url or args.pdf_file):
        print("Error: When creating new project, either --url or --pdf-file is required")
        sys.exit(1)
    
    try:
        workflow = ResearchWorkflow(
            config_path=args.config,
            project_name=args.project_name,
            pdf_url=args.url,
            pdf_file=args.pdf_file,
            idea_directions=args.idea_directions
        )
        
        results = workflow.run_complete_workflow(prompt_types=args.prompts)
        
        print("\nSUMMARY:")
        for step, status in results.items():
            print(f"  {step}: {status}")
        
    except Exception as e:
        print(f"Fatal error: {str(e)}")
        sys.exit(1)


if __name__ == "__main__":
    main() 