# Complete Research Idea Generation and Validation Workflow

This repository contains a comprehensive workflow for generating, validating, and improving research ideas from scientific papers using multiple AI-powered strategies.

## 🚀 Overview

The complete workflow takes a research paper (PDF) as input and produces a validated, improved research idea through the following steps:

1. **Multi-Strategy Idea Generation**: Uses 15+ different prompting strategies to generate diverse research ideas
2. **Idea Parsing & Ranking**: Extracts and ranks ideas from each strategy
3. **Top Idea Selection**: Selects the best ideas using priority ranking
4. **Validation with OWL**: Validates ideas using FutureHouse OWL literature queries
5. **Deep Research with Falcon**: Conducts comprehensive literature review
6. **Reference PDF Download**: Downloads relevant reference papers
7. **Final Idea Generation**: Creates an improved, validated research proposal

## 📋 Prerequisites

### Required Environment Variables

Create a `.env` file with the following API keys:

```bash
# Required for idea generation
ANTHROPIC_API_KEY=your_anthropic_api_key_here

# Optional for validation steps
FH_API_KEY=your_futurehouse_api_key_here
```

### Python Dependencies

Install required packages:

```bash
pip install -r requirements.txt
```

Required packages include:

- `anthropic` or `litellm` for idea generation
- `httpx` for PDF downloads
- `python-dotenv` for environment variables
- `futurehouse-client` for validation (optional)

## 🛠️ Usage

### Quick Start

The simplest way to run the complete workflow:

```bash
# From a PDF URL
python complete_workflow.py --url https://arxiv.org/pdf/2403.19647.pdf --project-name "my_research"

# From a local PDF file
python complete_workflow.py --pdf-file /path/to/paper.pdf --project-name "my_research"

# Using an existing configuration
python complete_workflow.py --config projects/my_project/config.json
```

### Advanced Usage

```bash
# Add specific research directions
python complete_workflow.py \
  --url https://arxiv.org/pdf/paper.pdf \
  --project-name "spurious_correlation_study" \
  --idea-directions "Focus on machine learning applications in healthcare"

# Run only specific prompting strategies
python complete_workflow.py \
  --config projects/my_project/config.json \
  --prompts first_principles lateral_thinking interdisciplinary

# Run with custom project structure
python complete_workflow.py \
  --url https://arxiv.org/pdf/paper.pdf \
  --project-name "ai_research" \
  --idea-directions "Investigate novel AI architectures"
```

### Command Line Arguments

- `--config`: Path to existing project configuration file
- `--project-name`: Name for new project (required if not using config)
- `--url`: URL of PDF to download and analyze
- `--pdf-file`: Path to local PDF file
- `--idea-directions`: Optional guidance for idea generation
- `--prompts`: Specific prompt types to run (default: all available)

## 📁 Project Structure

Each project creates the following structure:

```
projects/
└── your_project_name/
    ├── config.json                 # Project configuration
    ├── pdfs/                      # Downloaded/input PDFs
    ├── *_initial_results.md       # Initial ideas from each strategy
    ├── *_ranked_ideas.md          # Ranked ideas from each strategy
    ├── parsed_ranked_ideas.json   # Structured idea data
    ├── top_ranked_ideas.json      # Top ideas from each strategy
    ├── owl_validation.json        # OWL validation results
    ├── falcon_research.json       # Falcon research results
    ├── final_idea.json           # Final improved idea (JSON)
    └── final_idea.md             # Final improved idea (Markdown)
```

## 🧠 Available Prompting Strategies

The workflow includes 15+ research idea generation strategies:

1. **SCAMPER Analysis**: Systematic idea generation using SCAMPER framework
2. **Brainwriting Session**: Persona-driven brainwriting with iterative building
3. **Brainstorming Session**: Unrestricted divergent thinking
4. **Lateral Thinking**: Unconventional problem-solving approaches
5. **Visual Scenario Building**: Constructing rich conceptual scenarios
6. **Cross-Domain Analogies**: Ideas through analogies from distant domains
7. **5W+1H Analysis**: Who, What, Where, When, Why, How framework
8. **SWOT Analysis**: Strengths, Weaknesses, Opportunities, Threats
9. **PEST Analysis**: Political, Economic, Social, Technological factors
10. **Research Gap Identification**: Systematic identification of knowledge gaps
11. **Anomaly Investigation**: Exploring surprising findings and anomalies
12. **First Principles Thinking**: Deconstructing to fundamentals
13. **Interdisciplinary Collaboration**: Cross-disciplinary research synergies
14. **Neel Nanda's Problem Identification**: Tractable research problems
15. **Keogh Guided SIGKDD**: Ideas based on Keogh's framework

