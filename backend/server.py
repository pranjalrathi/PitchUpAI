"""
PitchUpAI Backend Server

DATA SIZE LIMITS (to prevent sending large files to AI):
- README.md: 3,000 characters max
- package.json: 2,000 characters max  
- requirements.txt: 1,500 characters max
- pyproject.toml: 1,500 characters max
- Folder structure: First 100 items only
- README sent to AI: 1,500 characters max
- Pitch deck for review: First 5 slides only
- Pitch script for review: First 800 characters only

These limits ensure fast AI processing and avoid token limit issues.
"""

from fastapi import FastAPI, APIRouter, HTTPException
from dotenv import load_dotenv
from starlette.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient
import os
import logging
from pathlib import Path
from pydantic import BaseModel
from typing import Optional, List, Dict, Any
import httpx
from github import Github
import asyncio
from emergentintegrations.llm.chat import LlmChat, UserMessage

# Retry configuration
MAX_RETRIES = 1
RETRY_DELAY = 2  # seconds

ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

# MongoDB connection
mongo_url = os.environ.get('MONGO_URL', '')
if mongo_url:
    client = AsyncIOMotorClient(mongo_url)
    db = client[os.environ.get('DB_NAME', 'test_database')]
else:
    client = None
    db = None

# Create the main app without a prefix
app = FastAPI()

# Create a router with the /api prefix
api_router = APIRouter(prefix="/api")

# ===== PITCHUP SHARED STATE MODEL =====
class PitchUpState(BaseModel):
    """Global shared state object for all AI generation steps"""
    repo_data: Optional[Dict[str, Any]] = None
    ground_truth: Optional[str] = None
    project_explanation: Optional[str] = None  # User-provided explanation
    business_story: Optional[str] = None
    pitch_deck: Optional[List[Dict[str, Any]]] = None
    pitch_script: Optional[str] = None
    architecture_diagram: Optional[str] = None
    quality_notes: Optional[Dict[str, Any]] = None

# ===== IN-MEMORY CACHE FOR LAZY LOADING =====
# Cache structure: {repo_url: PitchUpState}
pitch_cache: Dict[str, PitchUpState] = {}

# Models
class GenerateRequest(BaseModel):
    repo_url: str
    project_explanation: Optional[str] = None

class GenerateResponse(BaseModel):
    status: str
    step: str
    message: str
    data: Optional[dict] = None

# ===== RETRY LOGIC FOR AI STEPS =====
async def retry_on_error(func, *args, **kwargs):
    """
    Retry wrapper for AI functions that may fail with 502 or timeout.
    
    Retries once if:
    - 502 Bad Gateway error
    - Timeout error
    - Connection error
    
    Returns friendly error message on second failure.
    """
    attempt = 0
    last_error = None
    
    while attempt <= MAX_RETRIES:
        try:
            result = await func(*args, **kwargs)
            if attempt > 0:
                logging.info(f"✓ Retry succeeded for {func.__name__}")
            return result
            
        except Exception as e:
            attempt += 1
            last_error = e
            error_str = str(e).lower()
            
            # Check if it's a retryable error
            is_retryable = (
                '502' in error_str or
                'bad gateway' in error_str or
                'timeout' in error_str or
                'timed out' in error_str or
                'connection' in error_str or
                'temporarily unavailable' in error_str
            )
            
            if is_retryable and attempt <= MAX_RETRIES:
                logging.warning(f"⚠ {func.__name__} failed (attempt {attempt}/{MAX_RETRIES + 1}): {error_str}")
                logging.info(f"Retrying in {RETRY_DELAY} seconds...")
                await asyncio.sleep(RETRY_DELAY)
                continue
            else:
                # Either not retryable or exceeded retries
                if attempt > MAX_RETRIES:
                    logging.error(f"✗ {func.__name__} failed after {attempt} attempts")
                raise
    
    # Should not reach here, but handle it
    raise last_error if last_error else Exception("Unknown error")


def create_friendly_error(step_name: str, error: Exception) -> str:
    """Create user-friendly error message based on the error type"""
    error_str = str(error).lower()
    
    if '502' in error_str or 'bad gateway' in error_str:
        return f"The AI service is temporarily unavailable while generating {step_name}. Please try again in a moment."
    elif 'timeout' in error_str or 'timed out' in error_str:
        return f"The AI took too long to generate {step_name}. This usually happens during high load. Please try again."
    elif 'rate limit' in error_str:
        return f"Too many requests. Please wait a minute before generating another pitch."
    elif 'connection' in error_str:
        return f"Connection issue while generating {step_name}. Please check your internet connection and try again."
    else:
        return f"Unable to generate {step_name} at this time. Please try again. If the problem persists, contact support."

