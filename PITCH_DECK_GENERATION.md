# 10-Slide Pitch Deck Generation

## Overview
Step 4 in the pipeline generates a structured 10-slide investor pitch deck using the business story and product understanding. Each slide follows a consistent format with headline and 3-5 bullet points.

## Fixed Slide Structure

### 1. Title
**Purpose:** Brand introduction and value proposition
**Content:**
- Product name as headline
- Tagline/one-liner
- Brief description
- Key differentiator

**Example:** "Webpack: The Build System That Powers Modern Web"

### 2. Problem
**Purpose:** Establish the user pain (from business_story paragraph 1)
**Content:**
- Specific user frustration
- Cost of the problem
- Business impact
- Why it matters now

**Example:** "Development Teams Lose Millions to Build Chaos"
- Developers waste hours managing hundreds of disconnected files
- Bloated applications frustrate users with slow load times
- Manual deployment processes break production sites

### 3. Solution
**Purpose:** How this product addresses the pain
**Content:**
- Core approach
- What it replaces
- Key innovation
- Immediate benefit

**Example:** "One Intelligent System for All Web Assets"
- Automatically analyzes and bundles every asset type
- Smart code splitting delivers only what users need
- Single command deployment replaces three-hour manual configuration

### 4. Product Overview
**Purpose:** What the product actually is
**Content:**
- Technical category
- Primary users
- Main capabilities
- Market positioning

**Example:** "Enterprise-Grade Build Infrastructure for JavaScript Applications"
- Module bundler packaging JavaScript, CSS, images, and all web assets
- Serves web developers at companies building complex browser-based applications
- Open source foundation with proven reliability

### 5. How It Works
**Purpose:** Key capabilities and workflow
**Content:**
- Core functionality
- Process flow
- Technical advantages
- User experience benefits

**Example:** "Five Core Capabilities Driving Developer Productivity"
- Intelligent bundling combines modules while eliminating unused code
- On-demand code splitting loads application sections only when users need them
- Universal loader system processes any file type
- Build-time optimization transforms and compresses assets

### 6. Use Cases
**Purpose:** Real-world applications and versatility
**Content:**
- Primary industry use cases
- Specific scenarios
- Customer types
- Breadth of applicability

**Example:** "Powering Applications Across Every Industry Vertical"
- E-commerce platforms achieving faster checkout flows
- SaaS companies deploying feature updates without breaking existing installations
- Media sites delivering content faster through intelligent asset loading
- Enterprise teams standardizing builds across distributed development

### 7. Tech Stack
**Purpose:** Technology foundation and reliability
**Content:**
- Core technologies used
- Architecture approach
- Community/ecosystem
- Proven reliability

**Example:** "Built on JavaScript's Most Trusted Foundation"
- Pure JavaScript implementation ensures compatibility
- 9,200 community contributors strengthening reliability
- Modular architecture allows customization without sacrificing performance
- Battle-tested across millions of production deployments

### 8. Future Roadmap
**Purpose:** Vision and growth trajectory
**Content:**
- Near-term enhancements
- Strategic direction
- Platform evolution
- Revenue opportunities

**Example:** "Strategic Roadmap: From Tool to Platform"
- Cloud-based build service reducing setup time from hours to minutes
- AI-powered optimization suggestions identifying performance improvements automatically
- Enterprise management console providing visibility across all team projects
- Premium support and training programs monetizing our developer community

### 9. Why This Wins
**Purpose:** Competitive advantages and moat
**Content:**
- Market position
- Unique strengths
- Barriers to entry
- Network effects

**Example:** "Unmatched Market Position in Critical Infrastructure"
- 65,000+ stars demonstrate strongest community adoption in build tool category
- First-mover advantage with 7+ years of production hardening
- Massive installed base creates switching costs for competitors
- Deep integrations across JavaScript ecosystem strengthen position

### 10. Ask
**Purpose:** Investment request and use of funds
**Content:**
- Amount seeking
- Use of funds
- Expected outcomes
- Business model

**Example:** "Seeking $5M to Commercialize Developer Infrastructure"
- Build enterprise SaaS platform serving development teams at scale companies
- Expand support team delivering premium services to paying customers
- Scale cloud build infrastructure handling thousands of concurrent deployments
- Establish revenue engine monetizing our 65,000+ star community

## JSON Structure

```json
[
  {
    "slide_number": 1,
    "headline": "Webpack: The Build System That Powers Modern Web",
    "content": [
      "Module bundler transforming how developers ship JavaScript applications",
      "Trusted by 65,000+ developers building production web applications",
      "Making complex deployments simple with intelligent asset optimization"
    ]
  },
  {
    "slide_number": 2,
    "headline": "Development Teams Lose Millions to Build Chaos",
    "content": [
      "Developers waste hours managing hundreds of disconnected files and dependencies",
      "Bloated applications frustrate users with slow load times and poor performance",
      "Manual deployment processes break production sites, costing revenue and reputation",
      "Patchwork tool chains require constant maintenance instead of building features"
    ]
  }
  // ... 8 more slides
]
```

