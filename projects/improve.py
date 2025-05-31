
import json

import os
from futurehouse_client import FutureHouseClient, JobNames
from dotenv import load_dotenv

from paper2ideas import download_pdf_to_folder, Path
import re


with open('top_ranked_ideas.json', 'r') as f:
    top_ranked_ideas = json.load(f)


# parse final ranking 
ranking = 'first_principles_ranked_ideas`>`lateral_thinking_ranked_ideas`>`interdisciplinary_ranked_ideas`>`scamper_ranked_ideas`>`visual_ranked_ideas`>`brainwriting_ranked_ideas`>`swot_ranked_ideas`>`five_why_ranked_ideas`>`surprise_ranked_ideas`>`neel_nanda_ranked_ideas`>`keogh_guided_sigkdd_ranked_ideas`>`research_gaps_ranked_ideas'
ranking = [x.replace('`', '') for x in ranking.split('>')]
key = ranking[0]
idea = top_ranked_ideas[key]
owl_query = idea['Has anyone']
owl_query = owl_query.replace('Has anyone ', '')


load_dotenv()
FH_API_KEY=os.getenv('FH_API_KEY')


client = FutureHouseClient(
    api_key=FH_API_KEY,
)

task_data = {"name": JobNames.OWL, "query": owl_query}


# task_id = client.create_task(task_data)
task_id = '4d33c48b-49bc-4114-bbb6-46bcf7e65dc2'
task_response = client.get_task(task_id)


answer = task_response['environment_frame']['state']['state']['response']['answer']
print(answer)
# if answer starts with "Yes" continue with this idea

def get_ref_pdfs(answer):
    refs = answer['references'].split('\n')
    # extract a string inside first ()
    refs = [re.search(r'\((.*?)\)', ref) for ref in refs]
    refs = [x.group(1) for x in refs if x]
    texts = [x['text'] for x in answer['contexts']]
    docs = []
    for ref in refs:
        docs.append([t for t in texts if t['name'] == ref][0]['doc'])
    pdf_urls = set()
    for doc in docs:
        pdf_urls.add(doc['pdf_url'])

    pdfpaths = []
    for pdf_url in list(pdf_urls):
        pdfpaths.append(download_pdf_to_folder(pdf_url, Path('projects/tnik_aging/pdfs')))
    return pdfpaths
pdfpaths = get_ref_pdfs(answer)


# create falcon task for deep research to get more context before a final idea
# Add current idea and answer to the gemini with a prompt 
# https://aistudio.google.com/prompts/1tdoSmY0WvxCR5oTakJ7ZAvqymfH2xzEd
FALCON_QUERY_PROMPT = """To get more context and validate an idea, write a query for a tool that Produces a long report with many sources, good for literature reviews and evaluating hypotheses.
Example queries: What is the latest research on the physiological benefits and detriments of high levels of coffee consumption?
What genes have been most strongly implicated in causing age-related macular degeneration, and what mutations contribute to those associations?"""
falcon_query = FALCON_QUERY_PROMPT + "\n\n" + idea + "\n\n" + answer['answer']


tr_id = '40d51c82-2be0-49a2-a99c-35e132e2e305'
task_response = client.get_task(tr_id)
answer = task_response['environment_frame']['state']['state']['response']['answer']
print(answer['formatted_answer'])
# Put the answer and pdfs into a gemini, use MULTI_EXPERT_RESEARCH_IDEA_CRITIQUE_AND_IMPROVEMENT_PROMPT. Create final_idea.json
# https://aistudio.google.com/prompts/16jjShhckQPtWqHMX9OIdBG1rEsLNrP23