# Helper function to fetch GitHub repo info
async def fetch_github_repo_info(repo_url: str, state: PitchUpState):
    """Fetch repository data: README, folder structure, and dependency files"""
    try:
        # Parse repo URL to get owner and repo name
        parts = repo_url.rstrip('/').split('/')
        owner = parts[-2]
        repo_name = parts[-1]
        
        async with httpx.AsyncClient(timeout=30.0) as client:
            # 1. Get basic repository info
            repo_url_api = f"https://api.github.com/repos/{owner}/{repo_name}"
            repo_response = await client.get(repo_url_api)
            repo_info = repo_response.json() if repo_response.status_code == 200 else {}
            
            # 2. Fetch README.md (limit to 3000 chars)
            readme_url = f"https://api.github.com/repos/{owner}/{repo_name}/readme"
            readme_response = await client.get(readme_url, headers={"Accept": "application/vnd.github.v3.raw"})
            readme_content = readme_response.text[:3000] if readme_response.status_code == 200 else "No README found"
            
            # 3. Fetch folder structure (tree)
            default_branch = repo_info.get("default_branch", "main")
            tree_url = f"https://api.github.com/repos/{owner}/{repo_name}/git/trees/{default_branch}?recursive=1"
            tree_response = await client.get(tree_url)
            folder_structure = []
            
            if tree_response.status_code == 200:
                tree_data = tree_response.json()
                # Limit to first 100 items to avoid overwhelming data
                for item in tree_data.get("tree", [])[:100]:
                    if item["type"] in ["blob", "tree"]:
                        folder_structure.append({
                            "path": item["path"],
                            "type": item["type"]  # blob = file, tree = directory
                        })
            
            # 4. Try to fetch package.json (Node.js projects) - limit to 2000 chars
            package_json_content = None
            package_json_url = f"https://api.github.com/repos/{owner}/{repo_name}/contents/package.json"
            package_response = await client.get(package_json_url, headers={"Accept": "application/vnd.github.v3.raw"})
            if package_response.status_code == 200:
                # Limit to 2000 chars (avoid sending large dependency lists)
                package_json_content = package_response.text[:2000]
            
            # 5. Try to fetch requirements.txt (Python projects) - limit to 1500 chars
            requirements_txt_content = None
            requirements_url = f"https://api.github.com/repos/{owner}/{repo_name}/contents/requirements.txt"
            requirements_response = await client.get(requirements_url, headers={"Accept": "application/vnd.github.v3.raw"})
            if requirements_response.status_code == 200:
                # Limit to 1500 chars
                requirements_txt_content = requirements_response.text[:1500]
            
            # 6. Try to fetch pyproject.toml (modern Python projects) - limit to 1500 chars
            pyproject_toml_content = None
            pyproject_url = f"https://api.github.com/repos/{owner}/{repo_name}/contents/pyproject.toml"
            pyproject_response = await client.get(pyproject_url, headers={"Accept": "application/vnd.github.v3.raw"})
            if pyproject_response.status_code == 200:
                # Limit to 1500 chars
                pyproject_toml_content = pyproject_response.text[:1500]
        
        # Store comprehensive data in state
        state.repo_data = {
            "owner": owner,
            "repo_name": repo_name,
            "description": repo_info.get("description", ""),
            "language": repo_info.get("language", ""),
            "topics": repo_info.get("topics", []),
            "stars": repo_info.get("stargazers_count", 0),
            "forks": repo_info.get("forks_count", 0),
            "open_issues": repo_info.get("open_issues_count", 0),
            "url": repo_url,
            "default_branch": default_branch,
            "readme": readme_content,
            "folder_structure": folder_structure,
            "package_json": package_json_content,
            "requirements_txt": requirements_txt_content,
            "pyproject_toml": pyproject_toml_content
        }
        
        # Generate enhanced ground truth summary (with limited data)
        structure_summary = f"\nFolder structure: {len(folder_structure)} files/folders"
        if folder_structure:
            # Show top-level items
            top_level = [item["path"] for item in folder_structure if "/" not in item["path"]][:10]
            structure_summary += f"\nTop-level items: {', '.join(top_level)}"
        
        dependency_info = ""
        if package_json_content:
            dependency_info += "\nDependency file: package.json found (Node.js project)"
        if requirements_txt_content:
            dependency_info += "\nDependency file: requirements.txt found (Python project)"
        if pyproject_toml_content:
            dependency_info += "\nDependency file: pyproject.toml found (Python project)"
        
        state.ground_truth = f"""Repository: {state.repo_data['repo_name']}
Owner: {state.repo_data['owner']}
Description: {state.repo_data['description']}
Primary Language: {state.repo_data['language']}
Topics: {', '.join(state.repo_data['topics'])}
Stars: {state.repo_data['stars']} | Forks: {state.repo_data['forks']}{structure_summary}{dependency_info}

README Summary (first 500 chars): {state.repo_data['readme'][:500]}..."""
        
        return True
    except Exception as e:
        logging.error(f"Error fetching repo info: {e}")
        return False

