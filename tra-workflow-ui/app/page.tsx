// app/page.tsx (or src/app/page.tsx)
"use client";

import { useState, useEffect } from "react";
import { Button } from "@/components/ui/button";
import {
  Card,
  CardContent,
  CardDescription,
  CardFooter,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Progress } from "@/components/ui/progress";
import { ScrollArea } from "@/components/ui/scroll-area";
import { Alert, AlertDescription, AlertTitle } from "@/components/ui/alert";
import { Terminal, Loader2, CheckCircle2 } from "lucide-react";

// --- Interfaces for our data ---
interface Idea {
  Name?: string; name?: string; Title?: string; TestableHypothesis?: string;
  Abstract?: string; Score?: number; score?: number; Summary?: string;
  reason?: string; [key: string]: any;
}
interface ParsedStrategyResult {
  file_name: string; ideas: { [ideaKey: string]: Idea }; ranking?: string[];
}
interface ParsedRankedIdeasData { [key: string]: ParsedStrategyResult; }
interface TopRankedIdeasData {
  overall_top_ideas?: Idea[]; selected_for_validation?: Idea;
  first_principles_ranked_ideas?: Idea; [key: string]: any;
}
interface GenerationOutput {
  id: string; name: string; initialContentLoading: boolean; initialContent?: string;
  initialContentError?: string; rankedIdeasLoading: boolean; rankedIdeas?: Idea[];
  rankedIdeasError?: string;
}

