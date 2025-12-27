import { useState } from 'react';
import '@/App.css';
import axios from 'axios';
import { Github, Sparkles, FileText, Network, Loader2 } from 'lucide-react';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { toast } from 'sonner';
import { Toaster } from '@/components/ui/sonner';
import mermaid from 'mermaid';
import { useEffect, useRef } from 'react';

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL;
const API = `${BACKEND_URL}/api`;

// Initialize mermaid
mermaid.initialize({
  startOnLoad: true,
  theme: 'neutral',
  securityLevel: 'loose',
  flowchart: {
    useMaxWidth: true,
    htmlLabels: true,
    curve: 'basis'
  }
});

function App() {
  const [repoUrl, setRepoUrl] = useState('');
  const [projectExplanation, setProjectExplanation] = useState('');
  const [loading, setLoading] = useState(false);
  const [currentStep, setCurrentStep] = useState('');
  const [result, setResult] = useState(null);
  
  // Editable state for manual changes
  const [editableDeck, setEditableDeck] = useState(null);
  const [editableScript, setEditableScript] = useState('');
  const [editableArchitecture, setEditableArchitecture] = useState('');

  const handleGenerate = async () => {
    if (!repoUrl.trim()) {
      toast.error('Please enter a GitHub repository URL');
      return;
    }

    if (!repoUrl.includes('github.com')) {
      toast.error('Please enter a valid GitHub URL');
      return;
    }

    setLoading(true);
    setResult(null);
    setEditableDeck(null);
    setEditableScript('');
    setEditableArchitecture('');

    try {
      // Step 1: Analyzing
      setCurrentStep('Analyzing Repository...');
      await new Promise(resolve => setTimeout(resolve, 1000));

      // Step 2: Drafting
      setCurrentStep('Generating Pitch Content...');
      await new Promise(resolve => setTimeout(resolve, 500));

      // Step 3: Finalizing
      setCurrentStep('Creating Diagrams...');

      const response = await axios.post(`${API}/generate`, {
        repo_url: repoUrl,
        project_explanation: projectExplanation.trim() || null
      });

      setResult(response.data);
      
      // Initialize editable state
      setEditableDeck(response.data.pitch_deck);
      setEditableScript(response.data.pitch_script);
      setEditableArchitecture(response.data.architecture_diagram);
      
      toast.success('Pitch deck generated successfully!');
      setCurrentStep('');
    } catch (error) {
      console.error('Generation error:', error);
      toast.error(error.response?.data?.detail || 'Failed to generate pitch deck');
      setCurrentStep('');
    } finally {
      setLoading(false);
    }
  };

  const handleReset = () => {
    setRepoUrl('');
    setProjectExplanation('');
    setResult(null);
    setCurrentStep('');
    setEditableDeck(null);
    setEditableScript('');
    setEditableArchitecture('');
  };

  const handleSlideEdit = (index, field, value) => {
    const newDeck = [...editableDeck];
    if (field === 'headline') {
      newDeck[index].headline = value;
    } else if (field === 'visual_suggestion') {
      newDeck[index].visual_suggestion = value;
    }
    setEditableDeck(newDeck);
  };

  const handleBulletEdit = (slideIndex, bulletIndex, value) => {
    const newDeck = [...editableDeck];
    newDeck[slideIndex].content[bulletIndex] = value;
    setEditableDeck(newDeck);
  };

  return (
    <div className="min-h-screen bg-gradient-to-br from-slate-50 via-white to-blue-50">
      <Toaster position="top-center" />
      
      {!result ? (
        <div className="min-h-screen flex items-center justify-center px-4">
          <div className="w-full max-w-4xl">
            <div className="text-center mb-12" data-testid="landing-page">
              <div className="inline-flex items-center justify-center w-20 h-20 bg-slate-900 rounded-2xl mb-6 shadow-lg">
                <Sparkles className="w-10 h-10 text-white" />
              </div>
              <h1 className="text-5xl md:text-7xl font-bold tracking-tight mb-4 bg-clip-text text-transparent bg-gradient-to-r from-slate-900 to-slate-600">
                PitchUpAI
              </h1>
              <p className="text-base md:text-lg text-slate-600 max-w-2xl mx-auto leading-relaxed">
                Transform your GitHub repository into a compelling startup pitch deck, script, and architecture diagram
              </p>
            </div>

            <div className="bg-white/50 backdrop-blur-sm rounded-xl border-2 border-slate-200 shadow-lg p-8" data-testid="input-section">
              {loading ? (
                <div className="text-center py-12" data-testid="loading-state">
                  <Loader2 className="w-12 h-12 animate-spin mx-auto mb-4 text-slate-900" />
                  <p className="text-xl font-medium text-slate-900 mb-2">{currentStep}</p>
                  <p className="text-sm text-slate-500">This may take a minute...</p>
                </div>
              ) : (
                <div className="space-y-6">
                  {/* GitHub URL Input */}
                  <div>
                    <label className="block text-sm font-medium text-slate-700 mb-2">
                      GitHub Repository URL <span className="text-red-500">*</span>
                    </label>
                    <div className="relative">
                      <Github className="absolute left-4 top-1/2 -translate-y-1/2 w-5 h-5 text-slate-400" />
                      <Input
                        data-testid="repo-url-input"
                        type="text"
                        value={repoUrl}
                        onChange={(e) => setRepoUrl(e.target.value)}
                        onKeyPress={(e) => e.key === 'Enter' && !e.shiftKey && handleGenerate()}
                        placeholder="https://github.com/username/repository"
                        className="w-full text-lg p-4 pl-12 rounded-xl border-2 border-slate-200 focus:border-slate-900 transition-all shadow-sm placeholder:text-slate-400 bg-white"
                      />
                    </div>
                  </div>

                  {/* Project Explanation Input */}
                  <div>
                    <label className="block text-sm font-medium text-slate-700 mb-2">
                      Project Explanation <span className="text-slate-400 text-xs">(Optional)</span>
                    </label>
                    <textarea
                      data-testid="project-explanation-input"
                      value={projectExplanation}
                      onChange={(e) => setProjectExplanation(e.target.value)}
                      placeholder="Briefly explain what this project does and why it matters (1-2 lines)"
                      rows={3}
                      maxLength={200}
                      className="w-full text-base p-4 rounded-xl border-2 border-slate-200 focus:border-slate-900 transition-all shadow-sm placeholder:text-slate-400 bg-white resize-none"
                    />
                    <p className="text-xs text-slate-500 mt-1">
                      {projectExplanation.length}/200 characters
                    </p>
                  </div>

                  {/* Generate Button */}
                  <Button
                    data-testid="generate-button"
                    onClick={handleGenerate}
                    disabled={loading}
                    className="w-full bg-slate-900 text-white hover:bg-slate-800 shadow-lg hover:shadow-xl transition-all duration-300 px-8 py-6 text-lg font-medium rounded-xl h-auto"
                  >
                    <Sparkles className="w-5 h-5 mr-2" />
                    Generate Pitch
                  </Button>

                  <p className="text-sm text-slate-500 text-center">
                    AI will analyze your repository and generate a complete pitch package
                  </p>
                </div>
              )}
            </div>
          </div>
        </div>
      ) : (
        <div className="min-h-screen py-8 px-4" data-testid="results-page">
          <div className="max-w-7xl mx-auto">
            {/* Header */}
            <div className="flex items-center justify-between mb-8">
              <div>
                <h1 className="text-3xl md:text-5xl font-semibold tracking-tight text-slate-900 mb-2">
                  {result.repo_info.repo_name}
                </h1>
                <p className="text-base md:text-lg text-slate-600">
                  {result.repo_info.description || 'Your pitch is ready'}
                </p>
              </div>
              <Button
                data-testid="new-pitch-button"
                onClick={handleReset}
                className="bg-white text-slate-900 border border-slate-200 hover:bg-slate-50 transition-all duration-200 px-6 py-3 rounded-md"
              >
                New Pitch
              </Button>
            </div>

            {/* Tabs */}
            <Tabs defaultValue="deck" className="w-full" data-testid="results-tabs">
              <TabsList className="grid w-full max-w-2xl grid-cols-4 mb-8 bg-slate-100 p-1 rounded-lg">
                <TabsTrigger data-testid="deck-tab" value="deck" className="data-[state=active]:bg-white data-[state=active]:shadow-sm">
                  <FileText className="w-4 h-4 mr-2" />
                  Pitch Deck
                </TabsTrigger>
                <TabsTrigger data-testid="script-tab" value="script" className="data-[state=active]:bg-white data-[state=active]:shadow-sm">
                  <FileText className="w-4 h-4 mr-2" />
                  Pitch Script
                </TabsTrigger>
                <TabsTrigger data-testid="architecture-tab" value="architecture" className="data-[state=active]:bg-white data-[state=active]:shadow-sm">
                  <Network className="w-4 h-4 mr-2" />
                  Architecture
                </TabsTrigger>
                <TabsTrigger data-testid="notes-tab" value="notes" className="data-[state=active]:bg-white data-[state=active]:shadow-sm">
                  <Sparkles className="w-4 h-4 mr-2" />
                  Notes
                </TabsTrigger>
              </TabsList>

              {/* Deck View - Editable */}
              <TabsContent value="deck" data-testid="deck-content">
                <div className="mb-4 p-3 bg-blue-50 border border-blue-200 rounded-lg">
                  <p className="text-sm text-blue-800">
                    ✏️ <strong>Editable:</strong> Click on any headline or bullet point to edit. Changes are saved locally and won't trigger regeneration.
                  </p>
                </div>
                <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
                  {editableDeck && editableDeck.map((slide, index) => (
                    <div
                      key={index}
                      data-testid={`slide-${index}`}
                      className="aspect-video bg-white border border-slate-200 shadow-lg p-6 rounded-xl flex flex-col justify-between relative overflow-hidden group hover:border-slate-300 transition-all"
                    >
                      <div>
                        <div className="text-sm font-medium text-slate-500 uppercase tracking-wide mb-3">
                          Slide {slide.slide_number || index + 1}
                        </div>
                        <input
                          type="text"
                          value={slide.headline || slide.title}
                          onChange={(e) => handleSlideEdit(index, 'headline', e.target.value)}
                          className="text-2xl md:text-3xl font-medium text-slate-900 mb-4 w-full border-0 border-b-2 border-transparent focus:border-blue-500 focus:outline-none bg-transparent"
                          placeholder="Slide headline"
                        />
                        <ul className="space-y-2 mb-4">
                          {slide.content.map((point, i) => (
                            <li key={i} className="text-base text-slate-600 leading-relaxed flex items-start">
                              <span className="mr-2 text-slate-400">•</span>
                              <input
                                type="text"
                                value={point}
                                onChange={(e) => handleBulletEdit(index, i, e.target.value)}
                                className="flex-1 border-0 border-b border-transparent focus:border-blue-400 focus:outline-none bg-transparent"
                                placeholder="Bullet point"
                              />
                            </li>
                          ))}
                        </ul>
                      </div>
                      {slide.visual_suggestion && (
                        <div className="mt-auto pt-3 border-t border-slate-100">
                          <textarea
                            value={slide.visual_suggestion}
                            onChange={(e) => handleSlideEdit(index, 'visual_suggestion', e.target.value)}
                            className="text-xs text-slate-500 italic w-full border-0 focus:border-blue-400 focus:outline-none bg-transparent resize-none"
                            rows={2}
                            placeholder="Visual suggestion"
                          />
                        </div>
                      )}
                    </div>
                  ))}
                </div>
              </TabsContent>

              {/* Script View - Editable */}
              <TabsContent value="script" data-testid="script-content">
                <div className="mb-4 p-3 bg-blue-50 border border-blue-200 rounded-lg">
                  <p className="text-sm text-blue-800">
                    ✏️ <strong>Editable:</strong> Edit the pitch script below. Changes are saved locally.
                  </p>
                </div>
                <div className="bg-white border border-slate-100 shadow-sm rounded-xl p-8">
                  <div className="prose prose-slate max-w-none">
                    <textarea
                      value={editableScript}
                      onChange={(e) => setEditableScript(e.target.value)}
                      className="w-full min-h-[600px] text-base md:text-lg leading-relaxed text-slate-600 border-2 border-slate-200 rounded-lg p-4 focus:border-blue-500 focus:outline-none resize-vertical"
                      placeholder="Your pitch script..."
                    />
                  </div>
                </div>
              </TabsContent>

              {/* Architecture View - Editable */}
              <TabsContent value="architecture" data-testid="architecture-content">
                <div className="mb-4 p-3 bg-blue-50 border border-blue-200 rounded-lg">
                  <p className="text-sm text-blue-800">
                    ✏️ <strong>Editable:</strong> Edit the Mermaid diagram code. The diagram will update automatically.
                  </p>
                </div>
                <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
                  {/* Code Editor */}
                  <div className="bg-white border border-slate-100 shadow-sm rounded-xl p-6">
                    <h3 className="text-lg font-semibold text-slate-900 mb-3">Mermaid Code</h3>
                    <textarea
                      value={editableArchitecture}
                      onChange={(e) => setEditableArchitecture(e.target.value)}
                      className="w-full h-96 font-mono text-sm text-slate-700 border-2 border-slate-200 rounded-lg p-4 focus:border-blue-500 focus:outline-none resize-vertical"
                      placeholder="graph TD..."
                    />
                  </div>
                  {/* Diagram Preview */}
                  <div className="bg-white border border-slate-100 shadow-sm rounded-xl p-6">
                    <h3 className="text-lg font-semibold text-slate-900 mb-3">Diagram Preview</h3>
                    <MermaidDiagram chart={editableArchitecture} />
                  </div>
                </div>
              </TabsContent>

              {/* Q&A Preparation View */}
              <TabsContent value="qa" data-testid="qa-content">
                <div className="space-y-6">
                  {result.quality_notes?.qa_preparation && (
                    <>
                      {/* Tough Questions */}
                      <div className="bg-white border border-slate-100 shadow-sm rounded-xl p-6">
                        <h3 className="text-2xl font-semibold text-slate-900 mb-4">Tough Questions</h3>
                        <div className="space-y-4">
                          {result.quality_notes.qa_preparation.tough_questions?.map((qa, index) => (
                            <div key={index} className="border-l-4 border-blue-500 pl-4 py-2">
                              <div className="flex justify-between items-start mb-2">
                                <p className="font-medium text-slate-900 flex-1">Q: {qa.question}</p>
                                {qa.estimated_time && (
                                  <span className="text-xs bg-blue-100 text-blue-700 px-2 py-1 rounded ml-2">
                                    ⏱️ {qa.estimated_time}
                                  </span>
                                )}
                              </div>
                              <p className="text-slate-700 mb-2">{qa.suggested_answer}</p>
                              <ul className="list-disc list-inside text-sm text-slate-600 space-y-1">
                                {qa.key_points?.map((point, i) => (
                                  <li key={i}>{point}</li>
                                ))}
                              </ul>
                            </div>
                          ))}
                        </div>
                      </div>

                      {/* Objections */}
                      <div className="bg-white border border-slate-100 shadow-sm rounded-xl p-6">
                        <h3 className="text-2xl font-semibold text-slate-900 mb-4">Investor Objections</h3>
                        <div className="space-y-4">
                          {result.quality_notes.qa_preparation.objections?.map((obj, index) => (
                            <div key={index} className="border-l-4 border-orange-500 pl-4 py-2">
                              <div className="flex justify-between items-start mb-2">
                                <p className="font-medium text-slate-900 flex-1">Objection: {obj.objection}</p>
                                {obj.estimated_time && (
                                  <span className="text-xs bg-orange-100 text-orange-700 px-2 py-1 rounded ml-2">
                                    ⏱️ {obj.estimated_time}
                                  </span>
                                )}
                              </div>
                              <p className="text-slate-700 mb-1">Response: {obj.response}</p>
                              <p className="text-sm text-slate-600 italic">Evidence: {obj.evidence}</p>
                            </div>
                          ))}
                        </div>
                      </div>

                      {/* Follow-up Topics */}
                      <div className="bg-white border border-slate-100 shadow-sm rounded-xl p-6">
                        <h3 className="text-2xl font-semibold text-slate-900 mb-4">Follow-up Topics</h3>
                        <ul className="grid grid-cols-1 md:grid-cols-2 gap-3">
                          {result.quality_notes.qa_preparation.follow_up_topics?.map((topic, index) => (
                            <li key={index} className="flex items-start">
                              <span className="text-slate-400 mr-2">→</span>
                              <span className="text-slate-700">{topic}</span>
                            </li>
                          ))}
                        </ul>
                      </div>
                    </>
                  )}
                </div>
              </TabsContent>

              {/* Pitch Review View */}
              <TabsContent value="review" data-testid="review-content">
                <div className="space-y-6">
                  {result.quality_notes?.pitch_review && (
                    <>
                      {/* Overall Assessment */}
                      <div className="bg-gradient-to-r from-blue-50 to-purple-50 border border-slate-200 shadow-sm rounded-xl p-6">
                        <h3 className="text-2xl font-semibold text-slate-900 mb-3">Overall Assessment</h3>
                        <p className="text-slate-700 text-lg leading-relaxed">
                          {result.quality_notes.pitch_review.overall_assessment}
                        </p>
                      </div>

                      <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
                        {/* Strengths */}
                        <div className="bg-green-50 border border-green-200 shadow-sm rounded-xl p-6">
                          <h4 className="text-lg font-semibold text-green-900 mb-3">✓ Strengths</h4>
                          <ul className="space-y-2">
                            {result.quality_notes.pitch_review.strengths?.map((strength, index) => (
                              <li key={index} className="text-green-800 flex items-start">
                                <span className="mr-2">•</span>
                                <span>{strength}</span>
                              </li>
                            ))}
                          </ul>
                        </div>

                        {/* Priority Fixes */}
                        <div className="bg-amber-50 border border-amber-200 shadow-sm rounded-xl p-6">
                          <h4 className="text-lg font-semibold text-amber-900 mb-3">⚠ Priority Fixes</h4>
                          <ul className="space-y-2">
                            {result.quality_notes.pitch_review.priority_fixes?.map((fix, index) => (
                              <li key={index} className="text-amber-800 flex items-start">
                                <span className="mr-2">•</span>
                                <span>{fix}</span>
                              </li>
                            ))}
                          </ul>
                        </div>
                      </div>

                      {/* Logical Consistency Issues */}
                      {result.quality_notes.pitch_review.logical_consistency?.length > 0 && (
                        <div className="bg-white border border-slate-100 shadow-sm rounded-xl p-6">
                          <h3 className="text-xl font-semibold text-slate-900 mb-4">Logical Consistency</h3>
                          <div className="space-y-3">
                            {result.quality_notes.pitch_review.logical_consistency.map((issue, index) => (
                              <div key={index} className={`border-l-4 pl-4 py-2 ${
                                issue.severity === 'high' ? 'border-red-500' :
                                issue.severity === 'medium' ? 'border-yellow-500' : 'border-gray-400'
                              }`}>
                                <div className="flex justify-between items-start">
                                  <p className="font-medium text-slate-900">{issue.issue}</p>
                                  <span className={`text-xs px-2 py-1 rounded ${
                                    issue.severity === 'high' ? 'bg-red-100 text-red-700' :
                                    issue.severity === 'medium' ? 'bg-yellow-100 text-yellow-700' :
                                    'bg-gray-100 text-gray-700'
                                  }`}>{issue.severity}</span>
                                </div>
                                <p className="text-sm text-slate-600 mt-1">Location: {issue.location}</p>
                                <p className="text-sm text-slate-700 mt-2">💡 {issue.suggestion}</p>
                              </div>
                            ))}
                          </div>
                        </div>
                      )}

                      {/* Overstated Claims */}
                      {result.quality_notes.pitch_review.overstated_claims?.length > 0 && (
                        <div className="bg-white border border-slate-100 shadow-sm rounded-xl p-6">
                          <h3 className="text-xl font-semibold text-slate-900 mb-4">Overstated Claims</h3>
                          <div className="space-y-3">
                            {result.quality_notes.pitch_review.overstated_claims.map((claim, index) => (
                              <div key={index} className={`border-l-4 pl-4 py-2 ${
                                claim.severity === 'high' ? 'border-red-500' :
                                claim.severity === 'medium' ? 'border-yellow-500' : 'border-gray-400'
                              }`}>
                                <div className="flex justify-between items-start">
                                  <p className="font-medium text-slate-900">{claim.claim}</p>
                                  <span className={`text-xs px-2 py-1 rounded ${
                                    claim.severity === 'high' ? 'bg-red-100 text-red-700' :
                                    claim.severity === 'medium' ? 'bg-yellow-100 text-yellow-700' :
                                    'bg-gray-100 text-gray-700'
                                  }`}>{claim.severity}</span>
                                </div>
                                <p className="text-sm text-slate-600 mt-1">Location: {claim.location}</p>
                                <p className="text-sm text-slate-700 mt-2">💡 {claim.suggestion}</p>
                              </div>
                            ))}
                          </div>
                        </div>
                      )}

                      {/* Problem-Solution Mismatch */}
                      {result.quality_notes.pitch_review.problem_solution_mismatch?.length > 0 && (
                        <div className="bg-white border border-slate-100 shadow-sm rounded-xl p-6">
                          <h3 className="text-xl font-semibold text-slate-900 mb-4">Problem-Solution Alignment</h3>
                          <div className="space-y-3">
                            {result.quality_notes.pitch_review.problem_solution_mismatch.map((mismatch, index) => (
                              <div key={index} className={`border-l-4 pl-4 py-2 ${
                                mismatch.severity === 'high' ? 'border-red-500' :
                                mismatch.severity === 'medium' ? 'border-yellow-500' : 'border-gray-400'
                              }`}>
                                <div className="flex justify-between items-start">
                                  <p className="font-medium text-slate-900">{mismatch.issue}</p>
                                  <span className={`text-xs px-2 py-1 rounded ${
                                    mismatch.severity === 'high' ? 'bg-red-100 text-red-700' :
                                    mismatch.severity === 'medium' ? 'bg-yellow-100 text-yellow-700' :
                                    'bg-gray-100 text-gray-700'
                                  }`}>{mismatch.severity}</span>
                                </div>
                                <p className="text-sm text-slate-700 mt-2">💡 {mismatch.suggestion}</p>
                              </div>
                            ))}
                          </div>
                        </div>
                      )}
                    </>
                  )}
                </div>
              </TabsContent>
            </Tabs>
          </div>
        </div>
      )}
    </div>
  );
}

// Mermaid Diagram Component
function MermaidDiagram({ chart }) {
  const elementRef = useRef(null);
  const [svg, setSvg] = useState('');

  useEffect(() => {
    const renderDiagram = async () => {
      if (chart && elementRef.current) {
        try {
          const { svg } = await mermaid.render('mermaid-diagram', chart);
          setSvg(svg);
        } catch (error) {
          console.error('Mermaid render error:', error);
          setSvg('<div>Error rendering diagram</div>');
        }
      }
    };
    
    renderDiagram();
  }, [chart]);

  return (
    <div 
      ref={elementRef} 
      className="mermaid-container min-h-[600px] flex items-center justify-center"
      data-testid="mermaid-diagram"
      dangerouslySetInnerHTML={{ __html: svg }}
    />
  );
}

export default App;