# AI Generation Functions
async def analyze_repo_understanding(state: PitchUpState, api_key: str):
    """Step 1: Repo Understanding - Analyze repository as a product"""
    understanding_chat = LlmChat(
        api_key=api_key,
        session_id=f"understanding-{state.repo_data['repo_name']}",
        system_message="You are a startup analyst. Analyze repositories as products, not code."
    ).with_model("anthropic", "claude-sonnet-4-5-20250929")
    
    # Prepare repository context (limit data sent to AI)
    repo_context = f"""Repository: {state.repo_data['repo_name']}
Owner: {state.repo_data['owner']}
Description: {state.repo_data['description']}
Language: {state.repo_data['language']}
Stars: {state.repo_data['stars']} | Forks: {state.repo_data['forks']}

README (first 1500 chars):
{state.repo_data['readme'][:1500]}

Folder Structure (top 20 items):
{', '.join([item['path'] for item in state.repo_data['folder_structure'][:20] if '/' not in item['path']])}
"""
    
    if state.repo_data.get('package_json'):
        repo_context += f"\n\nHas package.json (Node.js project)"
    if state.repo_data.get('requirements_txt'):
        repo_context += f"\n\nHas requirements.txt (Python project)"
    if state.repo_data.get('pyproject_toml'):
        repo_context += f"\n\nHas pyproject.toml (Python project)"
    
    understanding_prompt = f"""You are a startup analyst.
Analyze the GitHub repository as a PRODUCT, not code.

{repo_context}

Return JSON with:
- product_name
- one_line_summary
- target_user
- core_problem
- key_features (array of 3-5 features)
- primary_use_case
- confidence_level (high/medium/low)

Be conservative.
Avoid buzzwords.
Do not invent metrics.

Return ONLY the JSON object, nothing else."""
    
    understanding_message = UserMessage(text=understanding_prompt)
    understanding_response = await understanding_chat.send_message(understanding_message)
    
    # Parse JSON response
    import json
    try:
        understanding_clean = understanding_response.strip()
        if understanding_clean.startswith('```json'):
            understanding_clean = understanding_clean[7:]
        if understanding_clean.startswith('```'):
            understanding_clean = understanding_clean[3:]
        if understanding_clean.endswith('```'):
            understanding_clean = understanding_clean[:-3]
        
        repo_understanding = json.loads(understanding_clean.strip())
        
        # Store structured understanding in ground_truth
        state.ground_truth = repo_understanding
        
    except Exception as e:
        logging.error(f"Failed to parse repo understanding: {e}")
        # Fallback to simple summary if parsing fails
        state.ground_truth = {
            "product_name": state.repo_data['repo_name'],
            "one_line_summary": state.repo_data['description'] or "GitHub repository",
            "target_user": "Developers",
            "core_problem": "Technical challenge",
            "key_features": ["Open source", "Community-driven"],
            "primary_use_case": "Software development",
            "confidence_level": "low",
            "parse_error": str(e)
        }


async def generate_business_story(state: PitchUpState, api_key: str):
    """Step 3: Convert ground_truth into compelling business language"""
    story_chat = LlmChat(
        api_key=api_key,
        session_id=f"story-{state.repo_data['repo_name']}",
        system_message="You are a business storyteller. Transform technical products into compelling business narratives."
    ).with_model("anthropic", "claude-sonnet-4-5-20250929")
    
    # Prepare context from ground_truth
    import json
    ground_truth_json = json.dumps(state.ground_truth, indent=2)
    
    # Include user's project explanation if provided
    user_context = ""
    if state.project_explanation:
        user_context = f"\n\nUser's Additional Context: {state.project_explanation}"
    
    # Include repository traction metrics
    traction_context = f"""
Repository Metrics:
- Stars: {state.repo_data.get('stars', 0):,}
- Forks: {state.repo_data.get('forks', 0):,}
- Primary Language: {state.repo_data.get('language', 'Unknown')}"""
    
    story_prompt = f"""Convert this technical product analysis into business language.

Ground Truth (Product Understanding):
{ground_truth_json}{user_context}{traction_context}

Write a business narrative focusing on THREE key elements:

1. USER PAIN
   - What specific frustration do users face daily?
   - What is the cost of this pain (time, money, productivity)?
   - How does this pain affect their work or business?

2. WHY EXISTING SOLUTIONS FAIL
   - What alternatives exist today?
   - What are their specific limitations or gaps?
   - Why do users tolerate the pain instead of using alternatives?

3. WHY THIS PRODUCT MATTERS
   - What fundamental approach makes this different?
   - What tangible impact does it create?
   - Why is this the right solution now?

Format:
- Write 3 clear paragraphs, one for each element
- Use concrete language, not buzzwords
- Focus on business impact, not technical features
- Keep each paragraph 3-5 sentences
- Be specific and grounded in the actual product

Return the three-paragraph business story only, no labels or headers."""
    
    story_message = UserMessage(text=story_prompt)
    state.business_story = await story_chat.send_message(story_message)


