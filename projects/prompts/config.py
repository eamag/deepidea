from .promts import (
    SCAMPER_PROMPT, BRAINWRITING_PROMPT, BRAINSTORMING_PROMPT, LATERAL_THINKING_PROMPT,
    VISUAL_PROMPT, ANALOGY_PROMPT, FIVE_WHY_PROMPT, SWOT_PROMPT, PEST_ANALYSIS_PROMPT,
    IDENTIFYING_RESEARCH_GAPS_PROMPT, EXPLORING_SURPRISE_PROMPT, FIRST_PRINCIPLES_THINKING_PROMPT,
    INTERDISCIPLINARY_COLLABORATION_IDEATION_PROMPT, NEEL_NANDA_PROMPT, KEOGH_GUIDED_SIGKDD_IDEA_GENERATION_PROMPT
)
from .expansion_prompt import EXPANSION_PROMPT

def _generate_output_files(key: str) -> dict:
    """Generate output file names based on the prompt key"""
    return {
        "initial": f"{key}_initial_results.md",
        "ranked": f"{key}_ranked_ideas.md"
    }

# Prompt configuration dictionary
PROMPT_CONFIGS = {
    "scamper": {
        "name": "SCAMPER Analysis",
        "description": "Systematic idea generation using SCAMPER framework",
        "initial_prompt": SCAMPER_PROMPT,
        "output_files": _generate_output_files("scamper")
    },
    "brainwriting": {
        "name": "Brainwriting Session",
        "description": "Persona-driven brainwriting with iterative building",
        "initial_prompt": BRAINWRITING_PROMPT,
        "output_files": _generate_output_files("brainwriting")
    },
    "brainstorming": {
        "name": "Brainstorming Session",
        "description": "Unrestricted divergent thinking for high-volume idea generation",
        "initial_prompt": BRAINSTORMING_PROMPT,
        "output_files": _generate_output_files("brainstorming")
    },
    "lateral_thinking": {
        "name": "Lateral Thinking Session",
        "description": "Unrestricted lateral thinking for high-volume idea generation",
        "initial_prompt": LATERAL_THINKING_PROMPT,
        "output_files": _generate_output_files("lateral_thinking")
    },
    "visual": {
        "name": "Visual Scenario Building",
        "description": "Constructing rich conceptual scenarios to explore research implications",
        "initial_prompt": VISUAL_PROMPT,
        "output_files": _generate_output_files("visual")
    },
    "analogy": {
        "name": "Cross-Domain Analogies",
        "description": "Generating ideas through analogies from distant domains",
        "initial_prompt": ANALOGY_PROMPT,
        "output_files": _generate_output_files("analogy")
    },
    "five_why": {
        "name": "5W+1H Analysis",
        "description": "Systematic exploration using Who, What, Where, When, Why, How framework",
        "initial_prompt": FIVE_WHY_PROMPT,
        "output_files": _generate_output_files("five_why")
    },
    "swot": {
        "name": "SWOT Analysis",
        "description": "Strategic analysis of Strengths, Weaknesses, Opportunities, Threats",
        "initial_prompt": SWOT_PROMPT,
        "output_files": _generate_output_files("swot")
    },
    "pest": {
        "name": "PEST Analysis",
        "description": "Macro-environmental analysis of Political, Economic, Social, Technological factors",
        "initial_prompt": PEST_ANALYSIS_PROMPT,
        "output_files": _generate_output_files("pest")
    },
    "research_gaps": {
        "name": "Research Gap Identification",
        "description": "Systematic identification of knowledge gaps and unexplored areas",
        "initial_prompt": IDENTIFYING_RESEARCH_GAPS_PROMPT,
        "output_files": _generate_output_files("research_gaps")
    },
    "surprise": {
        "name": "Anomaly Investigation",
        "description": "Exploring surprising findings and anomalies for breakthrough potential",
        "initial_prompt": EXPLORING_SURPRISE_PROMPT,
        "output_files": _generate_output_files("surprise")
    },
    "first_principles": {
        "name": "First Principles Thinking",
        "description": "Deconstructing to fundamentals and rebuilding novel approaches",
        "initial_prompt": FIRST_PRINCIPLES_THINKING_PROMPT,
        "output_files": _generate_output_files("first_principles")
    },
    "interdisciplinary": {
        "name": "Interdisciplinary Collaboration",
        "description": "Identifying opportunities for cross-disciplinary research synergies",
        "initial_prompt": INTERDISCIPLINARY_COLLABORATION_IDEATION_PROMPT,
        "output_files": _generate_output_files("interdisciplinary")
    },
    "neel_nanda": {
        "name": "Neel Nanda's Problem Identification",
        "description": "Identifying promising and tractable research problems or domains within a given scientific area",
        "initial_prompt": NEEL_NANDA_PROMPT,
        "output_files": _generate_output_files("neel_nanda")
    },
    "keogh_guided_sigkdd": {
        "name": "Keogh Guided SIGKDD Idea Generation",
        "description": "Generating ideas for SIGKDD based on Keogh's framework",
        "initial_prompt": KEOGH_GUIDED_SIGKDD_IDEA_GENERATION_PROMPT,
        "output_files": _generate_output_files("keogh_guided_sigkdd")
    }
}

def get_available_prompts():
    """Return list of available prompt types"""
    return list(PROMPT_CONFIGS.keys())

def get_prompt_config(prompt_type):
    """Get configuration for a specific prompt type"""
    if prompt_type not in PROMPT_CONFIGS:
        raise ValueError(f"Unknown prompt type: {prompt_type}. Available: {get_available_prompts()}")
    return PROMPT_CONFIGS[prompt_type]

def get_expansion_prompt():
    """Return the expansion prompt used for all prompt types"""
    return EXPANSION_PROMPT

def list_prompt_info():
    """Return formatted information about all available prompts"""
    info = []
    for key, config in PROMPT_CONFIGS.items():
        info.append(f"  {key}: {config['name']} - {config['description']}")
    return "\n".join(info) 