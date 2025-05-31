EXPANSION_PROMPT = """
Compare each of these ideas to another one and remove duplicates, then for each idea do an expansion by transforming it into a format of 
{"idea_1": {
"Name": "Concise Project Name",
"Title": "Formal Research Project Title", 
"Testable Hypothesis": "Specific, testable scientific hypothesis based on the paper.",
"Related Work": "How this project builds upon the input paper and relates to 1-2 other key concepts or works, highlighting the novelty.",
"Abstract": "Brief summary (3-5 sentences) of the project's goals, methods, experiments, and expected novel contribution.",
"Experiments": [
"Specific Detailed Experiment 1 description (e.g., 'Implement algorithm X variation Y on dataset Z') including first step by step instructions on how to start working on it (download dataset z from n.org..., train model X using pytorch...)",
"Specific Experiment 2 description (e.g., 'Analyze sensitivity to parameter A using simulation B')",
"Specific Experiment 3 description (e.g., 'Compare outcome against baseline C using metric D')"
],
"Risk Factors and Limitations": [
"Potential challenge 1 (e.g., 'Data scarcity for specific sub-problem')",
"Limitation 1 (e.g., 'Focuses only on theoretical validation, not real-world deployment')",
"Resource constraint 1 (e.g., 'Requires specific non-standard software library')"
],
"Has anyone": "A concise question to ask an external API to understand if anyone did something like this in science",
},}

After you did it, create a ranking by comparing each idea to the other one in terms of novelty, complexity, testability and impact 
(ie the most novel is first one because of arguments, the most complex is third one because of the unknowns etc), 
and return the final ranking in the following format idea_1>idea_3>idea_2>...
""" 

def get_expansion_prompt():
    """Return the expansion prompt for processing and ranking ideas."""
    return EXPANSION_PROMPT 
