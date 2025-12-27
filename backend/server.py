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
    business_story: Optional[str] = None
    pitch_deck: Optional[List[Dict[str, Any]]] = None
    pitch_script: Optional[str] = None
    architecture_diagram: Optional[str] = None
    quality_notes: Optional[Dict[str, Any]] = None

# Models
class GenerateRequest(BaseModel):
    repo_url: str

class GenerateResponse(BaseModel):
    status: str
    step: str
    message: str
    data: Optional[dict] = None

# Helper function to fetch GitHub repo info
async def fetch_github_repo_info(repo_url: str, state: PitchUpState):
    """Fetch basic info about the GitHub repository and store in state"""
    try:
        # Parse repo URL to get owner and repo name
        parts = repo_url.rstrip('/').split('/')
        owner = parts[-2]
        repo_name = parts[-1]
        
        # Fetch README and file structure
        async with httpx.AsyncClient(timeout=30.0) as client:
            readme_url = f"https://api.github.com/repos/{owner}/{repo_name}/readme"
            response = await client.get(readme_url, headers={"Accept": "application/vnd.github.v3.raw"})
            readme_content = response.text if response.status_code == 200 else "No README found"
            
            # Get repo info
            repo_url_api = f"https://api.github.com/repos/{owner}/{repo_name}"
            repo_response = await client.get(repo_url_api)
            repo_info = repo_response.json() if repo_response.status_code == 200 else {}
        
        # Store in state
        state.repo_data = {
            "owner": owner,
            "repo_name": repo_name,
            "readme": readme_content[:3000],  # Limit README length
            "description": repo_info.get("description", ""),
            "language": repo_info.get("language", ""),
            "topics": repo_info.get("topics", []),
            "stars": repo_info.get("stargazers_count", 0),
            "url": repo_url
        }
        
        # Generate ground truth summary
        state.ground_truth = f"""Repository: {state.repo_data['repo_name']}
Owner: {state.repo_data['owner']}
Description: {state.repo_data['description']}
Primary Language: {state.repo_data['language']}
Topics: {', '.join(state.repo_data['topics'])}
Stars: {state.repo_data['stars']}
README Summary: {state.repo_data['readme'][:500]}..."""
        
        return True
    except Exception as e:
        logging.error(f"Error fetching repo info: {e}")
        return False

# AI Generation Functions
async def generate_business_story(state: PitchUpState, api_key: str):
    """Step 1: Generate business story from repo data"""
    story_chat = LlmChat(
        api_key=api_key,
        session_id=f"story-{state.repo_data['repo_name']}",
        system_message="You are a business analyst. Analyze repositories and extract their business value proposition."
    ).with_model("anthropic", "claude-sonnet-4-5-20250929")
    
    story_prompt = f"""Based on this repository information, create a compelling business story.

{state.ground_truth}

Analyze:
1. What problem does this solve?
2. Who are the target users?
3. What's the unique value proposition?
4. What's the market opportunity?

Provide a concise 2-3 paragraph business story that captures the essence of this project as a startup opportunity."""
    
    story_message = UserMessage(text=story_prompt)
    state.business_story = await story_chat.send_message(story_message)


async def generate_pitch_deck(state: PitchUpState, api_key: str):
    """Step 2: Generate 8-slide pitch deck using business story"""
    deck_chat = LlmChat(
        api_key=api_key,
        session_id=f"deck-{state.repo_data['repo_name']}",
        system_message="You are a startup pitch expert. Generate compelling pitch deck content."
    ).with_model("anthropic", "claude-sonnet-4-5-20250929")
    
    deck_prompt = f"""Based on this business story, create a 8-slide startup pitch deck.

Repository: {state.repo_data['repo_name']}
Business Story: {state.business_story}

Create exactly 8 slides with the following structure:
1. Problem
2. Solution
3. Product
4. Market
5. Business Model
6. Traction
7. Competition
8. Ask

For each slide, provide:
- title: (short title)
- content: (2-3 bullet points, concise)

Return as JSON array with this structure:
[
  {{"title": "Problem", "content": ["Point 1", "Point 2", "Point 3"]}},
  ...
]

Only return the JSON array, nothing else."""
    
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
        state.pitch_deck = json.loads(deck_response_clean.strip())
    except:
        state.pitch_deck = [
            {"title": "Pitch Deck", "content": ["Generated content available", "See full response", deck_response[:100]]}
        ]


async def generate_pitch_script(state: PitchUpState, api_key: str):
    """Step 3: Generate 3-minute pitch script using business story and deck"""
    script_chat = LlmChat(
        api_key=api_key,
        session_id=f"script-{state.repo_data['repo_name']}",
        system_message="You are a pitch coach. Create compelling 3-minute pitch scripts."
    ).with_model("anthropic", "claude-sonnet-4-5-20250929")
    
    script_prompt = f"""Create a compelling 3-minute pitch script for this startup.

Repository: {state.repo_data['repo_name']}
Business Story: {state.business_story}

The script should:
- Be exactly 3 minutes when spoken (approximately 450 words)
- Have a strong hook in the first 15 seconds
- Cover: Problem, Solution, Market, Traction, Team, Ask
- End with a clear call to action
- Be conversational and engaging

Provide only the script text, no additional formatting or labels."""
    
    script_message = UserMessage(text=script_prompt)
    state.pitch_script = await script_chat.send_message(script_message)


