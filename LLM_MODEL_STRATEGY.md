# LLM Model Selection Strategy

## Overview
PitchUpAI uses the **Emergent Universal LLM Key** to access multiple AI models. The system strategically selects models based on task complexity and quality requirements.

## Current Model Usage

### API Key Configuration

```python
# Backend uses Emergent Universal LLM Key
api_key = os.environ.get('EMERGENT_LLM_KEY', '')

# This single key works with:
# - Claude (Anthropic)
# - GPT (OpenAI)  
# - Gemini (Google)
```

**Key Location:** `/app/backend/.env`
```
EMERGENT_LLM_KEY=sk-emergent-fCfE9F11bF4659f289...
```

## Model Selection by Task

### Claude 4.5 Sonnet (Primary Model)

**Used For:** All major pitch generation tasks

| Step | Task | Model | Why Claude? |
|------|------|-------|-------------|
| 2 | Repo Understanding | Claude Sonnet 4.5 | Complex analysis, structured reasoning |
| 3 | Business Framing | Claude Sonnet 4.5 | Nuanced business language, narrative flow |
| 4 | Pitch Deck | Claude Sonnet 4.5 | Long-form structured output (10 slides) |
| 5 | Pitch Script | Claude Sonnet 4.5 | Conversational tone, 450-word coherence |
| 6 | Architecture Diagram | Claude Sonnet 4.5 | Technical understanding, Mermaid syntax |
| 7 | Q&A Preparation | Claude Sonnet 4.5 | Complex strategic thinking |
| 8 | Quality Review | Claude Sonnet 4.5 | Critical analysis, consistency checking |

**Model String:**
```python
.with_model("anthropic", "claude-sonnet-4-5-20250929")
```

**Why Claude Sonnet 4.5?**
- ✅ Excellent at long-form coherent output
- ✅ Strong at following complex instructions
- ✅ Great at structured JSON output
- ✅ Maintains narrative consistency
- ✅ Good at business/professional tone
- ✅ Reliable with multi-step reasoning

### Gemini (For Short Tasks)

**Currently NOT Used** - All tasks use Claude

**Potential Future Use Cases:**

| Task | Could Use Gemini | Reason |
|------|------------------|--------|
| Simple validations | Gemini 3 Flash | Fast, cheap |
| Quick summarization | Gemini 3 Flash | Low latency |
| Data extraction | Gemini 3 Flash | Efficient |
| Format conversion | Gemini 3 Flash | Simple task |

**Example (not implemented):**
```python
# For simple validations
validation_chat = LlmChat(
    api_key=api_key,
    session_id="validation"
).with_model("google", "gemini-3-flash")
```

## Cost and Performance Comparison

### Claude Sonnet 4.5

| Metric | Value |
|--------|-------|
| Input Cost | ~$3 per 1M tokens |
| Output Cost | ~$15 per 1M tokens |
| Latency | 5-10 seconds per call |
| Quality | ⭐⭐⭐⭐⭐ Excellent |
| Context | 200K tokens |

**Per Generation:**
- Input: ~8K tokens × $3/1M = $0.024
- Output: ~5K tokens × $15/1M = $0.075
- **Total: ~$0.10 per full generation**

### Gemini 3 Flash (if used)

| Metric | Value |
|--------|-------|
| Input Cost | ~$0.35 per 1M tokens |
| Output Cost | ~$1.05 per 1M tokens |
| Latency | 2-4 seconds per call |
| Quality | ⭐⭐⭐⭐ Very Good |
| Context | 1M tokens |

**Per Simple Task:**
- Input: ~1K tokens × $0.35/1M = $0.00035
- Output: ~500 tokens × $1.05/1M = $0.00052
- **Total: ~$0.001 per simple task**

## Why Not Gemini for Main Tasks?

### Quality Requirements

**Pitch Generation Needs:**
- Narrative coherence across 10 slides
- Professional business tone
- Consistent voice in 450-word script
- Strategic reasoning for Q&A
- Complex consistency checking

**Claude Excels At:**
- Long-form coherent output ✅
- Professional tone ✅
- Following complex instructions ✅
- Structured JSON output ✅

**Gemini Better For:**
- Quick factual queries
- Simple transformations
- High-speed responses
- Cost-sensitive simple tasks

### Current Decision: Claude for All

**Reasoning:**
1. **Quality First:** Pitch generation is high-stakes (investor pitches)
2. **Consistency:** Single model = consistent voice/quality
3. **Complexity:** All tasks require nuanced understanding
4. **Cost Acceptable:** $0.10/generation is reasonable
5. **Reliability:** Claude more predictable for structured output

## Future Optimization Opportunities

### Potential Gemini Use Cases

If we wanted to reduce costs or improve speed:

#### 1. Pre-validation (Not Critical)
```python
# Validate GitHub URL format
validation_chat = LlmChat(...).with_model("google", "gemini-3-flash")
# Savings: $0.001 per validation
# Trade-off: Minimal, not mission-critical
```

#### 2. Quick Summaries (Optional)
```python
# Generate one-line repo summary
summary_chat = LlmChat(...).with_model("google", "gemini-3-flash")
# Savings: $0.01 per generation
# Trade-off: Summary quality slightly lower
```

