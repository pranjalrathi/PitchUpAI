# PitchUpAI Speed Optimization - Lazy Loading

## Overview
Optimized the AI pipeline for significantly faster initial load times by implementing lazy loading for pitch script and architecture diagram generation.

## What Changed

### Before (9 Steps - ~2-3 minutes)
1. Fetch GitHub Data
2. Repo Understanding (AI)
3. Business Framing (AI)
4. Pitch Deck (AI)
5. Pitch Script (AI) ⏱️
6. Architecture Diagram (AI) ⏱️
7. Q&A Preparation (AI) ⏱️
8. Quality Review (AI) ⏱️
9. Quality Notes (compute)

### After (4 Steps - ~45-60 seconds)
1. Fetch GitHub Data
2. Repo Understanding (AI)
3. Business Framing (AI)
4. Pitch Deck (AI)

**Lazy Load on Tab Open:**
- Pitch Script generates when user opens "Pitch Script" tab
- Architecture generates when user opens "Architecture" tab

## Speed Improvement
- **~60% faster initial generation**
- From 2-3 minutes → 45-60 seconds
- Users get pitch deck immediately
- Optional content loads on-demand

## Technical Implementation

### Backend Changes (`/app/backend/server.py`)
1. **Added in-memory cache:**
   ```python
   pitch_cache: Dict[str, PitchUpState] = {}
   ```
   - Stores ground_truth and repo_data for reuse
   - Enables lazy-loaded sections to access context

2. **Modified `/api/generate` endpoint:**
   - Reduced from 9 steps to 4 steps
   - Returns `pitch_script: null` and `architecture_diagram: null`
   - Caches state for lazy loading

3. **Added new lazy loading endpoints:**
   - `POST /api/generate-script` - Generates script on-demand
   - `POST /api/generate-architecture` - Generates architecture on-demand
   - Both reuse cached ground_truth from initial generation

### Frontend Changes (`/app/frontend/src/App.js`)
1. **Added lazy loading state:**
   ```javascript
   const [scriptLoading, setScriptLoading] = useState(false);
   const [architectureLoading, setArchitectureLoading] = useState(false);
   const [scriptLoaded, setScriptLoaded] = useState(false);
   const [architectureLoaded, setArchitectureLoaded] = useState(false);
   ```

2. **Added lazy load functions:**
   - `lazyLoadScript()` - Fetches script when Script tab opened
   - `lazyLoadArchitecture()` - Fetches architecture when Architecture tab opened

3. **Enhanced Tabs component:**
   - Added `onValueChange` handler to trigger lazy loading
   - Shows loading spinner while generating
   - Shows placeholder message for ungenerated content

4. **Updated UI states:**
   - Loading indicator during lazy generation
   - Placeholder message before generation
   - Success toast after generation

## User Experience

### Initial Generation (Fast)
1. User enters GitHub URL
2. Click "Generate Pitch"
3. Wait ~45-60 seconds
4. See pitch deck immediately
5. Toast: "Pitch deck generated! Open other tabs to generate more content."

### Lazy Loading (On-Demand)
1. Click "Pitch Script" tab
2. See loading spinner: "Generating Pitch Script..."
3. Wait ~20-30 seconds
4. Script appears, fully editable
5. Toast: "Pitch script generated!"

Same flow for Architecture tab.

## Benefits

### For Users
- **Faster time to value**: See results in under a minute
- **Reduced waiting**: Only generate what you need
- **Better UX**: Progressive loading feels more responsive
- **Cost savings**: Don't generate unused content

### For System
- **Reduced AI costs**: Skip unused Q&A and Quality Review steps
- **Better resource usage**: Distribute load across time
- **Improved reliability**: Smaller initial payload reduces crash risk
- **Scalability**: Less initial server load per request

## Cache Management
- State cached in-memory (per process)
- Keyed by `repo_url`
- Automatically reused when tabs opened
- No database/redis needed for this simple cache
- Cache cleared when server restarts (acceptable for this use case)

## Testing Results
✅ Tested with React repository (facebook/react)
- Initial generation: Completed successfully
- Lazy script loading: Works correctly with loading state
- Lazy architecture loading: Works correctly with loading state
- Cache reuse: ground_truth successfully shared
- UI/UX: Smooth transitions, proper loading indicators

## Additional Fix: Financial Data Invention
As part of this update, also fixed the issue where AI invented financial data:
- Updated pitch deck generation prompt
- Added explicit rules against inventing funding/revenue/user numbers
- Verified "Ask" slide uses generic language
- Example: "Seeking early-stage investment" instead of "Seeking $500K"

## Files Modified
- `/app/backend/server.py` - Backend optimization and new endpoints
- `/app/frontend/src/App.js` - Frontend lazy loading implementation

## Rollback Instructions
If needed to revert to previous behavior:
1. Remove lazy loading endpoints from server.py
2. Restore original `/api/generate` with all 9 steps
3. Remove lazy loading state and functions from App.js
4. Remove `onValueChange` handler from Tabs component