async def generate_architecture_diagram(state: PitchUpState, api_key: str):
    """Step 4: Generate Mermaid architecture diagram"""
    arch_chat = LlmChat(
        api_key=api_key,
        session_id=f"arch-{state.repo_data['repo_name']}",
        system_message="You are a system architect. Create clear Mermaid diagrams."
    ).with_model("anthropic", "claude-sonnet-4-5-20250929")
    
    arch_prompt = f"""Based on this repository, create a system architecture diagram in Mermaid syntax.

Repository: {state.repo_data['repo_name']}
Ground Truth: {state.ground_truth}

Create a flowchart showing:
- Main components/services
- Data flow
- External integrations
- User interactions

Use Mermaid flowchart syntax (graph TD). Make it clear and professional.
Return ONLY the Mermaid code, starting with 'graph TD' or 'graph LR', nothing else."""
    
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


async def add_quality_notes(state: PitchUpState):
    """Add quality assessment notes to the state"""
    state.quality_notes = {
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
    }
@api_router.get("/")
async def root():
    return {"message": "PitchUpAI API"}

@api_router.post("/generate", response_model=dict)
async def generate_pitch(request: GenerateRequest):
    """Generate pitch deck, script, and architecture diagram"""
    try:
        # Step 1: Analyze GitHub Repository
        repo_info = await fetch_github_repo_info(request.repo_url)
        if not repo_info:
            raise HTTPException(status_code=400, detail="Failed to fetch repository information")
        
        # Initialize Claude Sonnet 4.5
        api_key = os.environ.get('EMERGENT_LLM_KEY', '')
        if not api_key:
            raise HTTPException(status_code=500, detail="API key not configured")
        
        # Step 2: Generate Pitch Deck
        deck_chat = LlmChat(
            api_key=api_key,
            session_id=f"deck-{repo_info['repo_name']}",
            system_message="You are a startup pitch expert. Generate compelling pitch deck content."
        ).with_model("anthropic", "claude-sonnet-4-5-20250929")
        
        deck_prompt = f"""Based on this GitHub repository, create a 8-slide startup pitch deck.

Repository: {repo_info['repo_name']}
Description: {repo_info['description']}
Language: {repo_info['language']}
Topics: {', '.join(repo_info['topics'])}
README excerpt: {repo_info['readme'][:1000]}

Create exactly 8 slides with the following structure:
1. Problem
2. Solution
3. Product
4. Market
5. Business Model
6. Traction
7. Competition
8. Ask

For each slide, provide:
- title: (short title)
- content: (2-3 bullet points, concise)

Return as JSON array with this structure:
[
  {{"title": "Problem", "content": ["Point 1", "Point 2", "Point 3"]}},
  ...
]

Only return the JSON array, nothing else."""
        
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
            pitch_deck = json.loads(deck_response_clean.strip())
        except:
            pitch_deck = [
                {"title": "Pitch Deck", "content": ["Generated content available", "See full response", deck_response[:100]]}
            ]
        
        # Step 3: Generate Pitch Script
        script_chat = LlmChat(
            api_key=api_key,
            session_id=f"script-{repo_info['repo_name']}",
            system_message="You are a pitch coach. Create compelling 3-minute pitch scripts."
        ).with_model("anthropic", "claude-sonnet-4-5-20250929")
        
        script_prompt = f"""Create a compelling 3-minute pitch script for this startup based on the repository.

Repository: {repo_info['repo_name']}
Description: {repo_info['description']}
README excerpt: {repo_info['readme'][:800]}

The script should:
- Be exactly 3 minutes when spoken (approximately 450 words)
- Have a strong hook in the first 15 seconds
- Cover: Problem, Solution, Market, Traction, Team, Ask
- End with a clear call to action
- Be conversational and engaging

Provide only the script text, no additional formatting or labels."""
        
        script_message = UserMessage(text=script_prompt)
        pitch_script = await script_chat.send_message(script_message)
        
        # Step 4: Generate Architecture Diagram (Mermaid)
        arch_chat = LlmChat(
            api_key=api_key,
            session_id=f"arch-{repo_info['repo_name']}",
            system_message="You are a system architect. Create clear Mermaid diagrams."
        ).with_model("anthropic", "claude-sonnet-4-5-20250929")
        
        arch_prompt = f"""Based on this repository, create a system architecture diagram in Mermaid syntax.

Repository: {repo_info['repo_name']}
Description: {repo_info['description']}
Language: {repo_info['language']}
README excerpt: {repo_info['readme'][:800]}

Create a flowchart showing:
- Main components/services
- Data flow
- External integrations
- User interactions

Use Mermaid flowchart syntax (graph TD). Make it clear and professional.
Return ONLY the Mermaid code, starting with 'graph TD' or 'graph LR', nothing else."""
        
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
        
        return {
            "status": "success",
            "repo_info": repo_info,
            "pitch_deck": pitch_deck,
            "pitch_script": pitch_script.strip(),
            "architecture_diagram": architecture_clean.strip()
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logging.error(f"Generation error: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to generate pitch: {str(e)}")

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