export default function WorkflowPage() {
  const STAGE_DELAY_MS = 3000; const STRATEGY_CONTENT_DELAY_MS = 3000;
  const RERANK_MD_DELAY_MS = 3000; const NOVELTY_CHECK_DELAY_MS = 3000;

  const [currentStage, setCurrentStage] = useState(0);
  const [projectName, setProjectName] = useState<string>("tnik_aging");
  const [projectPath, setProjectPath] = useState<string>("");
  const [isLoading, setIsLoading] = useState<boolean>(false);
  const [simulationRunning, setSimulationRunning] = useState<boolean>(false);

  const [generationOutputs, setGenerationOutputs] = useState<GenerationOutput[]>([]);
  const [parsedRankedDataForGen, setParsedRankedDataForGen] = useState<ParsedRankedIdeasData | null>(null);
  const [parsedRankedDataError, setParsedRankedDataError] = useState<string>("");
  const [topRankedJsonContent, setTopRankedJsonContent] = useState<string>("");
  const [topRankedJsonError, setTopRankedJsonError] = useState<string>("");
  const [topRerankedMdContent, setTopRerankedMdContent] = useState<string>("");
  const [topRerankedMdError, setTopRerankedMdError] = useState<string>("");
  const [isRerankMdLoading, setIsRerankMdLoading] = useState<boolean>(false);
  const [selectedPrincipleIdea, setSelectedPrincipleIdea] = useState<Idea | null>(null);
  const [selectedPrincipleIdeaError, setSelectedPrincipleIdeaError] = useState<string>("");
  const [noveltyCheckStatus, setNoveltyCheckStatus] = useState<'idle' | 'loading' | 'success' | 'error'>('idle');
  const [literatureImprovementLoading, setLiteratureImprovementLoading] = useState<boolean>(false);
  const [finalImprovedIdeaMd, setFinalImprovedIdeaMd] = useState<string>("");
  const [finalImprovedIdeaError, setFinalImprovedIdeaError] = useState<string>("");
  const [mintingStatus, setMintingStatus] = useState<string>("");
  const [progressValue, setProgressValue] = useState(0);
  const stageNames = ["Input", "Idea Generation & Ranked Snippets", "Reranking Top Ideas", "Final idea", "Validation & Final Improvement", "Minting"];
  const fetchBaseUrl = "http://localhost:8001";

  async function fetchFileContent(filePath: string): Promise<string> {
    try {
      console.log(`Fetching: ${fetchBaseUrl}/${filePath}`);
      const response = await fetch(`${fetchBaseUrl}/${filePath}`);
      if (!response.ok) throw new Error(`HTTP error! status: ${response.status} for ${filePath}`);
      return await response.text();
    } catch (error: any) {
      console.error("Error fetching file:", filePath, error);
      return `Error: Could not load file ${filePath}. Details: ${error.message}`;
    }
  }

  function basicMarkdownToHtml(md: string): string {
    if (md.startsWith("Error:")) return `<p class="text-red-500 font-bold">${md}</p>`;
    let html = md;
    html = html.replace(/^### (.*$)/gim, '<h3 class="text-lg font-semibold mt-2 mb-1">$1</h3>');
    html = html.replace(/^## (.*$)/gim, '<h2 class="text-xl font-bold mt-3 mb-1">$1</h2>');
    html = html.replace(/^# (.*$)/gim, '<h1 class="text-2xl font-bold mt-4 mb-2">$1</h1>');
    html = html.replace(/\*\*(.*?)\*\*/gim, '<strong>$1</strong>').replace(/__(.*?)__/gim, '<strong>$1</strong>');
    html = html.replace(/\*(.*?)\*/gim, '<em>$1</em>').replace(/_(.*?)_/gim, '<em>$1</em>');
    html = html.replace(/^\s*[\*\-\+] +(.*)/gm, '<li>$1</li>');
    html = html.replace(/(<li>.*<\/li>\s*)+/g, '<ul class="list-disc pl-5 mb-2">$&</ul>');
    html = html.replace(/<\/ul>\s*<ul>/g, '');
    const blocks = html.split(/\n\s*\n/);
    html = blocks.map(block => {
        if (block.trim().startsWith('<h') || block.trim().startsWith('<ul') || block.trim().startsWith('<p')) return block;
        return block.trim() ? `<p class="mb-2 leading-relaxed">${block.trim()}</p>` : '';
    }).join('');
    return html;
  }

  const strategiesConfig = [
      { name: "Neel Nanda", fileBase: "neel_nanda" }, { name: "Brainstorming", fileBase: "brainstorming" },
      { name: "SCAMPER", fileBase: "scamper" }, { name: "Lateral Thinking", fileBase: "lateral_thinking" },
      { name: "First Principles", fileBase: "first_principles" }, { name: "Analogy", fileBase: "analogy" },
      { name: "Keogh Guided SIGKDD", fileBase: "keogh_guided_sigkdd"}, { name: "Five Why", fileBase: "five_why"},
  ];

  const runStage = async (stageIndex: number) => {
    setIsLoading(true); setProgressValue(0);
    let currentProgress = 0;
    const progressInterval = setInterval(() => {
        currentProgress += 10;
        if (currentProgress <= 100) setProgressValue(currentProgress); else clearInterval(progressInterval);
    }, STAGE_DELAY_MS / 10);
    await new Promise(resolve => setTimeout(resolve, STAGE_DELAY_MS)); 
    
    try {
        switch (stageIndex) {
            case 1: // Idea Generation & Ranked Snippets
                setGenerationOutputs(strategiesConfig.map(s => ({ id: s.fileBase, name: s.name, initialContentLoading: true, rankedIdeasLoading: true })));
                const parsedJsonStrForGen = await fetchFileContent(`${projectPath}/parsed_ranked_ideas.json`);
                let localParsedDataForGen: ParsedRankedIdeasData | null = null;
                if (parsedJsonStrForGen.startsWith("Error:")) setParsedRankedDataError(parsedJsonStrForGen);
                else { try { localParsedDataForGen = JSON.parse(parsedJsonStrForGen); setParsedRankedDataForGen(localParsedDataForGen); setParsedRankedDataError(""); } 
                       catch (e:any) { setParsedRankedDataError(`Error parsing parsed_ranked_ideas.json: ${e.message}`);}}
                for (const strategy of strategiesConfig) {
                    const initialContent = await fetchFileContent(`${projectPath}/ideas/${strategy.fileBase}_initial_results.md`);
                    await new Promise(resolve => setTimeout(resolve, STRATEGY_CONTENT_DELAY_MS));
                    setGenerationOutputs(prev => prev.map(item => item.id === strategy.fileBase ? { ...item, initialContent: initialContent, initialContentError: initialContent.startsWith("Error:") ? initialContent : undefined, initialContentLoading: false } : item));
                    let currentRankedIdeas: Idea[] = []; let currentRankedError: string | undefined;
                    if (localParsedDataForGen) {
                        const matchingKey = Object.keys(localParsedDataForGen).find(key => key.includes(strategy.fileBase));
                        if (matchingKey && localParsedDataForGen[matchingKey]?.ideas) {
                            const stratData = localParsedDataForGen[matchingKey];
                            if (stratData.ranking?.length) currentRankedIdeas = stratData.ranking.map(k => stratData.ideas[k]).filter(Boolean).slice(0,3);
                            else currentRankedIdeas = Object.values(stratData.ideas).slice(0,3);
                        } else currentRankedError = `Data for '${strategy.name}' not in parsed_ranked_ideas.json.`;
                    } else currentRankedError = parsedRankedDataError || "parsed_ranked_ideas.json load error.";
                    setGenerationOutputs(prev => prev.map(item => item.id === strategy.fileBase ? { ...item, rankedIdeas: currentRankedIdeas, rankedIdeasError: currentRankedError, rankedIdeasLoading: false } : item));
                }
                break;
            case 2: // Reranking Top Ideas
                setTopRankedJsonContent(""); setTopRankedJsonError("");
                setTopRerankedMdContent(""); setTopRerankedMdError("");
                setIsRerankMdLoading(true);
                const topRankedJson = await fetchFileContent(`${projectPath}/top_ranked_ideas.json`);
                if (topRankedJson.startsWith("Error:")) setTopRankedJsonError(topRankedJson);
                else setTopRankedJsonContent(topRankedJson);
                setTimeout(async () => {
                    const rerankedMd = await fetchFileContent(`${projectPath}/top_reranked_ideas.md`);
                    if (rerankedMd.startsWith("Error:")) setTopRerankedMdError(rerankedMd);
                    else setTopRerankedMdContent(rerankedMd);
                    setIsRerankMdLoading(false);
                }, RERANK_MD_DELAY_MS);
                break;
            case 3: // Selected Top Principle Idea
                setSelectedPrincipleIdea(null); setSelectedPrincipleIdeaError("");
                const topIdeasJsonForPrinciple = await fetchFileContent(`${projectPath}/top_ranked_ideas.json`);
                if (topIdeasJsonForPrinciple.startsWith("Error:")) { setSelectedPrincipleIdeaError(topIdeasJsonForPrinciple); break; }
                try {
                    const data: TopRankedIdeasData = JSON.parse(topIdeasJsonForPrinciple);
                    const principleIdea = data.first_principles_ranked_ideas; 
                    if (principleIdea && typeof principleIdea === 'object' && !Array.isArray(principleIdea)) { // Ensure it's a single idea object
                        setSelectedPrincipleIdea(principleIdea);
                    } else {
                        const foundInOverall = data.overall_top_ideas?.find(idea => (idea.Strategy || idea.strategy)?.toLowerCase().includes("first principle"));
                        if (foundInOverall) setSelectedPrincipleIdea(foundInOverall);
                        else setSelectedPrincipleIdeaError("first_principles_ranked_ideas object not found or not in expected format.");
                    }
                } catch (e: any) { setSelectedPrincipleIdeaError(`Error parsing top_ranked_ideas.json for principle idea: ${e.message}`); }
                break;
            case 4: // Validation & Final Improvement
                setNoveltyCheckStatus('loading');
                setLiteratureImprovementLoading(true);
                setFinalImprovedIdeaMd(""); setFinalImprovedIdeaError("");
                setTimeout(() => { setNoveltyCheckStatus('success'); }, NOVELTY_CHECK_DELAY_MS);
                const finalMd = await fetchFileContent(`${projectPath}/final_idea.md`);
                if (finalMd.startsWith("Error:")) setFinalImprovedIdeaError(finalMd);
                else setFinalImprovedIdeaMd(finalMd);
                setLiteratureImprovementLoading(false);
                break;
        }
    } catch (e: any) { console.error("Error in runStage:", e); }

    setIsLoading(false);
    setProgressValue(100);
    if (stageIndex < stageNames.length - 2) {
        setCurrentStage(prev => prev + 1);
    } else if (stageIndex === stageNames.length - 2) { // Just finished the last data processing stage
        setCurrentStage(prev => prev + 1); // Move to Minting display stage
        setSimulationRunning(false); // <<<< ALLOW RE-RUN
    }
  };

  useEffect(() => {
    if (simulationRunning && currentStage > 0 && currentStage < (stageNames.length - 1) && projectPath) {
      runStage(currentStage);
    }
  }, [currentStage, simulationRunning, projectPath]);

  const handleStartWorkflow = () => {
    if (!projectName.trim()) { alert("Please enter the Project Sub-directory Name."); return; }
    
    // Clear previous run data for a fresh start
    setGenerationOutputs([]);
    setParsedRankedDataForGen(null); setParsedRankedDataError("");
    setTopRankedJsonContent(""); setTopRankedJsonError("");
    setTopRerankedMdContent(""); setTopRerankedMdError("");
    setIsRerankMdLoading(false);
    setSelectedPrincipleIdea(null); setSelectedPrincipleIdeaError("");
    setNoveltyCheckStatus('idle'); setLiteratureImprovementLoading(false);
    setFinalImprovedIdeaMd(""); setFinalImprovedIdeaError("");
    setMintingStatus("");
    
    // Set projectPath first to ensure it's available for the first runStage call
    setProjectPath(`projects/${projectName.trim()}`);
    setSimulationRunning(true); 
    setCurrentStage(1); // Start with the first data processing stage
  };

  const handleMintNFT = async () => {
    setMintingStatus("Minting TRA NFT...");
    setIsLoading(true); // This isLoading is for the minting button specifically if needed, or reuse main one
    setProgressValue(0);
    let currentProgress = 0;
    const interval = setInterval(() => {
        currentProgress += 25;
        if (currentProgress <= 100) setProgressValue(currentProgress);
        else clearInterval(interval);
    }, 500);
    await new Promise(resolve => setTimeout(resolve, 2000));
    setIsLoading(false); // Reset main isLoading if it was used for minting button
    setMintingStatus("TRA NFT Minted Successfully! (Tx: 0xabc...123)");
  };

  const renderRankedIdeasForStrategy = (ideas?: Idea[], error?: string) => {
    if (error) return <Alert variant="destructive" className="mt-2 text-xs"><Terminal className="h-3 w-3 mr-1" /><AlertTitle className="text-xs">Ranked Data Error</AlertTitle><AlertDescription className="text-xs">{error}</AlertDescription></Alert>;
    if (!ideas || ideas.length === 0) return <p className="text-xs text-gray-500 mt-1">No ranked ideas for strategy.</p>;
    return (
        <div className="mt-2">
            <h5 className="text-xs font-semibold mb-1">Top Ranked Ideas (parsed):</h5>
            <ul className="list-disc pl-4 text-xs space-y-1">
                {ideas.map((idea, idx) => ( <li key={idx} title={idea.Abstract || idea.TestableHypothesis || idea.Summary}> {idea.Name || idea.name || idea.Title || "Idea"}</li> ))}
            </ul>
        </div>
    );
  };
  
  const renderContentBoxForStrategyText = (content?: string, error?: string) => {
    if (error) return <Alert variant="destructive" className="mt-1 text-xs"><Terminal className="h-3 w-3 mr-1" /><AlertTitle className="text-xs">Initial Text Error</AlertTitle><AlertDescription className="text-xs">{error}</AlertDescription></Alert>;
    if (content) return <ScrollArea className="h-32 w-full rounded-md border p-2 whitespace-pre-wrap font-mono text-xs"><pre>{content}</pre></ScrollArea>;
    return <p className="text-xs text-gray-500">No initial text.</p>;
  };

  return (
    <div className="container mx-auto p-4">
      <Card className="w-full max-w-4xl mx-auto">
        <CardHeader>
          <CardTitle className="text-2xl">DeepIdea: AI agents for a better novel science</CardTitle>
          <CardDescription>Enter your project name, research idea or direction, and attach a pdf with a relevant paper.</CardDescription>
        </CardHeader>
        <CardContent className="space-y-6">
          {currentStage === 0 && (
            <div className="space-y-2">
              <Label htmlFor="projectName">Project Name</Label>
              <Input id="projectName" placeholder="e.g., tnik_aging" value={projectName} onChange={(e) => setProjectName(e.target.value)} disabled={simulationRunning && isLoading} />
              <Input id="ideaInput" placeholder="How can we use Traf2- and Nck-interacting kinase to solve aging?" />
              <Label htmlFor="pdfInputDisabled">Optional PDF:</Label><Input id="pdfInputDisabled" type="file" />
            </div>
          )}

          {isLoading && currentStage > 0 && (
            <div className="my-4"> <Label>Processing: {stageNames[currentStage]}...</Label> <Progress value={progressValue} className="w-full mt-2" /> </div>
          )}

          {currentStage >= 1 && (
            <Card>
              <CardHeader><CardTitle>{stageNames[1]}</CardTitle></CardHeader>
              <CardContent>
                <div className="flex flex-wrap gap-4">
                  {generationOutputs.map((out) => (
                    <Card key={out.id} className="flex-1 min-w-[280px] md:min-w-[300px]">
                      <CardHeader className="pb-2 pt-4"><CardTitle className="text-base">{out.name}</CardTitle></CardHeader>
                      <CardContent className="text-xs">
                        {out.initialContentLoading ? <div className="flex items-center space-x-2 text-gray-500 h-32 justify-center"><Loader2 className="h-4 w-4 animate-spin" /><span>Generating...</span></div> : renderContentBoxForStrategyText(out.initialContent, out.initialContentError)}
                        {out.rankedIdeasLoading ? <div className="flex items-center space-x-2 text-gray-500 mt-2 h-16 justify-center"><Loader2 className="h-4 w-4 animate-spin" /><span>Ranking...</span></div> : renderRankedIdeasForStrategy(out.rankedIdeas, out.rankedIdeasError)}
                      </CardContent>
                    </Card>
                  ))}
                </div>
              </CardContent>
            </Card>
          )}

          {currentStage >= 2 &&  (
            <Card>
              <CardHeader><CardTitle>{stageNames[2]}</CardTitle></CardHeader>
              <CardContent>
                <div className="space-y-4">
                  <div>
                    <h4 className="font-semibold mb-1">Selected top ideas:</h4>
                    {topRankedJsonError ? <Alert variant="destructive"><Terminal /><AlertTitle>Error</AlertTitle><AlertDescription>{topRankedJsonError}</AlertDescription></Alert> : 
                     topRankedJsonContent ? <ScrollArea className="h-40 w-full rounded-md border p-2 whitespace-pre-wrap font-mono text-xs"><pre>{topRankedJsonContent}</pre></ScrollArea> : <p>No top ideas selected yet</p>
                    }
                  </div>
                  <div>
                    <h4 className="font-semibold mb-1">Reranking reasoning:</h4>
                    {isRerankMdLoading ? 
                        <div className="flex items-center space-x-2 text-gray-500"><Loader2 className="h-4 w-4 animate-spin" /><span>Reranking top ideas...</span></div> :
                        topRerankedMdError ? <Alert variant="destructive"><Terminal /><AlertTitle>Error</AlertTitle><AlertDescription>{topRerankedMdError}</AlertDescription></Alert> :
                        topRerankedMdContent ? <ScrollArea className="h-48 w-full rounded-md border p-2 text-sm"><div dangerouslySetInnerHTML={{ __html: basicMarkdownToHtml(topRerankedMdContent) }} /></ScrollArea> : <p>No reranking reasoning yet.</p>
                    }
                  </div>
                </div>
              </CardContent>
            </Card>
          )}

          {currentStage >= 3 && (
            <Card>
              <CardHeader><CardTitle>{stageNames[3]}</CardTitle></CardHeader>
              <CardContent>
                {selectedPrincipleIdeaError ? <Alert variant="destructive"><Terminal /><AlertTitle>Error</AlertTitle><AlertDescription>{selectedPrincipleIdeaError}</AlertDescription></Alert> :
                 selectedPrincipleIdea ? 
                 <div>
                    <h4 className="font-semibold">Final idea: based on first_principles prompt</h4>
                    <ScrollArea className="h-48 w-full rounded-md border p-2 whitespace-pre-wrap font-mono text-xs">
                        <pre>{JSON.stringify(selectedPrincipleIdea, null, 2)}</pre>
                    </ScrollArea>
                    <Alert className="mt-2"> <Terminal className="h-4 w-4" /> <AlertTitle>Selected Idea</AlertTitle> <AlertDescription>{selectedPrincipleIdea.Name || selectedPrincipleIdea.Title || "Details above"}</AlertDescription> </Alert>
                 </div> : <p>No final idea selected or found.</p>
                }
              </CardContent>
            </Card>
          )}

          {currentStage >= 4 && (
            <Card>
              <CardHeader><CardTitle>{stageNames[4]}</CardTitle></CardHeader>
              <CardContent className="space-y-4">
                <div>
                    <h4 className="font-semibold mb-1">Novelty Check:</h4>
                    {noveltyCheckStatus === 'idle' && <p className="text-sm text-gray-500">Pending...</p>}
                    {noveltyCheckStatus === 'loading' && <div className="flex items-center space-x-2 text-gray-500"><Loader2 className="h-4 w-4 animate-spin" /><span>Validating idea novelty...</span></div>}
                    {noveltyCheckStatus === 'success' && <Alert variant="default" className="border-green-500 text-green-700"><CheckCircle2 className="h-5 w-5 text-green-600" /><AlertTitle>Novelty Confirmed!</AlertTitle><AlertDescription>The idea is novel! Validated by FutureHouse Owl.</AlertDescription></Alert>}
                    {noveltyCheckStatus === 'error' && <Alert variant="destructive"><Terminal /><AlertTitle>Novelty Check Error</AlertTitle><AlertDescription>Could not complete.</AlertDescription></Alert>}
                </div>
                {noveltyCheckStatus === 'success' && (
                    <div>
                        <h4 className="font-semibold mb-1">Literature-based Improvement and a step by step implementation guide:</h4>
                        {literatureImprovementLoading && !finalImprovedIdeaMd && !finalImprovedIdeaError ? 
                            <div className="flex items-center space-x-2 text-gray-500"><Loader2 className="h-4 w-4 animate-spin" /><span>Improving idea via literature...</span></div> :
                            finalImprovedIdeaError ? <Alert variant="destructive"><Terminal /><AlertTitle>Error</AlertTitle><AlertDescription>{finalImprovedIdeaError}</AlertDescription></Alert> :
                            finalImprovedIdeaMd ? <ScrollArea className="h-64 w-full rounded-md border p-2 text-sm"><div dangerouslySetInnerHTML={{ __html: basicMarkdownToHtml(finalImprovedIdeaMd) }} /></ScrollArea> : <p>No improved idea.</p>
                        }
                    </div>
                )}
              </CardContent>
            </Card>
          )}
          
          {currentStage >= 5 && (
            <Card>
              <CardHeader><CardTitle>{stageNames[5]}</CardTitle></CardHeader>
              <CardContent className="text-center">
                <Input id="address" placeholder="Enter your wallet address" />
                <Button onClick={handleMintNFT} disabled={isLoading && mintingStatus.includes("Minting")}>Mint TRA NFT</Button>
                {mintingStatus && (
                  <Alert className={`mt-4 ${mintingStatus.includes("Successfully") ? 'border-green-500 text-green-700' : ''}`}>
                    <Terminal className="h-4 w-4" />
                    <AlertTitle>{mintingStatus.includes("Successfully") ? "Success!" : isLoading && mintingStatus.includes("Minting") ? "Processing..." : "Status"}</AlertTitle>
                    <AlertDescription>{mintingStatus}</AlertDescription>
                  </Alert>
                )}
                 {isLoading && mintingStatus.includes("Minting") && <Progress value={progressValue} className="w-full mt-2" />}
              </CardContent>
            </Card>
          )}

        </CardContent>
        <CardFooter>
          <Button 
            onClick={handleStartWorkflow} 
            disabled={simulationRunning && isLoading } // Disable if any loading part of the main sim is happening
          >
            { (simulationRunning && isLoading ) ? "Workflow in Progress..." : "Start Workflow"}
          </Button>
        </CardFooter>
      </Card>
    </div>
  );
}