async def generate_pitch_deck(state: PitchUpState, api_key: str):
    """Step 4: Generate 10-slide pitch deck using business story and ground truth"""
    deck_chat = LlmChat(
        api_key=api_key,
        session_id=f"deck-{state.repo_data['repo_name']}",
        system_message="You are a startup pitch deck expert. Create compelling, structured pitch decks for investors."
    ).with_model("anthropic", "claude-sonnet-4-5-20250929")
    
    # Prepare context
    import json
    ground_truth_json = json.dumps(state.ground_truth, indent=2)
    
    deck_prompt = f"""Create a 10-slide investor pitch deck using this information.

PRODUCT UNDERSTANDING:
{ground_truth_json}

BUSINESS NARRATIVE:
{state.business_story}

REPOSITORY METRICS (REAL DATA):
- Stars: {state.repo_data.get('stars', 0):,}
- Forks: {state.repo_data.get('forks', 0):,}
- Language: {state.repo_data.get('language', 'Unknown')}

Create EXACTLY 10 slides with this fixed structure:

1. Title - Product name and tagline
2. Problem - The user pain and its cost
3. Solution - How this product addresses the pain
4. Product Overview - What the product is and does
5. How It Works - Key capabilities and workflow
6. Use Cases - Real-world applications
7. Tech Stack - Technology foundation
8. Future Roadmap - What's coming next
9. Why This Wins - Competitive advantages
10. Ask - What you're seeking from investors

CRITICAL RULES - DO NOT INVENT NUMBERS:

❌ DO NOT invent:
- Funding amounts ("$250,000 seed round")
- Revenue numbers ("$500K ARR")
- User counts ("10,000 active users")
- Growth percentages ("300% year-over-year")
- Market size ("$50B TAM")
- Conversion rates ("15% conversion")
- Retention metrics ("90% retention")

✅ INSTEAD USE:
- "Seeking early-stage support to accelerate development"
- "Building sustainable business model around [product]"
- "Growing developer community" (if GitHub stars show this)
- "Strong community adoption" (if stars/forks are high)
- "Established user base" (if metrics support this)
- "Large addressable market in [category]"
- Generic descriptions without specific numbers

✅ ONLY MENTION NUMBERS IF:
- GitHub stars/forks (provided above)
- Years in development (if obvious from repo age)
- Number of contributors (if you see this data)
- Programming languages used (from repo data)

SLIDE 10 (ASK) - KEEP GENERIC:
Instead of: "Seeking $500K to hire 3 engineers"
Write: "Seeking early-stage investment to:
- Expand development team
- Accelerate product development  
- Grow community and adoption"

REQUIREMENTS for each slide:
- headline: Compelling slide title (4-8 words)
- content: Array of 3-5 bullet points (10-15 words max each)
- visual_suggestion: Specific visual/design recommendation
- Use business language, not technical jargon
- Focus on value and impact
- BE CONSERVATIVE - avoid claims you can't back up

Return as JSON array with this exact structure:
[
  {{
    "slide_number": 1,
    "headline": "Title Here",
    "content": ["Point 1", "Point 2", "Point 3"],
    "visual_suggestion": "Specific visual recommendation"
  }},
  ...
]

IMPORTANT: Return ONLY the JSON array, no additional text or markdown."""
    
    deck_message = UserMessage(text=deck_prompt)
    deck_response = await deck_chat.send_message(deck_message)
    
    # Parse deck response
    import json
    try:
        deck_response_clean = deck_response.strip()
        if deck_response_clean.startswith('```json'):
            deck_response_clean = deck_response_clean[7:]
        if deck_response_clean.startswith('```'):
            deck_response_clean = deck_response_clean[3:]
        if deck_response_clean.endswith('```'):
            deck_response_clean = deck_response_clean[:-3]
        
        parsed_deck = json.loads(deck_response_clean.strip())
        
        # Ensure we have exactly 10 slides
        if len(parsed_deck) == 10:
            state.pitch_deck = parsed_deck
        else:
            # Fallback if wrong number of slides
            logging.warning(f"Expected 10 slides, got {len(parsed_deck)}")
            state.pitch_deck = parsed_deck[:10] if len(parsed_deck) > 10 else parsed_deck
            
    except Exception as e:
        logging.error(f"Failed to parse pitch deck: {e}")
        # Fallback deck structure
        state.pitch_deck = [
            {
                "slide_number": 1,
                "headline": state.repo_data.get('repo_name', 'Product'),
                "content": [state.ground_truth.get('one_line_summary', 'Innovative solution'), "Open source project", f"{state.repo_data.get('stars', 0):,} GitHub stars"],
                "visual_suggestion": "Product logo centered with clean background"
            },
            {
                "slide_number": 2,
                "headline": "Problem",
                "content": [state.ground_truth.get('core_problem', 'Technical challenge'), "Significant market need", "High cost of current solutions"],
                "visual_suggestion": "Problem icons with cost indicators"
            }
        ]


async def generate_pitch_script(state: PitchUpState, api_key: str):
    """Step 5: Generate 3-minute spoken pitch script with specific structure"""
    script_chat = LlmChat(
        api_key=api_key,
        session_id=f"script-{state.repo_data['repo_name']}",
        system_message="You are a pitch coach. Create compelling 3-minute spoken pitch scripts."
    ).with_model("anthropic", "claude-sonnet-4-5-20250929")
    
    # Prepare slide headlines for reference
    slide_headlines = [slide.get('headline', '') for slide in state.pitch_deck]
    
    script_prompt = f"""Create a 3-minute spoken pitch script based on this pitch deck.

PRODUCT: {state.ground_truth.get('product_name', 'Product')}
TARGET USER: {state.ground_truth.get('target_user', 'Users')}

BUSINESS STORY:
{state.business_story}

PITCH DECK HEADLINES:
{chr(10).join([f"{i+1}. {headline}" for i, headline in enumerate(slide_headlines)])}

TRACTION:
- {state.repo_data.get('stars', 0):,} GitHub stars
- {state.repo_data.get('forks', 0):,} forks

Create a 3-minute spoken pitch (approximately 450 words) with this EXACT structure:

INTRO (30 seconds / ~75 words):
- Start with a compelling hook or story
- Introduce the problem vividly
- Set up why this matters

EXPLANATION (2 minutes / ~300 words):
- Explain the solution and how it works
- Share product capabilities and use cases
- Highlight traction and market validation
- Address why this wins over alternatives
- Build momentum toward the ask

CLOSING (30 seconds / ~75 words):
- State the ask clearly
- Paint the vision of what you'll build
- End with a memorable call to action

TONE REQUIREMENTS:
- Conversational (like talking to a friend, not reading slides)
- Confident (you believe in this, show conviction)
- Non-technical (avoid jargon, use business language)
- Storytelling (weave narrative, not bullet points)
- Natural transitions between sections

ADDITIONAL GUIDELINES:
- Write for spoken delivery, not reading
- Use contractions (we're, it's, that's)
- Include rhetorical questions
- Reference specific numbers and examples
- Build energy toward the closing
- Make it memorable

Output ONLY the script text. No labels, no section headers, just the flowing narrative."""
    
    script_message = UserMessage(text=script_prompt)
    state.pitch_script = await script_chat.send_message(script_message)