## Input Sources

### From business_story:
- **Paragraph 1** → Slide 2 (Problem)
- **Paragraph 2** → Slide 3 (Solution context)
- **Paragraph 3** → Slide 9 (Why This Wins)

### From ground_truth:
- `product_name` → Slide 1 (Title)
- `one_line_summary` → Slide 1, 4
- `target_user` → Slide 4
- `key_features` → Slide 5, 6
- `primary_use_case` → Slide 6
- `core_problem` → Slide 2

### From repo_data:
- `stars`, `forks` → Slide 9 (Traction)
- `language` → Slide 7 (Tech Stack)
- `folder_structure` → Slide 7 (Architecture hints)

## Prompt Design

```python
deck_prompt = f"""Create a 10-slide investor pitch deck using this information.

PRODUCT UNDERSTANDING:
{ground_truth_json}

BUSINESS NARRATIVE:
{business_story}

REPOSITORY METRICS:
- Stars: {stars:,}
- Forks: {forks:,}
- Language: {language}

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

REQUIREMENTS for each slide:
- headline: Compelling slide title (4-8 words)
- content: Array of 3-5 bullet points
- Each bullet: Clear, concise, impactful (10-15 words max)
- Use business language, not technical jargon
- Focus on value and impact
```

## Quality Principles

### Headlines:
✓ Action-oriented and specific
✓ 4-8 words
✓ Captures slide essence
✓ Investor-friendly language

### Bullet Points:
✓ 10-15 words maximum
✓ Start with action verbs or concrete nouns
✓ Quantify when possible
✓ Business impact, not technical features
✓ Clear and scannable

### Overall Deck:
✓ Consistent narrative flow
✓ Progressive disclosure (problem → solution → details)
✓ Business-focused language
✓ Investor perspective
✓ Realistic and grounded

## Error Handling

If JSON parsing fails or slide count ≠ 10:
```python
# Fallback to minimal deck
state.pitch_deck = [
  {
    "slide_number": 1,
    "headline": repo_name,
    "content": [one_line_summary, "GitHub repository analysis", f"{stars:,} stars"]
  },
  {
    "slide_number": 2,
    "headline": "Problem",
    "content": [core_problem, "Significant market pain point", "High cost of current solutions"]
  }
]
```

## UI Display

Frontend displays slides in 2-column grid:
```jsx
<div className="grid grid-cols-1 md:grid-cols-2 gap-6">
  {pitch_deck.map((slide, index) => (
    <div className="aspect-video bg-white border shadow-lg p-8">
      <div className="text-sm text-slate-500">
        Slide {slide.slide_number}
      </div>
      <h3 className="text-3xl font-medium">
        {slide.headline}
      </h3>
      <ul className="space-y-2">
        {slide.content.map(point => (
          <li>• {point}</li>
        ))}
      </ul>
    </div>
  ))}
</div>
```

## Example Output Quality

### Before (8-slide generic):
```
Slide 1: Problem - "Building web apps is complex"
Slide 2: Solution - "We bundle your code"
Slide 3: Product - "Module bundler for JS"
```

### After (10-slide structured):
```
Slide 1: "Webpack: The Build System That Powers Modern Web"
Slide 2: "Development Teams Lose Millions to Build Chaos"
Slide 3: "One Intelligent System for All Web Assets"
Slide 4: "Enterprise-Grade Build Infrastructure for JavaScript Applications"
Slide 5: "Five Core Capabilities Driving Developer Productivity"
Slide 6: "Powering Applications Across Every Industry Vertical"
Slide 7: "Built on JavaScript's Most Trusted Foundation"
Slide 8: "Strategic Roadmap: From Tool to Platform"
Slide 9: "Unmatched Market Position in Critical Infrastructure"
Slide 10: "Seeking $5M to Commercialize Developer Infrastructure"
```

## Benefits

### Consistency
- Every deck follows same structure
- Investors know what to expect
- Easy to compare across pitches

### Completeness
- Covers all investor concerns
- No gaps in narrative
- Logical flow from problem to ask

### Professional
- Investor-ready language
- Quantified metrics
- Strategic thinking

### Actionable
- Clear ask in slide 10
- Specific use of funds
- Measurable outcomes

## Configuration

- **Model**: Claude Sonnet 4.5
- **System Message**: "Startup pitch deck expert"
- **Temperature**: Default
- **Structure**: Fixed 10 slides
- **Format**: JSON array
- **Fallback**: Minimal 2-slide deck if parsing fails

## Future Enhancements

- [ ] Add slide notes for presenter guidance
- [ ] Generate visual suggestions for each slide
- [ ] Include data visualization recommendations
- [ ] Tailor structure based on funding stage (seed vs. series A)
- [ ] Add competitive comparison slide when applicable
