# Data Size Limits and AI Token Management

## Overview
PitchUpAI implements strict size limits on all data sent to AI models to ensure fast processing, avoid token limits, and reduce API costs.

## File Size Limits

### GitHub Data Fetching

| File Type | Fetch Limit | Purpose |
|-----------|-------------|---------|
| README.md | 3,000 chars | Repository overview and features |
| package.json | 2,000 chars | Node.js dependencies |
| requirements.txt | 1,500 chars | Python dependencies |
| pyproject.toml | 1,500 chars | Modern Python config |
| Folder structure | 100 items | Project organization |

**Rationale:**
- README: 3,000 characters captures essential information without full documentation
- Dependencies: Lists often have 50-100 packages; 1,500-2,000 chars covers most
- Folder structure: 100 items shows main project layout without overwhelming detail

### Data Sent to AI Models

| AI Step | Data Sent | Limit |
|---------|-----------|-------|
| Repo Understanding | README excerpt | 1,500 chars |
| Repo Understanding | Folder structure | Top 20 items |
| Business Story | Full ground_truth | ~500 chars |
| Pitch Deck | Full context | ~2,000 chars |
| Pitch Script | Full context | ~2,000 chars |
| Architecture | Limited context | ~1,000 chars |
| Q&A Prep | Full context | ~2,000 chars |
| **Pitch Review** | **Deck** | **First 5 slides only** |
| **Pitch Review** | **Script** | **First 800 chars only** |

**Key Points:**
- ✓ Repository Understanding uses minimal data (1,500 char README)
- ✓ Ground truth is compact structured data (~500 chars)
- ✓ Review step uses samples, not full content
- ✓ No raw file contents sent to AI after initial processing

## Token Budget

### Estimated Token Usage per AI Step

| Step | Input Tokens | Output Tokens | Total |
|------|--------------|---------------|-------|
| Repo Understanding | ~800 | ~400 | ~1,200 |
| Business Story | ~1,000 | ~600 | ~1,600 |
| Pitch Deck | ~1,500 | ~1,000 | ~2,500 |
| Pitch Script | ~1,500 | ~600 | ~2,100 |
| Architecture | ~800 | ~300 | ~1,100 |
| Q&A Preparation | ~1,200 | ~1,500 | ~2,700 |
| Pitch Review | ~1,000 | ~800 | ~1,800 |

**Total per full generation:** ~13,000 tokens (~$0.02-0.05 depending on model)

### Selective Regeneration Token Usage

| Regeneration | Input Tokens | Output Tokens | Total |
|--------------|--------------|---------------|-------|
| Deck only | ~1,500 | ~1,000 | ~2,500 |
| Script only | ~1,500 | ~600 | ~2,100 |
| Architecture only | ~800 | ~300 | ~1,100 |

**Savings:** Regenerating individual sections uses 80-90% fewer tokens than full pipeline

## Implementation Details

### 1. Fetching Stage

```python
# README limited at fetch time
readme_content = readme_response.text[:3000]

# Dependencies limited at fetch time  
package_json_content = package_response.text[:2000]
requirements_txt_content = requirements_response.text[:1500]
```

### 2. Storage Stage

All limits preserved in `repo_data`:
```python
state.repo_data = {
    "readme": readme_content,  # Already 3000 chars max
    "package_json": package_json_content,  # Already 2000 chars max
    # ...
}
```

### 3. AI Processing Stage

Further limits applied when sending to AI:
```python
# Repo Understanding
repo_context = f"""
README (first 1500 chars):
{state.repo_data['readme'][:1500]}

Folder Structure (top 20 items):
{', '.join([...state.repo_data['folder_structure'][:20]])}
"""
```

### 4. Review Stage (Heaviest Limits)

```python
# Only review sample of content
deck_content = json.dumps(state.pitch_deck[:5], indent=2)  # First 5 slides
script_preview = state.pitch_script[:800]  # First 800 chars
```

## Benefits

### 1. Performance
- Fast AI responses (< 10 seconds per step)
- No timeout errors
- Consistent generation speed

### 2. Cost Efficiency
- ~13K tokens per full generation
- ~2K tokens per selective regeneration
- 80% cost reduction on regenerations

### 3. Reliability
- No token limit errors
- Stable API calls
- Predictable behavior

### 4. Quality
- AI focuses on essential information
- Less noise in prompts
- More consistent outputs

## Examples

### Large Repository (100K+ stars)

**Without Limits:**
- README: 50,000 chars → Token limit error
- package.json: 10,000 chars → Slow processing
- Total: 60K+ chars → System breaks

**With Limits:**
- README: 3,000 chars → Fast processing
- package.json: 2,000 chars → Efficient
- Total: 5K chars → System works perfectly

### Typical Repository (1K-10K stars)

**Data Collected:**
- README: 2,500 chars (under limit)
- package.json: 1,200 chars (under limit)
- Folder structure: 45 items (under limit)

**AI Processing:**
- All data fits comfortably
- Fast generation
- High quality output

## Monitoring

### Check if limits are working:
```python
# In fetch_github_repo_info
logging.info(f"README length: {len(readme_content)}")  # Should be ≤ 3000
logging.info(f"Folder items: {len(folder_structure)}")  # Should be ≤ 100
```

### Warning signs limits are too low:
- Truncated mid-sentence in README
- Missing key dependencies
- Incomplete folder structure for small repos

### Warning signs limits are too high:
- Slow AI responses (> 15 seconds)
- Token limit errors
- Inconsistent outputs

## Tuning Guidelines

### If you need to adjust limits:

**Increase limits when:**
- READMEs consistently truncated mid-feature description
- Missing critical dependencies
- Folder structure inadequate for understanding

**Decrease limits when:**
- AI responses taking > 15 seconds
- Hitting token limits
- API costs too high

### Recommended adjustments:
```python
# Conservative (fastest, cheapest)
README: 2,000 chars
package.json: 1,500 chars

# Balanced (current)
README: 3,000 chars
package.json: 2,000 chars

# Comprehensive (slower, more expensive)
README: 5,000 chars
package.json: 3,000 chars
```

## Trade-offs

| Aspect | Low Limits | High Limits |
|--------|------------|-------------|
| Speed | ⚡ Fast | 🐌 Slow |
| Cost | 💰 Cheap | 💸 Expensive |
| Reliability | ✅ Stable | ⚠️ Risky |
| Detail | 📝 Basic | 📚 Comprehensive |
| Quality | 🎯 Focused | 🌊 Overwhelmed |

**Current limits (3K README, 2K deps) hit the sweet spot for most repositories.**

## Future Enhancements

- [ ] Adaptive limits based on repo size
- [ ] Smart truncation (preserve important sections)
- [ ] Compression for frequently repeated patterns
- [ ] Caching of common dependencies
- [ ] Progressive loading (fetch more if needed)