async def generate_architecture_diagram(state: PitchUpState, api_key: str):
    """Step 5: Generate high-level system architecture diagram"""
    arch_chat = LlmChat(
        api_key=api_key,
        session_id=f"arch-{state.repo_data['repo_name']}",
        system_message="You are a system architect. Create clear, high-level Mermaid diagrams."
    ).with_model("anthropic", "claude-sonnet-4-5-20250929")
    
    # Use structured ground_truth
    product_context = f"""Product: {state.ground_truth.get('product_name', 'Unknown')}
Summary: {state.ground_truth.get('one_line_summary', '')}
Primary Use Case: {state.ground_truth.get('primary_use_case', '')}
Language: {state.repo_data.get('language', 'Unknown')}
Key Features: {', '.join(state.ground_truth.get('key_features', [])[:3])}"""
    
    arch_prompt = f"""Create a high-level system architecture diagram in Mermaid syntax.

{product_context}

STRICT RULES:
- Do NOT guess internal logic or implementation details
- Use ONLY these four component types:
  1. Frontend (user-facing interface)
  2. Backend (server/API layer)
  3. Database (data storage)
  4. External APIs (third-party services)
- Show data flow between components with arrows
- Keep it simple and high-level
- Focus on system boundaries, not internal workings

Example structure:
```
graph TD
    A[Frontend] -->|API Requests| B[Backend]
    B -->|Query/Store| C[Database]
    B -->|Fetch Data| D[External APIs]
    D -->|Response| B
    B -->|JSON Response| A
```

Generate a Mermaid flowchart (graph TD) for this product.
Return ONLY the Mermaid code, starting with 'graph TD', nothing else."""
    
    arch_message = UserMessage(text=arch_prompt)
    architecture_diagram = await arch_chat.send_message(arch_message)
    
    # Clean up mermaid code
    architecture_clean = architecture_diagram.strip()
    if architecture_clean.startswith('```mermaid'):
        architecture_clean = architecture_clean[10:]
    if architecture_clean.startswith('```'):
        architecture_clean = architecture_clean[3:]
    if architecture_clean.endswith('```'):
        architecture_clean = architecture_clean[:-3]
    
    state.architecture_diagram = architecture_clean.strip()
    
    arch_message = UserMessage(text=arch_prompt)
    architecture_diagram = await arch_chat.send_message(arch_message)
    
    # Clean up mermaid code
    architecture_clean = architecture_diagram.strip()
    if architecture_clean.startswith('```mermaid'):
        architecture_clean = architecture_clean[10:]
    if architecture_clean.startswith('```'):
        architecture_clean = architecture_clean[3:]
    if architecture_clean.endswith('```'):
        architecture_clean = architecture_clean[:-3]
    
    state.architecture_diagram = architecture_clean.strip()


async def generate_qa_preparation(state: PitchUpState, api_key: str):
    """Step 6: Generate Q&A preparation based on pitch content"""
    qa_chat = LlmChat(
        api_key=api_key,
        session_id=f"qa-{state.repo_data['repo_name']}",
        system_message="You are a pitch coach. Prepare founders for investor Q&A sessions."
    ).with_model("anthropic", "claude-sonnet-4-5-20250929")
    
    # Prepare context
    import json
    ground_truth_json = json.dumps(state.ground_truth, indent=2)
    
    qa_prompt = f"""Based on this pitch, prepare the founder for investor Q&A.

PRODUCT UNDERSTANDING:
{ground_truth_json}

BUSINESS STORY:
{state.business_story}

TRACTION:
- {state.repo_data.get('stars', 0):,} GitHub stars
- {state.repo_data.get('forks', 0):,} forks

Generate Q&A preparation covering likely investor questions.

Return as JSON with this structure:
{{
  "tough_questions": [
    {{
      "question": "Specific investor question",
      "suggested_answer": "How to answer confidently",
      "key_points": ["Point 1", "Point 2", "Point 3"],
      "estimated_time": "30-60 seconds"
    }}
  ],
  "objections": [
    {{
      "objection": "Likely investor concern",
      "response": "How to address it",
      "evidence": "Supporting data or example",
      "estimated_time": "45-90 seconds"
    }}
  ],
  "follow_up_topics": [
    "Topic investors might want to explore deeper"
  ]
}}

Include 5 tough questions, 3 objections, and 5 follow-up topics.

For timing estimates:
- Simple factual questions: 30-45 seconds
- Complex strategic questions: 60-90 seconds
- Objections needing evidence: 60-120 seconds

Focus on:
- Business model viability
- Market size and competition
- Technical moat
- Go-to-market strategy
- Team and execution risk
- Unit economics

Return ONLY the JSON, nothing else."""
    
    qa_message = UserMessage(text=qa_prompt)
    qa_response = await qa_chat.send_message(qa_message)
    
    # Parse Q&A response
    import json
    try:
        qa_clean = qa_response.strip()
        if qa_clean.startswith('```json'):
            qa_clean = qa_clean[7:]
        if qa_clean.startswith('```'):
            qa_clean = qa_clean[3:]
        if qa_clean.endswith('```'):
            qa_clean = qa_clean[:-3]
        
        state.quality_notes = state.quality_notes or {}
        state.quality_notes['qa_preparation'] = json.loads(qa_clean.strip())
        
    except Exception as e:
        logging.error(f"Failed to parse Q&A preparation: {e}")
        # Fallback Q&A
        state.quality_notes = state.quality_notes or {}
        state.quality_notes['qa_preparation'] = {
            "tough_questions": [
                {
                    "question": "What's your defensibility?",
                    "suggested_answer": "Focus on community and ecosystem",
                    "key_points": ["Network effects", "Switching costs", "Brand recognition"]
                }
            ],
            "objections": [
                {
                    "objection": "This is open source, how do you monetize?",
                    "response": "Enterprise support and managed services",
                    "evidence": "RedHat model proven successful"
                }
            ],
            "follow_up_topics": ["Revenue model", "Sales strategy", "Team composition"]
        }


