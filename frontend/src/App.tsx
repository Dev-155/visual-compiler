import { useCallback, useEffect, useRef, useState } from 'react';
import { Code2, Play, RotateCcw, TerminalSquare } from 'lucide-react';
import {
  compileWorkspace,
  runWorkspace,
  type CompileResponse,
  type RunResponse,
} from './api/compilerApi';
import { EXAMPLE_PROGRAMS } from './blockly/examples';
import { BlocklyWorkspace, type BlocklyWorkspaceHandle } from './components/BlocklyWorkspace';
import { InspectorPanel } from './components/InspectorPanel';

export default function App() {
  const workspaceRef = useRef<BlocklyWorkspaceHandle | null>(null);
  const [selectedExampleId, setSelectedExampleId] = useState<string>(EXAMPLE_PROGRAMS[0].id);
  const [compileResult, setCompileResult] = useState<CompileResponse | null>(null);
  const [runResult, setRunResult] = useState<RunResponse | null>(null);
  const [isBusy, setIsBusy] = useState(false);
  const [isDirty, setIsDirty] = useState(false);
  const [networkError, setNetworkError] = useState<string | null>(null);

  const activeData = runResult ?? compileResult;
  const diagnostics = activeData?.diagnostics ?? [];
  const errorCount = diagnostics.filter((d) => d.severity === 'error').length;

  const handleCompile = useCallback(async () => {
    const json = workspaceRef.current?.getWorkspaceJson();
    if (!json || isBusy) return;
    setIsBusy(true);
    setNetworkError(null);
    try {
      const res = await compileWorkspace(json);
      setCompileResult(res);
      setRunResult(null);
      setIsDirty(false);
    } catch (err) {
      setNetworkError(err instanceof Error ? err.message : 'Failed to compile workspace.');
    } finally {
      setIsBusy(false);
    }
  }, [isBusy]);

  const handleRun = useCallback(async () => {
    const json = workspaceRef.current?.getWorkspaceJson();
    if (!json || isBusy) return;
    setIsBusy(true);
    setNetworkError(null);
    try {
      const res = await runWorkspace(json);
      setRunResult(res);
      setCompileResult(res);
      setIsDirty(false);
    } catch (err) {
      setNetworkError(err instanceof Error ? err.message : 'Failed to execute workspace.');
    } finally {
      setIsBusy(false);
    }
  }, [isBusy]);

  useEffect(() => {
    const onKeyDown = (e: KeyboardEvent) => {
      if (!(e.ctrlKey || e.metaKey) || e.key !== 'Enter') return;
      const target = e.target as HTMLElement | null;
      const tag = target?.tagName;
      if (tag === 'INPUT' || tag === 'TEXTAREA' || tag === 'SELECT') return;
      e.preventDefault();
      void handleRun();
    };
    window.addEventListener('keydown', onKeyDown);
    return () => window.removeEventListener('keydown', onKeyDown);
  }, [handleRun]);

  const handleWorkspaceChange = useCallback(() => {
    setIsDirty(true);
  }, []);

  const handleLoadExample = (exampleId: string) => {
    setSelectedExampleId(exampleId);
    const found = EXAMPLE_PROGRAMS.find((ex) => ex.id === exampleId);
    if (found && workspaceRef.current) {
      workspaceRef.current.loadWorkspace(found.workspace);
      setCompileResult(null);
      setRunResult(null);
      setNetworkError(null);
      setIsDirty(false);
    }
  };

  const handleClear = () => {
    workspaceRef.current?.clearWorkspace();
    setCompileResult(null);
    setRunResult(null);
    setNetworkError(null);
    setIsDirty(false);
  };

  const handleFocusBlock = (blockId: string) => {
    workspaceRef.current?.focusBlock(blockId);
  };

  const pipelineStatus = (() => {
    if (isBusy) return { label: 'RUNNING', dot: 'bg-sky-400', text: 'text-sky-300' };
    if (networkError) return { label: 'OFFLINE', dot: 'bg-rose-400', text: 'text-rose-300' };
    if (isDirty) return { label: 'MODIFIED', dot: 'bg-amber-400', text: 'text-amber-300' };
    if (!activeData) return { label: 'READY', dot: 'bg-slate-500', text: 'text-slate-400' };
    if (!activeData.success) {
      const label = errorCount === 1 ? '1 ERROR' : `${errorCount || 1} ERRORS`;
      return { label, dot: 'bg-rose-400', text: 'text-rose-300' };
    }
    if (runResult?.execution) return { label: 'EXECUTED', dot: 'bg-emerald-400', text: 'text-emerald-300' };
    return { label: 'COMPILED', dot: 'bg-emerald-400', text: 'text-emerald-300' };
  })();

  const instrCount = activeData?.bytecode?.instructions.length ?? null;
  const vmSteps = runResult?.execution?.steps ?? null;
  const elapsedMs = runResult?.execution?.elapsed_ms ?? null;

  return (
    <div className="flex h-screen w-screen flex-col overflow-hidden bg-[#090d14] text-slate-200">
      {/* Top Toolbar */}
      <header className="flex h-12 shrink-0 items-center justify-between gap-4 border-b border-[#1c2434] bg-[#0c1018] px-4">
        <div className="flex min-w-0 items-center gap-2.5">
          <div className="flex h-7 w-7 shrink-0 items-center justify-center rounded border border-[#243044] bg-[#131a27] text-slate-200">
            <TerminalSquare className="h-3.5 w-3.5" />
          </div>
          <div className="flex min-w-0 items-center gap-2">
            <h1 className="truncate text-sm font-semibold tracking-tight text-slate-100">
              Visual Compiler
            </h1>
            <span className="hidden shrink-0 rounded border border-[#243044] bg-[#111827] px-1.5 py-0.5 font-mono text-[10px] font-medium tracking-wider text-slate-400 sm:inline-block">
              PY-VM
            </span>
          </div>
        </div>

        <div className="flex shrink-0 items-center gap-2">
          <select
            aria-label="Load example program"
            value={selectedExampleId}
            onChange={(e) => handleLoadExample(e.target.value)}
            className="h-7 max-w-[200px] truncate rounded border border-[#243044] bg-[#111827] px-2.5 text-xs text-slate-200 transition-colors hover:border-[#334155] focus:border-slate-500 focus:outline-none"
          >
            {EXAMPLE_PROGRAMS.map((ex) => (
              <option key={ex.id} value={ex.id}>
                {ex.name}
              </option>
            ))}
          </select>

          <div className="mx-0.5 h-4 w-px bg-[#1c2434]" />

          <button
            type="button"
            onClick={handleCompile}
            disabled={isBusy}
            className="flex h-7 items-center gap-1.5 rounded border border-[#243044] bg-[#131a27] px-2.5 text-xs font-medium text-slate-200 transition-colors hover:border-[#334155] hover:bg-[#1a2232] disabled:opacity-50"
          >
            <Code2 className="h-3.5 w-3.5 text-slate-400" />
            <span>Compile</span>
          </button>

          <button
            type="button"
            onClick={handleRun}
            disabled={isBusy}
            title="Compile and Run (Ctrl/Cmd + Enter)"
            className="flex h-7 items-center gap-1.5 rounded bg-slate-100 px-3 text-xs font-semibold text-slate-950 transition-colors hover:bg-white disabled:opacity-50"
          >
            <Play className="h-3 w-3 fill-current" />
            <span>Run</span>
          </button>

          <button
            type="button"
            onClick={handleClear}
            disabled={isBusy}
            className="flex h-7 items-center gap-1.5 rounded border border-transparent px-2 text-xs text-slate-400 transition-colors hover:border-[#243044] hover:bg-[#131a27] hover:text-slate-200 disabled:opacity-50"
            title="Reset workspace"
          >
            <RotateCcw className="h-3.5 w-3.5" />
            <span className="hidden sm:inline">Clear</span>
          </button>
        </div>
      </header>

      {/* Split Workspace + Inspector */}
      <main className="grid min-h-0 flex-1 grid-cols-1 overflow-hidden lg:grid-cols-12">
        <section className="relative h-[50vh] min-h-0 border-b border-[#1c2434] bg-[#090d14] lg:col-span-7 lg:h-full lg:border-b-0 lg:border-r">
          <BlocklyWorkspace
            ref={workspaceRef}
            initialWorkspace={EXAMPLE_PROGRAMS[0].workspace}
            diagnostics={diagnostics}
            onWorkspaceChange={handleWorkspaceChange}
          />
        </section>

        <section className="h-[50vh] min-h-0 overflow-hidden bg-[#0c1018] lg:col-span-5 lg:h-full">
          <InspectorPanel
            compileResult={compileResult}
            runResult={runResult}
            isBusy={isBusy}
            networkError={networkError}
            onFocusBlock={handleFocusBlock}
          />
        </section>
      </main>

      {/* Bottom IDE Status Bar */}
      <footer className="flex h-7 shrink-0 items-center justify-between border-t border-[#1c2434] bg-[#0c1018] px-4 font-mono text-[11px] text-slate-400">
        <div className="flex items-center gap-3">
          <span className={`inline-flex items-center gap-1.5 font-medium ${pipelineStatus.text}`}>
            <span className={`h-1.5 w-1.5 rounded-full ${pipelineStatus.dot}`} />
            {pipelineStatus.label}
          </span>
          <span className="hidden text-slate-600 sm:inline">|</span>
          <span className="hidden truncate text-slate-500 sm:inline">
            AST → Semantic → Stack Bytecode → Python VM
          </span>
        </div>

        <div className="flex items-center gap-4 tabular-nums">
          <span>
            INSTR <strong className="font-medium text-slate-200">{instrCount ?? '—'}</strong>
          </span>
          <span>
            STEPS <strong className="font-medium text-slate-200">{vmSteps ?? '—'}</strong>
          </span>
          <span>
            TIME{' '}
            <strong className="font-medium text-slate-200">
              {elapsedMs !== null ? `${elapsedMs.toFixed(2)}ms` : '—'}
            </strong>
          </span>
        </div>
      </footer>
    </div>
  );
}
