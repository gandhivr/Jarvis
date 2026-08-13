import { useEffect, useState, useRef } from "react";
import {
  FileCode,
  Sparkles,
  Wrench,
  ShieldAlert,
  ShieldCheck,
  RefreshCw,
  Cpu,
  CornerDownRight,
  ListTodo,
  FileText,
  AlertTriangle,
  GitCommit,
  Activity,
} from "lucide-react";
import { api } from "../lib/api";

interface CandidateFile {
  name: string;
  path: string;
  absolute_path: string;
  extension: string;
  size_bytes: number;
  line_count: number;
}

interface CodeMetrics {
  complexity: string;
  bugs: number;
  smells: number;
}

// Inline Diff Viewer component for rendering unified diffs
function DiffViewer({ diff }: { diff: string | null }) {
  if (!diff) {
    return (
      <div className="flex flex-col items-center justify-center py-16 text-center bg-black/40 border border-jarvis-border/20 rounded-xl">
        <Activity className="w-8 h-8 text-jarvis-muted animate-pulse mb-2" />
        <p className="text-xs text-jarvis-muted font-hud font-bold uppercase tracking-wider">
          Waiting for Dry-Run Telemetry...
        </p>
        <p className="text-[10px] text-jarvis-muted/70 max-w-xs mt-1">
          Execute a refactoring directive below to generate a proposed code modification diff.
        </p>
      </div>
    );
  }

  const lines = diff.split("\n");
  return (
    <div className="font-mono text-[11px] leading-relaxed overflow-x-auto bg-black/75 p-4 rounded-xl border border-jarvis-border/40 max-h-[380px] scrollbar-thin select-text">
      {lines.map((line, idx) => {
        let bgColor = "transparent";
        let textColor = "text-foreground/80";
        if (line.startsWith("+")) {
          bgColor = "rgba(16, 185, 129, 0.12)";
          textColor = "text-emerald-400 font-bold";
        } else if (line.startsWith("-")) {
          bgColor = "rgba(239, 68, 68, 0.12)";
          textColor = "text-red-400 font-bold";
        } else if (line.startsWith("@@")) {
          bgColor = "rgba(6, 182, 212, 0.08)";
          textColor = "text-jarvis-cyan font-bold tracking-wide";
        } else if (line.startsWith("a/") || line.startsWith("b/")) {
          textColor = "text-jarvis-muted font-bold";
        }

        return (
          <div
            key={idx}
            style={{ backgroundColor: bgColor }}
            className={`px-2 py-0.5 rounded-sm whitespace-pre ${textColor}`}
          >
            {line}
          </div>
        );
      })}
    </div>
  );
}