async def review_pitch_quality(state: PitchUpState, api_key: str):
    """Step 7: Final AI review of pitch deck and script for quality"""
    review_chat = LlmChat(
        api_key=api_key,
        session_id=f"review-{state.repo_data['repo_name']}",
        system_message="You are a pitch deck reviewer. Identify issues without rewriting content."
    ).with_model("anthropic", "claude-sonnet-4-5-20250929")
    
    # Prepare content for review (limit data sent to AI)
    import json
    # Only send first 5 slides to avoid token limits
    deck_content = json.dumps(state.pitch_deck[:5], indent=2)
    
    review_prompt = f"""Review this pitch deck and script for quality issues.

PITCH DECK (first 5 slides):
{deck_content}

PITCH SCRIPT (first 800 chars):
{state.pitch_script[:800]}...

PRODUCT UNDERSTANDING:
- Product: {state.ground_truth.get('product_name')}
- Core Problem: {state.ground_truth.get('core_problem')}
- Target User: {state.ground_truth.get('target_user')}

Check for THREE types of issues:

1. LOGICAL CONSISTENCY
   - Does the solution actually address the stated problem?
   - Are claims consistent across slides?
   - Does the ask match the roadmap?
   - Are use cases aligned with target users?

2. OVERSTATED CLAIMS
   - Unsubstantiated market size numbers
   - Exaggerated competitive advantages
   - Unrealistic projections
   - Buzzwords without backing

3. PROBLEM-SOLUTION MISMATCH
   - Problem is vague but solution is specific
   - Solution addresses different problem than stated
   - Target user doesn't match problem description
   - Features don't solve the pain points

Return as JSON:
{{
  "logical_consistency": [
    {{
      "issue": "Specific inconsistency found",
      "location": "Slide X or Script",
      "severity": "high/medium/low",
      "suggestion": "How to fix it"
    }}
  ],
  "overstated_claims": [
    {{
      "claim": "Specific claim that's too strong",
      "location": "Slide X",
      "severity": "high/medium/low",
      "suggestion": "More realistic alternative"
    }}
  ],
  "problem_solution_mismatch": [
    {{
      "issue": "Specific mismatch",
      "severity": "high/medium/low",
      "suggestion": "How to align better"
    }}
  ],
  "overall_assessment": "Brief 2-3 sentence summary",
  "strengths": ["What works well"],
  "priority_fixes": ["Most important issues to address first"]
}}

Be honest and specific. If something is good, say so. Focus on meaningful issues, not nitpicks.

Return ONLY the JSON, nothing else."""
    
    review_message = UserMessage(text=review_prompt)
    review_response = await review_chat.send_message(review_message)
    
    # Parse review response
    import json
    try:
        review_clean = review_response.strip()
        if review_clean.startswith('```json'):
            review_clean = review_clean[7:]
        if review_clean.startswith('```'):
            review_clean = review_clean[3:]
        if review_clean.endswith('```'):
            review_clean = review_clean[:-3]
        
        state.quality_notes = state.quality_notes or {}
        state.quality_notes['pitch_review'] = json.loads(review_clean.strip())
        
    except Exception as e:
        logging.error(f"Failed to parse pitch review: {e}")
        # Fallback review
        state.quality_notes = state.quality_notes or {}
        state.quality_notes['pitch_review'] = {
            "logical_consistency": [],
            "overstated_claims": [],
            "problem_solution_mismatch": [],
            "overall_assessment": "Review completed with parsing issues",
            "strengths": ["Content generated successfully"],
            "priority_fixes": []
        }


