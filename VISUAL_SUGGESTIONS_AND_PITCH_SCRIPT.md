# Visual Suggestions & 3-Minute Pitch Script

## Overview
Enhanced pitch deck generation now includes specific visual/design recommendations for each slide, plus a structured 3-minute spoken pitch script optimized for presentation.

## Part 1: Visual Suggestions per Slide

### Purpose
Provide concrete, actionable design guidance for each slide to help founders or designers create compelling visuals.

### Integration
Each slide in `pitch_deck` now includes:
```json
{
  "slide_number": 1,
  "headline": "Tailwind CSS: Build Custom Interfaces at Framework Speed",
  "content": [...],
  "visual_suggestion": "Large Tailwind CSS logo centered with gradient background (cyan to blue), tagline underneath. GitHub star count prominently displayed in corner"
}
```

### Visual Suggestion Types

#### 1. Title Slide
- Product logo with brand colors
- Gradient or clean background
- Star count or key metric
- **Example**: "Large product logo centered with gradient background, tagline below, GitHub stars in corner"

#### 2. Problem Slide
- Pain point visualization
- Before/after comparison
- Cost indicators
- **Example**: "Split screen showing frustrated developer vs. tangled code, dollar signs indicating wasted time"

#### 3. Solution Slide
- Product in action
- Key benefit visualization
- Clear transformation
- **Example**: "Before/after comparison showing workflow simplification, with arrows and time savings"

#### 4. Product Overview
- Product screenshot
- Feature callouts
- User interface
- **Example**: "Product screenshot with key features highlighted, connected to visual output"

#### 5. How It Works
- Flow diagram
- Process visualization
- Step-by-step walkthrough
- **Example**: "Three-step flow diagram with icons, showing input → processing → output"

#### 6. Use Cases
- Industry icons
- Customer logos
- Application scenarios
- **Example**: "Grid of industry icons (SaaS, e-commerce, enterprise) with brief descriptions"

#### 7. Tech Stack
- Technology logos
- Architecture diagram
- Component visualization
- **Example**: "Tech stack pyramid showing foundation, core, and extensions with logos"

#### 8. Future Roadmap
- Timeline
- Milestone markers
- Feature previews
- **Example**: "Horizontal timeline with Q1-Q4 milestones, upcoming features as cards above"

#### 9. Why This Wins
- Comparison charts
- Competitive positioning
- Growth metrics
- **Example**: "Bar chart comparing GitHub stars, feature count against 3 top competitors"

#### 10. Ask
- Investment amount
- Use of funds breakdown
- Growth projection
- **Example**: "Large $5M figure centered, pie chart showing fund allocation below"

### UI Display

Suggestions appear at bottom of each slide card:
```jsx
{slide.visual_suggestion && (
  <div className="mt-auto pt-3 border-t border-slate-100">
    <p className="text-xs text-slate-500 italic">
      💡 Visual: {slide.visual_suggestion}
    </p>
  </div>
)}
```

### Example Visual Suggestions (Tailwind CSS)

**Slide 1 (Title):**
> "Large Tailwind CSS logo centered with gradient background (cyan to blue), tagline underneath. GitHub star count prominently displayed in corner"

**Slide 2 (Problem):**
> "Split-screen: left shows messy CSS file with thousands of lines, right shows stressed developer. Clock showing wasted hours in center"

**Slide 3 (Solution):**
> "Before/after comparison: left shows tangled CSS/HTML workflow with delays, right shows streamlined Tailwind flow with speed indicators"

**Slide 5 (How It Works):**
> "Three panels showing: 1) HTML with utility classes 2) Configuration file 3) Final rendered interface. Arrows connecting each step"

**Slide 9 (Why This Wins):**
> "Bar chart comparing GitHub stars, npm downloads, and developer satisfaction scores against Bootstrap, Material-UI, Foundation"

## Part 2: 3-Minute Pitch Script

### Structure

#### Intro (30 seconds / ~75 words)
**Purpose:** Hook the audience and establish the problem
**Elements:**
- Compelling story or vivid scenario
- Introduce pain point dramatically
- Set stakes (why this matters)

**Example Opening:**
> "Picture this: It's 2 AM, and a developer just deployed their new feature to production. Everything worked perfectly in testing. But now? Users can't log in. The culprit? Their HTTP requests behave completely differently in the browser than they did on their development server. This isn't a rare nightmare—it's Tuesday for JavaScript developers everywhere."

#### Explanation (2 minutes / ~300 words)
**Purpose:** Explain solution, build credibility, create momentum
**Elements:**
- What's causing the problem (current state)
- Introduce the solution
- How it works
- Real-world applications
- Traction and validation
- Why this beats alternatives
- Build toward the ask