#### 3. Format Conversions (Low Risk)
```python
# Convert Mermaid to PlantUML
convert_chat = LlmChat(...).with_model("google", "gemini-3-flash")
# Savings: $0.005 per conversion
# Trade-off: Simple task, low risk
```

**Total Potential Savings:** ~$0.02 per generation (20% reduction)
**Complexity Added:** Multiple model configurations, inconsistent quality

**Verdict:** Not worth it for current use case

## Model Configuration

### How Models Are Selected

```python
# All pitch generation uses this pattern:
chat = LlmChat(
    api_key=os.environ.get('EMERGENT_LLM_KEY'),
    session_id=f"step-{task_name}",
    system_message="You are a [role] expert."
).with_model("anthropic", "claude-sonnet-4-5-20250929")
```

### Available Models via Emergent Key

**Anthropic (Claude):**
- `claude-sonnet-4-5-20250929` ✅ (Currently used)
- `claude-opus-4-5`
- `claude-haiku-4-5`

**OpenAI (GPT):**
- `gpt-5.2`
- `gpt-5.1`
- `gpt-4o`
- `gpt-4o-mini`

**Google (Gemini):**
- `gemini-3-pro`
- `gemini-3-flash`

## Monitoring Model Usage

### Backend Logs Show Model Calls

```bash
# View model usage
grep "with_model" /var/log/supervisor/backend.out.log

# Count Claude calls
grep "anthropic" /var/log/supervisor/backend.out.log | wc -l

# Check for any Gemini calls (should be 0)
grep "google" /var/log/supervisor/backend.out.log | wc -l
```

### Expected Output

```
# All 8 AI steps use Claude Sonnet 4.5
Step 2: claude-sonnet-4-5-20250929
Step 3: claude-sonnet-4-5-20250929
Step 4: claude-sonnet-4-5-20250929
Step 5: claude-sonnet-4-5-20250929
Step 6: claude-sonnet-4-5-20250929
Step 7: claude-sonnet-4-5-20250929
Step 8: claude-sonnet-4-5-20250929
```

## Alternative Model Configurations

### High Quality (Most Expensive)

```python
# Use Claude Opus for best quality
.with_model("anthropic", "claude-opus-4-5")
```

**Cost:** ~$0.30 per generation (3x current)
**Quality:** Marginally better
**Use When:** Investor demo, premium tier

### Balanced (Current)

```python
# Claude Sonnet - best quality/cost balance
.with_model("anthropic", "claude-sonnet-4-5-20250929")
```

**Cost:** ~$0.10 per generation ✅
**Quality:** Excellent ✅
**Use When:** All standard generations ✅

### Fast/Cheap (Lower Quality)

```python
# Use GPT-4o-mini or Gemini Flash
.with_model("openai", "gpt-4o-mini")
# or
.with_model("google", "gemini-3-flash")
```

**Cost:** ~$0.02 per generation (5x cheaper)
**Quality:** Good but inconsistent
**Use When:** High-volume testing, non-critical

## Recommendations

### Current Strategy: Perfect ✅

**Keep using Claude Sonnet 4.5 for all tasks because:**
1. Quality is paramount for investor pitches
2. Cost ($0.10/generation) is acceptable
3. Consistency across all outputs
4. Proven reliability
5. No added complexity

### Don't Switch to Gemini Unless:

❌ Cost becomes prohibitive (10x increase in usage)
❌ Speed requirements change (<2s required)
❌ Quality requirements lower (casual use case)
❌ Simple tasks added to pipeline

### Do Consider GPT/Gemini For:

✅ A/B testing different models
✅ Backup option if Claude has issues
✅ Future simple validation tasks
✅ Optional quick-preview feature

## Testing Different Models

### How to Test Alternative Model

```python
# Temporarily change model in specific function
async def analyze_repo_understanding(state, api_key):
    understanding_chat = LlmChat(
        api_key=api_key,
        session_id=f"understanding-{state.repo_data['repo_name']}",
        system_message="You are a startup analyst."
    ).with_model("google", "gemini-3-pro")  # Try Gemini
    # ... rest of function
```

### Compare Results

1. Generate pitch with Claude (current)
2. Generate same pitch with Gemini
3. Compare:
   - Quality of output
   - Response time
   - Consistency
   - Structured JSON reliability
4. Decide based on actual results

## Summary

### Current Configuration ✅

- **Key:** Emergent Universal LLM Key
- **Primary Model:** Claude Sonnet 4.5
- **Tasks:** All 8 AI generation steps
- **Cost:** ~$0.10 per full generation
- **Quality:** Excellent, consistent, reliable

### Model Strategy ✅

- **Use Claude:** For all complex, long-form, high-quality tasks
- **Use Gemini:** Only for future simple/fast tasks (if added)
- **Don't Switch:** Unless requirements change significantly

### Key Takeaway ✅

**Claude Sonnet 4.5 is the right choice for PitchUpAI** because quality and consistency matter more than the marginal cost savings from switching to cheaper models.
