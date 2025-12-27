# PitchUpAI - Shared State Architecture

## Overview
PitchUpAI now uses a global shared state object (`PitchUpState`) that flows through all AI generation steps. This provides better data flow, traceability, and enables future enhancements.

## State Structure

```python
class PitchUpState(BaseModel):
    repo_data: Optional[Dict[str, Any]] = None
    ground_truth: Optional[str] = None
    business_story: Optional[str] = None
    pitch_deck: Optional[List[Dict[str, Any]]] = None
    pitch_script: Optional[str] = None
    architecture_diagram: Optional[str] = None
    quality_notes: Optional[Dict[str, Any]] = None
```

## Data Flow

### 1. Repository Analysis
**Function:** `fetch_github_repo_info(repo_url, state)`
- Fetches repo data from GitHub API
- **Writes to state:**
  - `repo_data`: Contains owner, repo_name, readme, description, language, topics, stars, url
  - `ground_truth`: Summary of repository information

### 2. Business Story Generation
**Function:** `generate_business_story(state, api_key)`
- **Reads from state:** `ground_truth`
- **Writes to state:** `business_story`
- Analyzes problem, target users, value proposition, market opportunity

### 3. Pitch Deck Generation
**Function:** `generate_pitch_deck(state, api_key)`
- **Reads from state:** `business_story`, `repo_data`
- **Writes to state:** `pitch_deck`
- Creates 8 slides: Problem, Solution, Product, Market, Business Model, Traction, Competition, Ask

### 4. Pitch Script Generation
**Function:** `generate_pitch_script(state, api_key)`
- **Reads from state:** `business_story`, `repo_data`
- **Writes to state:** `pitch_script`
- Creates 3-minute conversational pitch script (~450 words)

### 5. Architecture Diagram Generation
**Function:** `generate_architecture_diagram(state, api_key)`
- **Reads from state:** `ground_truth`, `repo_data`
- **Writes to state:** `architecture_diagram`
- Generates Mermaid flowchart syntax

### 6. Quality Assessment
**Function:** `add_quality_notes(state)`
- **Reads from state:** All fields
- **Writes to state:** `quality_notes`
- Captures metrics:
  - `deck_slide_count`: Number of slides generated
  - `script_word_count`: Word count of pitch script
  - `has_architecture`: Boolean indicating diagram presence
  - `repo_stars`: GitHub stars count
  - `generation_complete`: Boolean indicating all steps completed

## Benefits of Shared State

1. **Clear Data Flow:** Each function explicitly declares what it reads and writes
2. **Traceability:** Complete audit trail of the generation process
3. **Quality Monitoring:** Built-in quality assessment at the end
4. **Extensibility:** Easy to add new AI steps or data transformations
5. **Debugging:** Can inspect state at any point in the pipeline
6. **Future Features:** Enables:
   - Caching intermediate results
   - Partial regeneration (e.g., only regenerate script)
   - A/B testing different prompts
   - User feedback loops
   - State persistence for history

## API Response Structure

The `/api/generate` endpoint returns the complete state:

```json
{
  "status": "success",
  "repo_info": { ... },
  "ground_truth": "...",
  "business_story": "...",
  "pitch_deck": [ ... ],
  "pitch_script": "...",
  "architecture_diagram": "...",
  "quality_notes": { ... }
}
```

## Example Quality Notes

```json
{
  "deck_slide_count": 8,
  "script_word_count": 470,
  "has_architecture": true,
  "repo_stars": 28000,
  "generation_complete": true
}
```

## Future Enhancements

With this architecture, we can easily add:
- **Validation Step:** Check quality before returning
- **Refinement Loop:** Iterate on weak sections
- **Multi-Model Support:** Compare outputs from different AI models
- **User Preferences:** Store user-selected tone, style, length
- **Version History:** Track multiple generations for same repo
- **Collaborative Editing:** Allow manual refinement of each section