**Example Middle:**
> "Here's what's actually happening. Every JavaScript developer today lives in two worlds—the browser and the server. When they need to fetch data from an API, they're forced to write completely different code for each environment. The browser has XMLHttpRequest, which is painful and outdated. Node.js has its HTTP module, which uses a totally different pattern. The newer Fetch API was supposed to fix this, but it only works in browsers, not on servers. So teams end up maintaining duplicate code, learning separate mental models, and dealing with bugs that only show up in production because things work differently in different places. We're talking about engineering teams where a third of development time gets eaten up by this plumbing problem instead of building features customers actually care about."

#### Closing (30 seconds / ~75 words)
**Purpose:** Make the ask and paint the vision
**Elements:**
- State investment amount clearly
- What you'll build with it
- Vision of the future
- Memorable call to action

**Example Closing:**
> "We're seeking five million dollars to commercialize this developer infrastructure. We'll build an enterprise SaaS platform serving development teams at scale companies, expand our support team delivering premium services, and scale our cloud build infrastructure. With sixty-five thousand GitHub stars, we've proven developers love Axios. Now we're building the business that turns this trust into sustainable revenue while solving one of software development's most persistent problems."

### Tone Requirements

#### Conversational
- Talk like explaining to a friend
- Use contractions (we're, it's, that's)
- Natural language flow
- Include rhetorical questions

**Good:** "Here's what's actually happening."
**Bad:** "The current state of affairs demonstrates..."

#### Confident
- Show conviction
- Use definitive statements
- Avoid hedging language
- State facts boldly

**Good:** "This changes everything."
**Bad:** "This might potentially improve..."

#### Non-Technical
- Business impact, not implementation details
- Avoid jargon
- Use analogies and comparisons
- Focus on outcomes

**Good:** "Developers waste a third of their time on plumbing"
**Bad:** "The asynchronous HTTP request implementation lacks unified APIs"

### Formatting Guidelines

1. **Written for speaking**: Flows naturally when read aloud
2. **Rhythm and pacing**: Varies sentence length
3. **Emphasis points**: Built-in pauses and transitions
4. **Memorable phrases**: Repeatable soundbites
5. **No headers**: Pure narrative flow

### Word Count Target

- **Total:** 450 words (3 minutes at 150 words/minute)
- **Intro:** 75 words (30 seconds)
- **Explanation:** 300 words (2 minutes)
- **Closing:** 75 words (30 seconds)

### Prompt Design

```python
script_prompt = f"""Create a 3-minute spoken pitch (approximately 450 words) with this EXACT structure:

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
```

### Quality Checklist

✓ Opens with specific, vivid scenario
✓ Uses real numbers and metrics
✓ Flows naturally when read aloud
✓ Avoids technical jargon
✓ Builds energy and momentum
✓ Clear investment ask
✓ Memorable closing line
✓ ~450 words total
✓ Conversational tone throughout

### Example Script Analysis (Axios)

**Intro Hook:** ✓ Vivid 2 AM deployment disaster
**Problem Setup:** ✓ "Tuesday for JavaScript developers everywhere"
**Solution Introduction:** ✓ "Write HTTP request code once"
**How It Works:** ✓ "Single, promise-based library"
**Traction:** ✓ "108,000+ GitHub stars"
**Why This Wins:** ✓ "Eliminates platform fragmentation"
**The Ask:** ✓ "$5M to commercialize"
**Vision:** ✓ "Turn trust into sustainable revenue"

### Benefits

#### For Founders
- Ready-to-deliver pitch script
- No speechwriting needed
- Natural, confident delivery
- Proper pacing and timing

#### For Investors
- Clear narrative arc
- Easy to follow
- Memorable positioning
- Professional presentation

#### For Designers
- Specific visual direction
- Actionable recommendations
- Consistent with content
- Professional appearance

## Configuration

- **Model:** Claude Sonnet 4.5
- **Input:** business_story, pitch_deck headlines, ground_truth, traction
- **Output:** Flowing narrative text (no section labels)
- **Length:** 450 words target
- **Structure:** 30s-2min-30s breakdown
- **Tone:** Conversational, confident, non-technical

## Future Enhancements

- [ ] Generate multiple script variations (aggressive vs. conservative)
- [ ] Add presenter notes for each section
- [ ] Include pause markers for emphasis
- [ ] Suggest slide transitions during script
- [ ] Generate visual mockups from suggestions
- [ ] Add Q&A preparation based on pitch content
