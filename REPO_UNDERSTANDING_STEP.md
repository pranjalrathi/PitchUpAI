# Repo Understanding AI Step

## Overview
After fetching GitHub repository data, PitchUpAI runs an AI analysis step called "Repo Understanding" that analyzes the repository as a **PRODUCT, not code**. This creates a structured foundation for all subsequent AI generation steps.

## Step Position in Pipeline

```
1. Fetch GitHub Data (repo_data)
2. → Repo Understanding (AI) → ground_truth ✓ NEW STEP
3. → Business Story (AI) → business_story
4. → Pitch Deck (AI) → pitch_deck
5. → Pitch Script (AI) → pitch_script
6. → Architecture Diagram (AI) → architecture_diagram
7. → Quality Notes → quality_notes
```

## AI Prompt

The exact prompt used:

```
You are a startup analyst.
Analyze the GitHub repository as a PRODUCT, not code.

[Repository context: README, folder structure, dependencies]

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
```

## Output Structure

Stored in `pitchup_state.ground_truth` as structured JSON:

```json
{
  "product_name": "Axios",
  "one_line_summary": "A promise-based HTTP client library for making API requests in JavaScript applications",
  "target_user": "Web and Node.js developers who need to make HTTP requests",
  "core_problem": "Developers need a reliable, consistent way to make HTTP requests across both browser and server environments",
  "key_features": [
    "Works in both browser and Node.js with the same API",
    "Promise-based interface for async HTTP requests",
    "Automatic request/response data transformation",
    "Request and response interceptors",
    "XSRF protection and request cancellation"
  ],
  "primary_use_case": "Making REST API calls from frontend or backend with simple, consistent interface",
  "confidence_level": "high"
}
```

## Input Context

The AI receives:
- Repository name and owner
- Description from GitHub
- Primary language
- Stars and forks count
- README content (first 2000 chars)
- Top-level folder structure
- Presence of dependency files (package.json, requirements.txt, pyproject.toml)

## Benefits

### 1. Product-First Analysis
- Focuses on **what** the product does, not **how** it's built
- Identifies target users and core problems
- Conservative approach avoids exaggeration

### 2. Structured Data
- JSON format enables precise downstream usage
- Other AI steps can reference specific fields
- Quality assessment becomes measurable

### 3. Confidence Scoring
- AI indicates certainty (high/medium/low)
- Helps identify when more information is needed
- Flags ambiguous or unclear repositories

### 4. Better Downstream Generation
All subsequent AI steps now have:
- Clear product positioning
- Identified target audience
- Specific features to highlight
- Core problem to emphasize

## Example Outputs

### Lodash (High Confidence)
```json
{
  "product_name": "Lodash",
  "one_line_summary": "Modern JavaScript utility library delivering modularity, performance, & extras",
  "target_user": "JavaScript developers building applications",
  "core_problem": "Developers waste time writing repetitive utility code",
  "key_features": [
    "Comprehensive utility functions for common tasks",
    "Modular architecture for tree-shaking",
    "Performance-optimized implementations",
    "Consistent behavior across environments"
  ],
  "primary_use_case": "Simplifying common JavaScript development tasks",
  "confidence_level": "high"
}
```

### Chalk (High Confidence)
```json
{
  "product_name": "Chalk",
  "one_line_summary": "Terminal string styling library with colors and formatting",
  "target_user": "CLI tool developers and terminal application builders",
  "core_problem": "Terminal text is monochrome and difficult to read",
  "key_features": [
    "Simple API for coloring terminal output",
    "Supports 256 colors and RGB",
    "Nested styles and auto-detection",
    "Works across platforms"
  ],
  "primary_use_case": "Making CLI output readable and professional",
  "confidence_level": "high"
}
```

## Error Handling

If JSON parsing fails:
```json
{
  "product_name": "[repo_name]",
  "one_line_summary": "[GitHub description or 'GitHub repository']",
  "target_user": "Developers",
  "core_problem": "Technical challenge",
  "key_features": ["Open source", "Community-driven"],
  "primary_use_case": "Software development",
  "confidence_level": "low",
  "parse_error": "[error message]"
}
```

## Impact on Generation Quality

### Before Repo Understanding
- AI had to infer product purpose from raw data
- Pitch decks were generic and code-focused
- Inconsistent interpretation across generation steps

### After Repo Understanding
- Clear product positioning from the start
- Pitch decks focus on business value
- Consistent messaging across deck, script, and architecture
- Higher quality, more investor-ready output

## Usage in Downstream Steps

### Business Story Generation
Reads: `ground_truth.product_name`, `target_user`, `core_problem`, `key_features`

### Pitch Deck Generation
Reads: All fields to structure 8 slides consistently

### Pitch Script Generation
Reads: `one_line_summary`, `primary_use_case` for compelling narrative

### Architecture Diagram
Reads: `product_name`, `primary_use_case` for relevant system design

## Configuration

- **Model**: Claude Sonnet 4.5 (anthropic)
- **Temperature**: Default (balanced creativity)
- **Max Tokens**: Sufficient for structured JSON response
- **Retry**: Falls back to simple structure if parsing fails

## Future Enhancements

Potential improvements:
- [ ] Add competitor analysis field
- [ ] Include market size estimation
- [ ] Identify monetization opportunities
- [ ] Suggest pricing models
- [ ] Analyze GitHub activity for traction metrics