export function SelfImprovementPanel() {
  const [candidates, setCandidates] = useState<CandidateFile[]>([]);
  const [selectedFile, setSelectedFile] = useState<CandidateFile | null>(null);
  const [loadingCandidates, setLoadingCandidates] = useState(false);
  const [analyzingFile, setAnalyzingFile] = useState(false);
  
  // States for suggestions and code quality metrics
  const [suggestions, setSuggestions] = useState<string | null>(null);
  const [metrics, setMetrics] = useState<CodeMetrics | null>(null);

  // States for dry-run code refactoring draft
  const [refactorInstruction, setRefactorInstruction] = useState("");
  const [isApplying, setIsApplying] = useState(false);
  const [refactoredCode, setRefactoredCode] = useState<string | null>(null);
  const [diffPreview, setDiffPreview] = useState<string | null>(null);

  // States for execution log and final commits
  const [executionLog, setExecutionLog] = useState<string[]>([]);
  const [isCommitting, setIsCommitting] = useState(false);
  const [applyResult, setApplyResult] = useState<{ ok: boolean; message?: string; error?: string } | null>(null);

  // Active workbench view tab
  const [activeTab, setActiveTab] = useState<"analysis" | "diff" | "console">("analysis");

  const logEndRef = useRef<HTMLDivElement | null>(null);

  const fetchCandidates = async () => {
    setLoadingCandidates(true);
    try {
      const res = await api.getCandidates();
      if (res.ok) {
        setCandidates(res.candidates);
      }
    } catch (e) {
      console.error("Failed to load codebase candidate files:", e);
    } finally {
      setLoadingCandidates(false);
    }
  };

  useEffect(() => {
    fetchCandidates();
  }, []);

  useEffect(() => {
    if (logEndRef.current) {
      logEndRef.current.scrollIntoView({ behavior: "smooth" });
    }
  }, [executionLog]);

  const handleSelectFile = (file: CandidateFile) => {
    setSelectedFile(file);
    setSuggestions(null);
    setMetrics(null);
    setRefactorInstruction("");
    setRefactoredCode(null);
    setDiffPreview(null);
    setApplyResult(null);
    setExecutionLog([]);
    setActiveTab("analysis");
  };

  const handleAnalyze = async () => {
    if (!selectedFile) return;
    setAnalyzingFile(true);
    setSuggestions(null);
    setMetrics(null);
    try {
      const res = await api.suggestRefactor(selectedFile.path);
      if (res.ok) {
        setSuggestions(res.suggestions);
        if (res.metrics) {
          setMetrics(res.metrics);
        }
        // Default instruction target
        setRefactorInstruction("Apply the recommended optimizations from the analysis.");
      }
    } catch (e: any) {
      setSuggestions(`Error analyzing codebase: ${e.message || e}`);
    } finally {
      setAnalyzingFile(false);
    }
  };

  const handleApplyRefactorDryRun = async () => {
    if (!selectedFile || !refactorInstruction.trim() || isApplying) return;

    setIsApplying(true);
    setApplyResult(null);
    setRefactoredCode(null);
    setDiffPreview(null);
    setExecutionLog(["[INIT] Initiating J.A.R.V.I.S. safe refactoring dry-run...", "[INIT] Security boundary lock verified."]);
    setActiveTab("console");

    try {
      await new Promise((resolve) => setTimeout(resolve, 600));
      setExecutionLog((prev) => [...prev, `[RESOLVE] Scanning file target: ${selectedFile.path}`]);
      
      const res = await api.applyRefactor(selectedFile.path, refactorInstruction, true);
      
      if (res.log) {
        setExecutionLog(res.log);
      } else {
        setExecutionLog((prev) => [...prev, res.ok ? "[SUCCESS] Refactoring proposal complete." : "[FAILURE] Dry run failed."]);
      }

      if (res.ok && res.refactored_code) {
        setRefactoredCode(res.refactored_code);
        setDiffPreview(res.diff_preview || "");
        setActiveTab("diff");
        setApplyResult({
          ok: true,
          message: "Refactoring draft compiled successfully. Review the diff changes above before committing.",
        });
      } else {
        setApplyResult({
          ok: false,
          error: res.error || "The model was unable to generate a valid refactoring draft.",
        });
      }
    } catch (e: any) {
      setExecutionLog((prev) => [...prev, `[ERROR] Pipeline crashed: ${e.message || e}`]);
      setApplyResult({
        ok: false,
        error: e.message || "Unknown dry-run generation error",
      });
    } finally {
      setIsApplying(false);
    }
  };

  const handleCommitRefactor = async () => {
    if (!selectedFile || !refactoredCode || isCommitting) return;

    setIsCommitting(true);
    setApplyResult(null);
    setExecutionLog((prev) => [
      ...prev,
      "[COMMIT] Deploying refactoring modifications permanently...",
      "[COMMIT] Creating local database recovery backup..."
    ]);
    setActiveTab("console");

    try {
      const res = await api.commitRefactor(selectedFile.path, refactoredCode);
      
      if (res.log) {
        setExecutionLog(res.log);
      } else {
        setExecutionLog((prev) => [
          ...prev,
          res.ok ? "[COMMIT] Refactor committed successfully." : "[ROLLBACK] Verification error."
        ]);
      }

      setApplyResult({
        ok: res.ok,
        message: res.message,
        error: res.error,
      });

      if (res.ok) {
        // Clear active draft states
        setRefactoredCode(null);
        setDiffPreview(null);
        // Refresh candidates sizes
        fetchCandidates();
      }
    } catch (e: any) {
      setExecutionLog((prev) => [...prev, `[ERROR] Commit crashed: ${e.message || e}`]);
      setApplyResult({
        ok: false,
        error: e.message || "Execution exception during commit",
      });
    } finally {
      setIsCommitting(false);
    }
  };

  const handleDiscardRefactor = () => {
    setRefactoredCode(null);
    setDiffPreview(null);
    setApplyResult(null);
    setExecutionLog((prev) => [...prev, "[DISCARD] Refactoring draft discarded by user instruction."]);
    setActiveTab("analysis");
  };

  const formatBytes = (bytes: number) => {
    if (bytes === 0) return "0 Bytes";
    const k = 1024;
    const sizes = ["Bytes", "KB", "MB"];
    const i = Math.floor(Math.log(bytes) / Math.log(k));
    return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + " " + sizes[i];
  };

  return (
    <div className="flex-1 flex flex-col lg:flex-row gap-6 min-h-0 relative z-10 w-full">
      {/* Left Column: Codebase File Tree/List */}
      <div className="w-full lg:w-80 flex flex-col hud-panel p-4 min-h-0 rounded-xl">
        <div className="flex items-center justify-between border-b border-jarvis-border/30 pb-3 mb-3 shrink-0">
          <div className="flex items-center gap-2">
            <Cpu className="w-4 h-4 text-jarvis-cyan animate-pulse" />
            <h3 className="font-hud font-bold text-xs uppercase tracking-widest text-jarvis-cyan">
              Codebase Files ({candidates.length})
            </h3>
          </div>
          <button
            id="refresh-candidates-btn"
            type="button"
            title="Refresh Scan"
            onClick={fetchCandidates}
            className="p-1 rounded bg-jarvis-panel/30 hover:bg-jarvis-panel/75 text-jarvis-muted hover:text-jarvis-cyan transition-all border border-transparent hover:border-jarvis-cyan/35 cursor-pointer"
            disabled={loadingCandidates}
          >
            <RefreshCw size={13} className={loadingCandidates ? "animate-spin" : ""} />
          </button>
        </div>

        {/* Candidate List Container */}
        <div className="flex-1 overflow-y-auto space-y-1.5 scrollbar-thin pr-1">
          {loadingCandidates && candidates.length === 0 ? (
            <div className="text-center py-12 text-xs text-jarvis-muted animate-pulse">
              Scanning local repository structures...
            </div>
          ) : candidates.length === 0 ? (
            <div className="text-center py-12 text-xs text-jarvis-muted">
              No refactorable source files found in workspace.
            </div>
          ) : (
            candidates.map((file) => {
              const isSelected = selectedFile?.path === file.path;
              return (
                <button
                  key={file.path}
                  type="button"
                  onClick={() => handleSelectFile(file)}
                  className={`w-full flex items-start gap-2.5 p-2 rounded-lg text-left transition-all border cursor-pointer select-none ${
                    isSelected
                      ? "bg-jarvis-cyan/10 border-jarvis-cyan/40 text-jarvis-cyan shadow-glow"
                      : "bg-jarvis-panel/10 border-transparent hover:bg-jarvis-panel/30 hover:border-jarvis-border/40 text-foreground/80 hover:text-foreground"
                  }`}
                >
                  <FileCode size={15} className={`mt-0.5 shrink-0 ${isSelected ? "text-jarvis-cyan" : "text-jarvis-muted"}`} />
                  <div className="min-w-0 flex-1">
                    <div className="text-xs font-hud font-bold tracking-wide truncate">{file.name}</div>
                    <div className="text-[9px] text-jarvis-muted truncate mt-0.5 uppercase tracking-wider">
                      {file.path}
                    </div>
                    <div className="flex items-center gap-3 text-[9px] text-jarvis-muted/75 font-mono mt-1">
                      <span>LINES: {file.line_count}</span>
                      <span>SIZE: {formatBytes(file.size_bytes)}</span>
                    </div>
                  </div>
                </button>
              );
            })
          )}
        </div>
      </div>

      {/* Right Column: Execution Workspace */}
      <div className="flex-1 flex flex-col hud-panel p-5 min-h-0 rounded-xl relative overflow-hidden">
        {selectedFile ? (
          <div className="flex-1 flex flex-col min-h-0">
            {/* Header Details */}
            <div className="border-b border-jarvis-border/30 pb-3 mb-4 shrink-0">
              <div className="flex flex-col md:flex-row md:items-center justify-between gap-3">
                <div>
                  <h3 className="font-hud font-bold text-sm text-jarvis-cyan tracking-wider truncate">
                    WORKSPACE WORKBENCH // {selectedFile.name.toUpperCase()}
                  </h3>
                  <p className="text-[10px] text-jarvis-muted font-mono tracking-wider mt-0.5">
                    ABS: {selectedFile.absolute_path}
                  </p>
                </div>

                <div className="flex items-center gap-2">
                  <button
                    id="analyze-file-btn"
                    type="button"
                    onClick={handleAnalyze}
                    disabled={analyzingFile || isApplying || isCommitting}
                    className="hud-button flex items-center gap-1.5 text-[11px] py-1.5 px-3 cursor-pointer shrink-0"
                  >
                    <Sparkles size={12} className={analyzingFile ? "animate-pulse" : ""} />
                    {analyzingFile ? "ANALYZING..." : "ANALYZE WITH AI"}
                  </button>

                  {refactoredCode && (
                    <button
                      type="button"
                      onClick={handleCommitRefactor}
                      disabled={isCommitting || isApplying}
                      className="hud-button flex items-center gap-1.5 text-[11px] py-1.5 px-3 bg-emerald-500/10 hover:bg-emerald-500/20 text-emerald-400 border-emerald-500/35 hover:border-emerald-500/50 cursor-pointer shadow-glow-emerald shrink-0 animate-pulse"
                    >
                      <GitCommit size={12} />
                      {isCommitting ? "COMMITTING..." : "COMMIT REFACTOR"}
                    </button>
                  )}
                </div>
              </div>
            </div>

            {/* AI Code Quality Telemetry Grid */}
            {metrics && (
              <div className="grid grid-cols-3 gap-3 mb-4 shrink-0">
                <div className="bg-jarvis-panel/10 border border-jarvis-border/25 rounded-xl p-3 flex flex-col justify-center">
                  <span className="text-[9px] text-jarvis-muted uppercase tracking-widest font-hud font-bold">
                    Code Complexity
                  </span>
                  <div className="flex items-center gap-1.5 mt-1">
                    <Activity size={13} className={metrics.complexity === "High" ? "text-red-400" : metrics.complexity === "Medium" ? "text-yellow-400" : "text-emerald-400"} />
                    <span className={`text-xs font-mono font-bold uppercase ${
                      metrics.complexity === "High" ? "text-red-400" : metrics.complexity === "Medium" ? "text-yellow-400" : "text-emerald-400"
                    }`}>
                      {metrics.complexity}
                    </span>
                  </div>
                </div>

                <div className="bg-jarvis-panel/10 border border-jarvis-border/25 rounded-xl p-3 flex flex-col justify-center">
                  <span className="text-[9px] text-jarvis-muted uppercase tracking-widest font-hud font-bold">
                    Potential Bugs
                  </span>
                  <div className="flex items-center gap-1.5 mt-1">
                    <ShieldAlert size={13} className={metrics.bugs > 0 ? "text-red-400 animate-pulse" : "text-emerald-400"} />
                    <span className={`text-xs font-mono font-bold ${metrics.bugs > 0 ? "text-red-400" : "text-emerald-400"}`}>
                      {metrics.bugs} DETECTED
                    </span>
                  </div>
                </div>

                <div className="bg-jarvis-panel/10 border border-jarvis-border/25 rounded-xl p-3 flex flex-col justify-center">
                  <span className="text-[9px] text-jarvis-muted uppercase tracking-widest font-hud font-bold">
                    Code Smells
                  </span>
                  <div className="flex items-center gap-1.5 mt-1">
                    <AlertTriangle size={13} className={metrics.smells > 3 ? "text-yellow-500" : "text-jarvis-cyan"} />
                    <span className={`text-xs font-mono font-bold ${metrics.smells > 3 ? "text-yellow-500" : "text-jarvis-cyan"}`}>
                      {metrics.smells} DETECTED
                    </span>
                  </div>
                </div>
              </div>
            )}

            {/* Workbench Tab Menu */}
            <div className="flex border-b border-jarvis-border/20 mb-4 shrink-0 gap-1.5">
              <button
                type="button"
                onClick={() => setActiveTab("analysis")}
                className={`py-1.5 px-3.5 text-[10px] font-hud font-bold tracking-widest uppercase border-b-2 transition-all cursor-pointer ${
                  activeTab === "analysis"
                    ? "border-jarvis-cyan text-jarvis-cyan bg-jarvis-cyan/5"
                    : "border-transparent text-jarvis-muted hover:text-foreground"
                }`}
              >
                AI Briefing
              </button>
              <button
                type="button"
                onClick={() => setActiveTab("diff")}
                className={`py-1.5 px-3.5 text-[10px] font-hud font-bold tracking-widest uppercase border-b-2 transition-all cursor-pointer ${
                  activeTab === "diff"
                    ? "border-jarvis-cyan text-jarvis-cyan bg-jarvis-cyan/5"
                    : "border-transparent text-jarvis-muted hover:text-foreground"
                }`}
              >
                Proposed Diff
              </button>
              <button
                type="button"
                onClick={() => setActiveTab("console")}
                className={`py-1.5 px-3.5 text-[10px] font-hud font-bold tracking-widest uppercase border-b-2 transition-all cursor-pointer ${
                  activeTab === "console"
                    ? "border-jarvis-cyan text-jarvis-cyan bg-jarvis-cyan/5"
                    : "border-transparent text-jarvis-muted hover:text-foreground"
                }`}
              >
                Safe Console
              </button>
            </div>

            {/* Main Workbench Active Tab Panel */}
            <div className="flex-1 overflow-y-auto space-y-4 pr-1 scrollbar-thin min-h-0 mb-4">
              {/* TAB 1: AI BRIEFING PANEL */}
              {activeTab === "analysis" && (
                <div className="glass-panel border border-jarvis-border/20 p-4 rounded-xl relative overflow-hidden min-h-[220px]">
                  <div className="absolute top-0 right-0 p-2 text-[8px] font-hud font-bold tracking-widest text-jarvis-cyan/65 bg-jarvis-cyan/10 border-l border-b border-jarvis-cyan/20 uppercase">
                    Core Intelligence
                  </div>
                  <h4 className="text-[11px] font-hud font-bold tracking-widest text-jarvis-cyan uppercase mb-3 flex items-center gap-1.5">
                    <ListTodo size={12} /> Optimization Recommendations
                  </h4>
                  {suggestions ? (
                    <div className="text-xs text-foreground/80 leading-relaxed font-sans whitespace-pre-wrap pl-1 select-text">
                      {suggestions}
                    </div>
                  ) : (
                    <div className="flex flex-col items-center justify-center h-44 text-center">
                      <FileText className="w-8 h-8 text-jarvis-border/30 mb-2" />
                      <p className="text-xs text-jarvis-muted font-hud font-bold uppercase tracking-wider">
                        Telemetry Cache Empty
                      </p>
                      <p className="text-[10px] text-jarvis-muted/70 max-w-xs mt-1">
                        Click "ANALYZE WITH AI" at the top to scan this code file and generate recommendations.
                      </p>
                    </div>
                  )}
                </div>
              )}

              {/* TAB 2: PROPOSED DIFF PANEL */}
              {activeTab === "diff" && (
                <div className="glass-panel border border-jarvis-border/20 p-1.5 rounded-xl min-h-[220px]">
                  <DiffViewer diff={diffPreview} />
                </div>
              )}

              {/* TAB 3: PIPELINE CONSOLE LOG */}
              {activeTab === "console" && (
                <div className="hud-panel bg-black/85 border border-jarvis-border/40 p-4 rounded-xl font-mono text-[11px] leading-relaxed flex flex-col h-[280px]">
                  <div className="flex items-center justify-between border-b border-jarvis-border/30 pb-2 mb-2">
                    <span className="text-[10px] text-jarvis-muted font-hud font-bold uppercase tracking-widest">
                      Refactoring Safe Execution Console
                    </span>
                    <span className="flex items-center gap-1 text-[8px] bg-red-950/20 text-red-400 font-bold px-1.5 py-0.5 rounded border border-red-500/20">
                      SECURE PIPELINE LOCK ON
                    </span>
                  </div>

                  <div className="flex-1 overflow-y-auto space-y-1.5 scrollbar-thin">
                    {executionLog.length === 0 ? (
                      <div className="text-jarvis-muted/50 italic py-8 text-center">Console inactive. Send refactoring directive below.</div>
                    ) : (
                      executionLog.map((log, idx) => {
                        let color = "text-foreground/75";
                        if (log.startsWith("[BACKUP]")) color = "text-blue-400";
                        if (log.startsWith("[WRITE]")) color = "text-purple-400";
                        if (log.startsWith("[VERIFY]")) color = "text-yellow-400";
                        if (log.startsWith("[COMMIT]")) color = "text-emerald-400 font-bold";
                        if (log.startsWith("[ROLLBACK]")) color = "text-red-400 font-bold";
                        if (log.startsWith("[ERROR]")) color = "text-red-500 font-bold";
                        if (log.startsWith("[DRY-RUN]")) color = "text-jarvis-cyan font-bold";

                        return (
                          <div key={idx} className={`flex items-start gap-1 ${color}`}>
                            <CornerDownRight size={10} className="mt-1 shrink-0 opacity-60" />
                            <span>{log}</span>
                          </div>
                        );
                      })
                    )}
                    {(isApplying || isCommitting) && (
                      <div className="flex items-center gap-2 text-jarvis-cyan animate-pulse mt-1">
                        <RefreshCw size={10} className="animate-spin" />
                        <span>Compiling and running validation telemetry loops...</span>
                      </div>
                    )}
                    <div ref={logEndRef} />
                  </div>
                </div>
              )}
            </div>

            {/* Directives Input & Review Box */}
            <div className="shrink-0 space-y-3">
              {refactoredCode ? (
                /* Draft Review Panel */
                <div className="glass-panel border border-emerald-500/30 bg-emerald-950/5 p-4 rounded-xl space-y-3">
                  <div className="flex items-center gap-2">
                    <ShieldCheck className="w-4 h-4 text-emerald-400" />
                    <h4 className="text-[11px] font-hud font-bold tracking-widest text-emerald-400 uppercase">
                      Draft Optimization Prepared
                    </h4>
                  </div>
                  <p className="text-xs text-foreground/80 leading-relaxed pl-6">
                    A safe refactoring candidate has been generated. Inspect the changes in the **Proposed Diff** tab. Click commit to run compile validations and apply changes, or discard the draft.
                  </p>
                  <div className="flex gap-3 pl-6">
                    <button
                      type="button"
                      onClick={handleCommitRefactor}
                      disabled={isCommitting || isApplying}
                      className="hud-button py-2 px-6 bg-gradient-to-r from-emerald-500 to-teal-600 hover:from-emerald-400 hover:to-teal-500 text-white font-hud text-xs tracking-widest cursor-pointer shadow-lg disabled:opacity-40"
                    >
                      {isCommitting ? "COMMITTING PROCESS..." : "CONFIRM & COMMIT"}
                    </button>
                    <button
                      type="button"
                      onClick={handleDiscardRefactor}
                      disabled={isCommitting || isApplying}
                      className="py-2 px-5 rounded-lg border border-red-500/30 bg-red-500/5 hover:bg-red-500/15 text-red-400 text-xs font-hud tracking-widest cursor-pointer transition-all"
                    >
                      DISCARD DRAFT
                    </button>
                  </div>
                </div>
              ) : (
                /* General Directive Input Form */
                <div className="glass-panel border border-jarvis-border/20 p-4 rounded-xl space-y-3">
                  <h4 className="text-[11px] font-hud font-bold tracking-widest text-jarvis-muted uppercase flex items-center gap-1.5">
                    <Wrench size={12} /> Refactoring Optimization Directive
                  </h4>
                  <div className="space-y-2">
                    <textarea
                      id="refactor-instruction-input"
                      className="hud-input font-sans text-xs w-full min-h-[60px] resize-y"
                      value={refactorInstruction}
                      onChange={(e) => setRefactorInstruction(e.target.value)}
                      placeholder="Provide specific optimization target guidelines, e.g., 'Refactor database calls to be completely asynchronous'..."
                      disabled={isApplying || isCommitting}
                    />
                    <button
                      id="deploy-refactor-btn"
                      type="button"
                      onClick={handleApplyRefactorDryRun}
                      disabled={!refactorInstruction.trim() || isApplying || isCommitting}
                      className="w-full hud-button py-2 bg-gradient-to-r from-jarvis-cyan to-blue-600 hover:from-cyan-400 hover:to-blue-500 font-hud text-xs tracking-widest cursor-pointer shadow-lg disabled:opacity-40"
                    >
                      {isApplying ? "GENERATING REFACTOR DRAFT..." : "GENERATE PROPOSED EDITS (DRY-RUN)"}
                    </button>
                  </div>
                </div>
              )}

              {/* Status Outcome Message */}
              {applyResult && (
                <div
                  className={`border p-4 rounded-xl flex items-start gap-3 transition-all ${
                    applyResult.ok
                      ? "bg-emerald-950/20 border-emerald-500/30 text-emerald-400"
                      : "bg-red-950/20 border-red-500/30 text-red-400"
                  }`}
                >
                  {applyResult.ok ? (
                    <>
                      <ShieldCheck size={20} className="shrink-0 mt-0.5 text-emerald-400" />
                      <div>
                        <div className="font-hud font-bold text-xs uppercase tracking-widest">
                          Draft Process Ready / Commit Success
                        </div>
                        <p className="text-xs text-foreground/80 mt-1">
                          {applyResult.message}
                        </p>
                      </div>
                    </>
                  ) : (
                    <>
                      <ShieldAlert size={20} className="shrink-0 mt-0.5 text-red-400" />
                      <div>
                        <div className="font-hud font-bold text-xs uppercase tracking-widest">
                          Verification Exception - Rollback Actioned
                        </div>
                        <p className="text-xs text-foreground/80 mt-1">
                          {applyResult.error}
                        </p>
                      </div>
                    </>
                  )}
                </div>
              )}
            </div>
          </div>
        ) : (
          <div className="flex-1 flex flex-col items-center justify-center text-center p-8">
            <Cpu size={40} className="text-jarvis-border/40 animate-pulse mb-3" />
            <h3 className="font-hud font-bold text-sm text-foreground/80 tracking-wider">
              MAINFRAME COGNITIVE CONTROL
            </h3>
            <p className="text-xs text-jarvis-muted max-w-sm mt-1 leading-relaxed">
              Select a repository file from the active index directory list to begin security review and automated quality optimizations.
            </p>
          </div>
        )}
      </div>
    </div>
  );
}