## 🔄 Workflow Steps in Detail

### Step 1: Idea Generation

- Runs all (or selected) prompting strategies
- Each strategy generates 5-20 initial ideas
- Ideas are automatically ranked and formatted

### Step 2: Parsing and Extraction

- Parses markdown files to extract structured idea data
- Handles various formatting inconsistencies
- Creates JSON representation of all ideas

### Step 3: Top Idea Selection

- Extracts the highest-ranked idea from each strategy
- Uses priority ranking based on strategy reliability
- Selects the best overall idea for validation

### Step 4: OWL Validation

- Uses FutureHouse OWL to check if similar research exists
- Provides literature-based validation of idea novelty
- Downloads relevant reference papers

### Step 5: Falcon Research

- Conducts comprehensive literature review
- Provides detailed context and related work
- Identifies potential challenges and opportunities

### Step 6: Final Idea Generation

- Combines original idea with validation insights
- Uses multi-expert critique and improvement
- Produces a refined, actionable research proposal

## 📊 Output Examples

### Top Ideas Summary

```json
{
  "first_principles_ranked_ideas": {
    "Name": "Quantum-Inspired Neural Architecture",
    "Title": "Developing Quantum-Inspired Neural Networks for...",
    "Has anyone": "developed quantum-inspired neural networks for..."
  }
}
```

### Final Improved Idea

```json
{
  "Final_Idea": {
    "Name": "Enhanced Quantum-Inspired Neural Architecture",
    "Background_and_Motivation": "Based on validation research...",
    "Research_Questions": ["How can quantum principles...", "What are the..."],
    "Methodology": "We will implement a three-phase approach...",
    "Expected_Outcomes": "This research will contribute...",
    "Novel_Contributions": "The key innovations are...",
    "Success_Metrics": "Success will be measured by...",
    "Timeline": "Phase 1 (3 months): Literature review..."
  }
}
```

## 🔧 Configuration

### Project Configuration File (config.json)

```json
{
  "name": "my_research_project",
  "pdf_urls": [
    "https://arxiv.org/pdf/2403.19647.pdf"
  ],
  "pdf_files": [
    "main.pdf"
  ],
  "idea_directions": "Focus on machine learning applications",
  "description": "Research on spurious correlations in ML"
}
```

## 🚨 Troubleshooting

### Common Issues

1. **Missing API Keys**: Ensure `ANTHROPIC_API_KEY` is set in `.env`
2. **PDF Download Failures**: Some academic sites block automated requests
3. **FutureHouse API Issues**: Steps 5-6 will be skipped if `FH_API_KEY` is missing
4. **Memory Issues**: Large PDFs may cause memory issues with some models

### Manual Intervention

If a step fails, you can:

1. Fix the issue and restart from that step
2. Check intermediate files to understand the problem
3. Manually edit configuration and retry

### Rate Limiting

The workflow includes automatic retry logic with exponential backoff for:

- Anthropic API rate limits
- PDF download timeouts
- FutureHouse API delays

## 🤝 Contributing

To add new prompting strategies:

1. Add prompt to `projects/prompts/promts.py`
2. Update `projects/prompts/config.py`
3. Test with `python paper2ideas.py --prompt-type your_new_strategy`

## 📄 License

[Your license here]

## 🔗 Related Projects

- [FutureHouse Client](https://github.com/FutureHouse/futurehouse-client)
- [LiteLLM](https://github.com/BerriAI/litellm)
- [Anthropic Python SDK](https://github.com/anthropics/anthropic-sdk-python)

---

For questions or issues, please open a GitHub issue or contact the maintainers.