async def add_quality_notes(state: PitchUpState):
    """Add quality assessment notes to the state"""
    if not state.quality_notes:
        state.quality_notes = {}
    
    state.quality_notes.update({
        "deck_slide_count": len(state.pitch_deck) if state.pitch_deck else 0,
        "script_word_count": len(state.pitch_script.split()) if state.pitch_script else 0,
        "has_architecture": bool(state.architecture_diagram),
        "repo_stars": state.repo_data.get("stars", 0) if state.repo_data else 0,
        "generation_complete": all([
            state.repo_data,
            state.business_story,
            state.pitch_deck,
            state.pitch_script,
            state.architecture_diagram
        ])
    })
# API Routes
@api_router.get("/")
async def root():
    return {"message": "PitchUpAI API"}

@api_router.post("/generate", response_model=dict)
async def generate_pitch(request: GenerateRequest):
    """
    OPTIMIZED: Generate only pitch deck initially for speed.
    
    FAST INITIAL GENERATION:
    1. Fetch GitHub Data (HTTP call)
    2. Repo Understanding (AI) - analyzes repo as product
    3. Business Framing (AI) - converts to business language
    4. Pitch Deck (AI) - creates 10-slide deck
    
    Script and Architecture are generated on-demand when user opens those tabs.
    State is cached for reuse across lazy-loaded sections.
    """
    try:
        # Initialize shared state
        state = PitchUpState()
        
        # Get API key
        api_key = os.environ.get('EMERGENT_LLM_KEY', '')
        if not api_key:
            raise HTTPException(status_code=500, detail="API key not configured")
        
        # ===== STEP 1: Fetch GitHub Data (HTTP call, not AI) =====
        logging.info(f"Step 1/4: Fetching GitHub repository data for {request.repo_url}")
        success = await fetch_github_repo_info(request.repo_url, state)
        if not success or not state.repo_data:
            raise HTTPException(status_code=400, detail="Failed to fetch repository information")
        logging.info(f"✓ Step 1 complete: Fetched {len(state.repo_data['readme'])} chars README")
        
        # Store user's project explanation if provided
        if request.project_explanation:
            state.project_explanation = request.project_explanation
        
        # ===== STEP 2: Repo Understanding (AI) =====
        # WAITS for Step 1 to complete
        logging.info("Step 2/4: Running AI - Repo Understanding (analyzing as product, not code)")
        try:
            await retry_on_error(analyze_repo_understanding, state, api_key)
            logging.info(f"✓ Step 2 complete: Product = {state.ground_truth.get('product_name', 'Unknown')}")
        except Exception as e:
            error_msg = create_friendly_error("Repo Understanding", e)
            raise HTTPException(status_code=503, detail=error_msg)
        
        # ===== STEP 3: Business Framing (AI) =====
        # WAITS for Step 2 (needs ground_truth)
        logging.info("Step 3/4: Running AI - Business Framing (user pain, solution failures, product impact)")
        try:
            await retry_on_error(generate_business_story, state, api_key)
            logging.info(f"✓ Step 3 complete: Generated {len(state.business_story)} char business story")
        except Exception as e:
            error_msg = create_friendly_error("Business Story", e)
            raise HTTPException(status_code=503, detail=error_msg)
        
        # ===== STEP 4: Pitch Deck (AI) =====
        # WAITS for Step 3 (needs business_story and ground_truth)
        logging.info("Step 4/4: Running AI - Pitch Deck (10 slides with visual suggestions)")
        try:
            await retry_on_error(generate_pitch_deck, state, api_key)
            logging.info(f"✓ Step 4 complete: Generated {len(state.pitch_deck)} slides")
        except Exception as e:
            error_msg = create_friendly_error("Pitch Deck", e)
            raise HTTPException(status_code=503, detail=error_msg)
        
        # ===== CACHE STATE FOR LAZY LOADING =====
        # Store in cache so script/architecture can reuse ground_truth
        pitch_cache[request.repo_url] = state
        logging.info(f"✓ Cached state for {request.repo_url}")
        
        # Return initial generation (deck only)
        return {
            "status": "success",
            "repo_info": state.repo_data,
            "ground_truth": state.ground_truth,
            "project_explanation": state.project_explanation,
            "business_story": state.business_story,
            "pitch_deck": state.pitch_deck,
            "pitch_script": None,  # Generated on-demand
            "architecture_diagram": None,  # Generated on-demand
            "quality_notes": None  # Skip for speed
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logging.error(f"Generation error at step: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to generate pitch: {str(e)}")


# ===== LAZY LOADING ENDPOINTS =====
class LazyLoadRequest(BaseModel):
    repo_url: str

@api_router.post("/generate-script", response_model=dict)
async def lazy_generate_script(request: LazyLoadRequest):
    """
    LAZY LOAD: Generate pitch script on-demand when user opens Script tab.
    Reuses cached ground_truth and business_story for speed.
    """
    try:
        # Check if we have cached state
        if request.repo_url not in pitch_cache:
            raise HTTPException(
                status_code=400, 
                detail="No cached data found. Please generate pitch deck first."
            )
        
        state = pitch_cache[request.repo_url]
        
        # If script already generated, return it
        if state.pitch_script:
            logging.info(f"Returning cached script for {request.repo_url}")
            return {
                "status": "success",
                "pitch_script": state.pitch_script
            }
        
        # Generate script
        api_key = os.environ.get('EMERGENT_LLM_KEY', '')
        if not api_key:
            raise HTTPException(status_code=500, detail="API key not configured")
        
        logging.info(f"Lazy loading: Generating pitch script for {request.repo_url}")
        try:
            await retry_on_error(generate_pitch_script, state, api_key)
            logging.info(f"✓ Script generated: {len(state.pitch_script)} chars")
        except Exception as e:
            error_msg = create_friendly_error("Pitch Script", e)
            raise HTTPException(status_code=503, detail=error_msg)
        
        # Update cache
        pitch_cache[request.repo_url] = state
        
        return {
            "status": "success",
            "pitch_script": state.pitch_script
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logging.error(f"Script generation error: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to generate script: {str(e)}")


@api_router.post("/generate-architecture", response_model=dict)
async def lazy_generate_architecture(request: LazyLoadRequest):
    """
    LAZY LOAD: Generate architecture diagram on-demand when user opens Architecture tab.
    Reuses cached ground_truth for speed.
    """
    try:
        # Check if we have cached state
        if request.repo_url not in pitch_cache:
            raise HTTPException(
                status_code=400, 
                detail="No cached data found. Please generate pitch deck first."
            )
        
        state = pitch_cache[request.repo_url]
        
        # If architecture already generated, return it
        if state.architecture_diagram:
            logging.info(f"Returning cached architecture for {request.repo_url}")
            return {
                "status": "success",
                "architecture_diagram": state.architecture_diagram
            }
        
        # Generate architecture
        api_key = os.environ.get('EMERGENT_LLM_KEY', '')
        if not api_key:
            raise HTTPException(status_code=500, detail="API key not configured")
        
        logging.info(f"Lazy loading: Generating architecture for {request.repo_url}")
        try:
            await retry_on_error(generate_architecture_diagram, state, api_key)
            logging.info(f"✓ Architecture generated: {len(state.architecture_diagram)} chars")
        except Exception as e:
            error_msg = create_friendly_error("Architecture Diagram", e)
            raise HTTPException(status_code=503, detail=error_msg)
        
        # Update cache
        pitch_cache[request.repo_url] = state
        
        return {
            "status": "success",
            "architecture_diagram": state.architecture_diagram
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logging.error(f"Architecture generation error: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to generate architecture: {str(e)}")


# Individual regeneration endpoints
class RegenerateRequest(BaseModel):
    ground_truth: dict
    business_story: Optional[str] = None
    pitch_deck: Optional[list] = None

@api_router.post("/regenerate/deck")
async def regenerate_deck(request: RegenerateRequest):
    """Regenerate only pitch deck using existing ground_truth and business_story"""
    try:
        state = PitchUpState()
        state.ground_truth = request.ground_truth
        state.business_story = request.business_story or ""
        state.repo_data = {"repo_name": request.ground_truth.get("product_name", "Product")}
        
        api_key = os.environ.get('EMERGENT_LLM_KEY', '')
        
        try:
            await retry_on_error(generate_pitch_deck, state, api_key)
        except Exception as e:
            error_msg = create_friendly_error("Pitch Deck", e)
            raise HTTPException(status_code=503, detail=error_msg)
        
        return {"status": "success", "pitch_deck": state.pitch_deck}
    except HTTPException:
        raise
    except Exception as e:
        logging.error(f"Deck regeneration error: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@api_router.post("/regenerate/script")
async def regenerate_script(request: RegenerateRequest):
    """Regenerate only pitch script using existing ground_truth and pitch_deck"""
    try:
        state = PitchUpState()
        state.ground_truth = request.ground_truth
        state.business_story = request.business_story or ""
        state.pitch_deck = request.pitch_deck or []
        state.repo_data = {"repo_name": request.ground_truth.get("product_name", "Product"), "stars": 0, "forks": 0}
        
        api_key = os.environ.get('EMERGENT_LLM_KEY', '')
        
        try:
            await retry_on_error(generate_pitch_script, state, api_key)
        except Exception as e:
            error_msg = create_friendly_error("Pitch Script", e)
            raise HTTPException(status_code=503, detail=error_msg)
        
        return {"status": "success", "pitch_script": state.pitch_script}
    except HTTPException:
        raise
    except Exception as e:
        logging.error(f"Script regeneration error: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@api_router.post("/regenerate/architecture")
async def regenerate_architecture(request: RegenerateRequest):
    """Regenerate only architecture diagram using existing ground_truth"""
    try:
        state = PitchUpState()
        state.ground_truth = request.ground_truth
        state.repo_data = {
            "repo_name": request.ground_truth.get("product_name", "Product"),
            "language": request.ground_truth.get("primary_use_case", "")
        }
        
        api_key = os.environ.get('EMERGENT_LLM_KEY', '')
        
        try:
            await retry_on_error(generate_architecture_diagram, state, api_key)
        except Exception as e:
            error_msg = create_friendly_error("Architecture Diagram", e)
            raise HTTPException(status_code=503, detail=error_msg)
        
        return {"status": "success", "architecture_diagram": state.architecture_diagram}
    except HTTPException:
        raise
    except Exception as e:
        logging.error(f"Architecture regeneration error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# Include the router in the main app
app.include_router(api_router)

app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=os.environ.get('CORS_ORIGINS', '*').split(','),
    allow_methods=["*"],
    allow_headers=["*"],
)

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

@app.on_event("shutdown")
async def shutdown_db_client():
    if client:
        client.close()
