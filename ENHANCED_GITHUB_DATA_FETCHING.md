# Enhanced GitHub Data Fetching

## Overview
When "Generate Pitch" is clicked, PitchUpAI now fetches comprehensive repository data while maintaining efficiency through size limits.

## Data Fetched

### 1. Basic Repository Information
- **Owner**: Repository owner/organization name
- **Repository Name**: Project name
- **Description**: GitHub description
- **Primary Language**: Main programming language
- **Topics/Tags**: Repository topics
- **Statistics**: Stars, forks, open issues
- **Default Branch**: Main/master branch name
- **URL**: Full repository URL

### 2. README.md
- **Source**: Fetched from GitHub API
- **Size Limit**: 5,000 characters
- **Purpose**: Understand project purpose, features, and usage
- **Storage**: `state.repo_data.readme`

### 3. Folder Structure
- **Source**: GitHub tree API (recursive)
- **Limit**: First 100 files/folders
- **Data Collected**:
  - File/folder path
  - Type (blob = file, tree = directory)
- **Purpose**: Understand project organization and architecture
- **Storage**: `state.repo_data.folder_structure`
- **Example**:
  ```json
  [
    {"path": "src", "type": "tree"},
    {"path": "src/index.js", "type": "blob"},
    {"path": "package.json", "type": "blob"}
  ]
  ```

### 4. package.json (Node.js Projects)
- **Size Limit**: 3,000 characters
- **Purpose**: Understand dependencies, scripts, project metadata
- **Storage**: `state.repo_data.package_json`
- **Contains**: 
  - Dependencies and devDependencies
  - Scripts (build, test, start)
  - Project metadata

### 5. requirements.txt (Python Projects)
- **Size Limit**: 2,000 characters
- **Purpose**: Understand Python dependencies
- **Storage**: `state.repo_data.requirements_txt`

### 6. pyproject.toml (Modern Python Projects)
- **Size Limit**: 2,000 characters
- **Purpose**: Modern Python project configuration
- **Storage**: `state.repo_data.pyproject_toml`
- **Contains**:
  - Project metadata
  - Dependencies
  - Build system requirements

## Size Limits Summary

| File Type | Size Limit | Reason |
|-----------|------------|--------|
| README.md | 5,000 chars | Sufficient for understanding project purpose |
| Folder structure | 100 items | Captures main project structure |
| package.json | 3,000 chars | Covers most dependency lists |
| requirements.txt | 2,000 chars | Typical requirements file size |
| pyproject.toml | 2,000 chars | Modern Python config |

**Total Maximum Data**: ~15KB per repository (compressed, efficient)

## Benefits

### For AI Generation
1. **Better Context**: AI understands project structure, not just description
2. **Accurate Tech Stack**: Knows exact dependencies and technologies used
3. **Informed Pitches**: Can reference specific features found in code structure
4. **Architecture Diagrams**: Based on actual folder organization

### For Users
1. **No Manual Input**: System automatically gathers comprehensive data
2. **Fast**: Limited fetching ensures quick generation
3. **Accurate**: Real repository data, not guesses

## Ground Truth Enhancement

The `ground_truth` summary now includes:
```
Repository: chalk
Owner: chalk
Description: Terminal string styling done right
Primary Language: JavaScript
Topics: terminal, color, chalk, ansi
Stars: 22000 | Forks: 800
Folder structure: 100 files/folders
Top-level items: .github, src, test, package.json, README.md
Dependency file: package.json found (Node.js project)

README Summary: [First 500 chars...]
```

## Implementation Details

### API Calls Made
1. `GET /repos/{owner}/{repo}` - Basic info
2. `GET /repos/{owner}/{repo}/readme` - README content
3. `GET /repos/{owner}/{repo}/git/trees/{branch}?recursive=1` - Folder structure
4. `GET /repos/{owner}/{repo}/contents/package.json` - Node.js deps
5. `GET /repos/{owner}/{repo}/contents/requirements.txt` - Python deps
6. `GET /repos/{owner}/{repo}/contents/pyproject.toml` - Modern Python deps

### Error Handling
- Each file fetch is independent
- Missing files (404) are handled gracefully
- System continues even if some files are unavailable
- No authentication required (public repos only)

## Examples

### Node.js Project (Express)
```json
{
  "repo_name": "express",
  "language": "JavaScript",
  "stars": 68440,
  "folder_structure": [100 items],
  "package_json": "{ \"name\": \"express\", \"dependencies\": {...} }",
  "requirements_txt": null,
  "pyproject_toml": null
}
```

### Python Project (Flask)
```json
{
  "repo_name": "flask",
  "language": "Python",
  "stars": 72000,
  "folder_structure": [100 items],
  "package_json": null,
  "requirements_txt": null,
  "pyproject_toml": "[project]\nname = \"Flask\"\n..."
}
```

## Future Enhancements

Potential additions (not currently implemented):
- [ ] Fetch CONTRIBUTING.md for team insights
- [ ] Analyze commit history for traction metrics
- [ ] Parse LICENSE file for business model insights
- [ ] Fetch GitHub Actions workflows for CI/CD understanding
- [ ] Analyze issue/PR activity for community engagement
