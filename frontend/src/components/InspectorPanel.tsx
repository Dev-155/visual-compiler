import { useState } from 'react';
import { AlertCircle, AlertTriangle, Binary, Braces, Cpu, Terminal } from 'lucide-react';
import type { CompileResponse, Diagnostic, RunResponse } from '../api/compilerApi';

type TabKey = 'output' | 'bytecode' | 'ast' | 'diagnostics';

interface InspectorPanelProps {
  compileResult: CompileResponse | null;
  runResult: RunResponse | null;
  isBusy: boolean;
  networkError: string | null;
  onFocusBlock: (blockId: string) => void;
}

export function InspectorPanel({
  compileResult,
  runResult,
  isBusy,
  networkError,
  onFocusBlock,
}: InspectorPanelProps) {
  const [activeTab, setActiveTab] = useState<TabKey>('output');

  const activeData = runResult ?? compileResult;
  const diagnostics: Diagnostic[] = activeData?.diagnostics ?? [];
  const errors = diagnostics.filter((d) => d.severity === 'error');
  const warnings = diagnostics.filter((d) => d.severity === 'warning');
  const execution = runResult?.execution ?? null;
  const bytecode = activeData?.bytecode ?? null;
  const ast = activeData?.ast ?? null;
  const symbols = activeData?.symbols ?? [];

  const tabs: { key: TabKey; label: string; icon: typeof Terminal; badge?: number }[] = [
    { key: 'output', label: 'Output', icon: Terminal },
    { key: 'bytecode', label: 'Bytecode', icon: Cpu },
    { key: 'ast', label: 'AST', icon: Braces },
    {
      key: 'diagnostics',
      label: 'Symbols & Errors',
      icon: Binary,
      badge: errors.length + warnings.length,
    },
  ];

  return (
    <div className="flex h-full flex-col bg-[#0c1018] text-slate-200">
      {/* Tab bar */}
      <div className="flex shrink-0 border-b border-[#1c2434] bg-[#090d14] px-3">
        {tabs.map(({ key, label, icon: Icon, badge }) => {
          const isActive = activeTab === key;
          return (
            <button
              key={key}
              type="button"
              onClick={() => setActiveTab(key)}
              className={`relative flex items-center gap-1.5 border-b-2 px-3 py-2.5 text-xs font-medium transition-colors ${
                isActive
                  ? 'border-slate-200 text-slate-100'
                  : 'border-transparent text-slate-500 hover:text-slate-300'
              }`}
            >
              <Icon className="h-3.5 w-3.5" />
              <span>{label}</span>
              {badge !== undefined && badge > 0 && (
                <span
                  className={`ml-1 rounded px-1.5 py-0.5 font-mono text-[10px] font-semibold tabular-nums ${
                    errors.length > 0
                      ? 'bg-rose-500/15 text-rose-300'
                      : 'bg-amber-500/15 text-amber-300'
                  }`}
                >
                  {badge}
                </span>
              )}
            </button>
          );
        })}
      </div>

      {/* Content */}
      <div className="flex-1 overflow-y-auto p-4 text-sm">
        {networkError && (
          <div className="mb-4 rounded border border-rose-500/30 bg-rose-950/30 p-3 text-xs text-rose-200">
            <div className="font-semibold text-rose-100">Backend Connection Error</div>
            <div className="mt-1 font-mono text-rose-300">{networkError}</div>
            <div className="mt-1 text-slate-400">
              Ensure the FastAPI server is running on port 8000.
            </div>
          </div>
        )}

        {activeTab === 'output' && (
          <div className="space-y-4">
            {errors.length > 0 && (
              <div className="space-y-2">
                {errors.map((err, i) => (
                  <DiagnosticCard key={i} diagnostic={err} onFocusBlock={onFocusBlock} />
                ))}
              </div>
            )}

            {execution ? (
              <>
                <div className="flex flex-wrap items-center gap-3 rounded border border-[#1c2434] bg-[#090d14] px-3 py-2 font-mono text-xs tabular-nums">
                  <span
                    className={`font-semibold ${
                      execution.success ? 'text-emerald-400' : 'text-rose-400'
                    }`}
                  >
                    {execution.success ? 'EXIT 0' : 'RUNTIME ERR'}
                  </span>
                  <span className="text-slate-700">|</span>
                  <span className="text-slate-400">
                    STEPS <strong className="text-slate-200">{execution.steps}</strong>
                  </span>
                  <span className="text-slate-700">|</span>
                  <span className="text-slate-400">
                    ELAPSED{' '}
                    <strong className="text-slate-200">{execution.elapsed_ms.toFixed(3)} ms</strong>
                  </span>
                </div>

                <div>
                  <div className="mb-1.5 text-[11px] font-semibold uppercase tracking-wider text-slate-500">
                    Console Output
                  </div>
                  <div className="min-h-[128px] rounded border border-[#1c2434] bg-[#090d14] p-3 font-mono text-xs leading-relaxed">
                    {execution.output.length === 0 ? (
                      <span className="text-slate-600 italic">(no output printed)</span>
                    ) : (
                      execution.output.map((line, idx) => (
                        <div key={idx} className="flex text-slate-200">
                          <span className="mr-3 w-5 shrink-0 select-none text-right text-slate-600 tabular-nums">
                            {idx + 1}
                          </span>
                          <span className="text-emerald-300/95">{line}</span>
                        </div>
                      ))
                    )}
                  </div>
                </div>

                <div>
                  <div className="mb-1.5 text-[11px] font-semibold uppercase tracking-wider text-slate-500">
                    Final Variable State
                  </div>
                  {Object.keys(execution.final_variables).length === 0 ? (
                    <div className="rounded border border-[#1c2434] bg-[#090d14] p-3 text-xs text-slate-500">
                      No variables assigned.
                    </div>
                  ) : (
                    <div className="overflow-hidden rounded border border-[#1c2434] bg-[#090d14]">
                      <table className="w-full text-left text-xs">
                        <thead className="border-b border-[#1c2434] bg-[#0e131d] text-[11px] uppercase tracking-wider text-slate-500">
                          <tr>
                            <th className="px-3 py-2 font-medium">Identifier</th>
                            <th className="px-3 py-2 font-medium">Value</th>
                          </tr>
                        </thead>
                        <tbody className="divide-y divide-[#161e2e] font-mono">
                          {Object.entries(execution.final_variables).map(([name, val]) => (
                            <tr key={name} className="hover:bg-[#111827]/60">
                              <td className="px-3 py-1.5 text-slate-200">{name}</td>
                              <td className="px-3 py-1.5 text-sky-300">{JSON.stringify(val)}</td>
                            </tr>
                          ))}
                        </tbody>
                      </table>
                    </div>
                  )}
                </div>
              </>
            ) : compileResult ? (
              <div className="rounded border border-[#1c2434] bg-[#090d14] p-4 text-xs text-slate-300">
                {compileResult.success
                  ? 'Compilation succeeded. Click "Run" to execute the generated bytecode on the VM.'
                  : 'Compilation failed. Resolve the diagnostics above and recompile.'}
              </div>
            ) : (
              <div className="rounded border border-[#1c2434] bg-[#090d14] p-4 text-xs text-slate-400">
                {isBusy
                  ? 'Executing compiler pipeline...'
                  : 'Construct a program on the canvas and click "Compile" or "Run".'}
              </div>
            )}
          </div>
        )}

        {activeTab === 'bytecode' && (
          <div className="space-y-4">
            {bytecode ? (
              <>
                <div>
                  <div className="mb-1.5 text-[11px] font-semibold uppercase tracking-wider text-slate-500">
                    Bytecode Instructions ({bytecode.instructions.length})
                  </div>
                  <div className="overflow-hidden rounded border border-[#1c2434] bg-[#090d14]">
                    <table className="w-full text-left font-mono text-xs tabular-nums">
                      <thead className="border-b border-[#1c2434] bg-[#0e131d] text-[11px] uppercase tracking-wider text-slate-500">
                        <tr>
                          <th className="px-3 py-2 font-medium">Addr</th>
                          <th className="px-3 py-2 font-medium">Opcode</th>
                          <th className="px-3 py-2 font-medium">Arg</th>
                          <th className="px-3 py-2 font-medium">Operand</th>
                        </tr>
                      </thead>
                      <tbody className="divide-y divide-[#161e2e]">
                        {bytecode.instructions.map((instr) => (
                          <tr
                            key={instr.index}
                            onClick={() => instr.block_id && onFocusBlock(instr.block_id)}
                            className={
                              instr.block_id
                                ? 'cursor-pointer transition-colors hover:bg-[#161e2e]'
                                : 'hover:bg-[#111827]/40'
                            }
                            title={instr.block_id ? `Focus block ${instr.block_id}` : undefined}
                          >
                            <td className="px-3 py-1.5 text-slate-500">
                              {String(instr.index).padStart(4, '0')}
                            </td>
                            <td className="px-3 py-1.5 font-semibold text-slate-200">
                              {instr.opcode}
                            </td>
                            <td className="px-3 py-1.5 text-slate-400">
                              {instr.arg !== null ? instr.arg : '—'}
                            </td>
                            <td className="px-3 py-1.5 text-sky-300/90">
                              {instr.comment ?? ''}
                            </td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                </div>

                <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
                  <div>
                    <div className="mb-1.5 text-[11px] font-semibold uppercase tracking-wider text-slate-500">
                      Constant Pool ({bytecode.constants.length})
                    </div>
                    <div className="rounded border border-[#1c2434] bg-[#090d14] p-3 font-mono text-xs tabular-nums">
                      {bytecode.constants.length === 0 ? (
                        <span className="text-slate-600">(empty)</span>
                      ) : (
                        bytecode.constants.map((c, idx) => (
                          <div key={idx} className="py-0.5 text-slate-300">
                            <span className="mr-2 text-slate-600">[{idx}]</span>
                            {JSON.stringify(c)}
                          </div>
                        ))
                      )}
                    </div>
                  </div>
                  <div>
                    <div className="mb-1.5 text-[11px] font-semibold uppercase tracking-wider text-slate-500">
                      Variable Slots ({bytecode.names.length})
                    </div>
                    <div className="rounded border border-[#1c2434] bg-[#090d14] p-3 font-mono text-xs tabular-nums">
                      {bytecode.names.length === 0 ? (
                        <span className="text-slate-600">(none)</span>
                      ) : (
                        bytecode.names.map((name, idx) => (
                          <div key={idx} className="py-0.5 text-slate-200">
                            <span className="mr-2 text-slate-600">[{idx}]</span>
                            {name}
                          </div>
                        ))
                      )}
                    </div>
                  </div>
                </div>
              </>
            ) : (
              <div className="rounded border border-[#1c2434] bg-[#090d14] p-4 text-xs text-slate-400">
                No bytecode generated yet. Fix any compile errors or click Compile/Run.
              </div>
            )}
          </div>
        )}

        {activeTab === 'ast' && (
          <div>
            <div className="mb-1.5 text-[11px] font-semibold uppercase tracking-wider text-slate-500">
              Abstract Syntax Tree
            </div>
            {ast ? (
              <pre className="overflow-x-auto rounded border border-[#1c2434] bg-[#090d14] p-3 font-mono text-xs leading-relaxed text-slate-300">
                {JSON.stringify(ast, null, 2)}
              </pre>
            ) : (
              <div className="rounded border border-[#1c2434] bg-[#090d14] p-4 text-xs text-slate-400">
                AST unavailable (missing program entry or compile not run yet).
              </div>
            )}
          </div>
        )}

        {activeTab === 'diagnostics' && (
          <div className="space-y-5">
            <div>
              <div className="mb-2 text-[11px] font-semibold uppercase tracking-wider text-slate-500">
                Diagnostics ({diagnostics.length})
              </div>
              {diagnostics.length === 0 ? (
                <div className="rounded border border-emerald-500/20 bg-emerald-950/15 p-3 text-xs text-emerald-300/90">
                  No compiler or runtime diagnostics.
                </div>
              ) : (
                <div className="space-y-2">
                  {diagnostics.map((d, idx) => (
                    <DiagnosticCard key={idx} diagnostic={d} onFocusBlock={onFocusBlock} />
                  ))}
                </div>
              )}
            </div>

            <div>
              <div className="mb-2 text-[11px] font-semibold uppercase tracking-wider text-slate-500">
                Symbol Table ({symbols.length})
              </div>
              {symbols.length === 0 ? (
                <div className="rounded border border-[#1c2434] bg-[#090d14] p-3 text-xs text-slate-500">
                  No symbols recorded.
                </div>
              ) : (
                <div className="overflow-hidden rounded border border-[#1c2434] bg-[#090d14]">
                  <table className="w-full text-left text-xs">
                    <thead className="border-b border-[#1c2434] bg-[#0e131d] text-[11px] uppercase tracking-wider text-slate-500">
                      <tr>
                        <th className="px-3 py-2 font-medium">Name</th>
                        <th className="px-3 py-2 font-medium">Type</th>
                        <th className="px-3 py-2 font-medium">Scope</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-[#161e2e] font-mono tabular-nums">
                      {symbols.map((sym, idx) => (
                        <tr
                          key={`${sym.name}-${idx}`}
                          onClick={() => sym.block_id && onFocusBlock(sym.block_id)}
                          className={
                            sym.block_id
                              ? 'cursor-pointer transition-colors hover:bg-[#161e2e]'
                              : ''
                          }
                        >
                          <td className="px-3 py-1.5 text-slate-200">{sym.name}</td>
                          <td className="px-3 py-1.5 text-sky-300">{sym.var_type}</td>
                          <td className="px-3 py-1.5 text-slate-400">{sym.scope_depth}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}
            </div>
          </div>
        )}
      </div>
    </div>
  );
}

function DiagnosticCard({
  diagnostic,
  onFocusBlock,
}: {
  diagnostic: Diagnostic;
  onFocusBlock: (blockId: string) => void;
}) {
  const isError = diagnostic.severity === 'error';
  const Icon = isError ? AlertCircle : AlertTriangle;
  return (
    <div
      className={`flex items-start justify-between gap-3 rounded border p-3 text-xs ${
        isError
          ? 'border-rose-500/30 bg-rose-950/25 text-rose-200'
          : 'border-amber-500/30 bg-amber-950/20 text-amber-200'
      }`}
    >
      <div className="flex items-start gap-2">
        <Icon className="mt-0.5 h-3.5 w-3.5 shrink-0" />
        <div>
          <span className="mr-2 rounded border border-white/10 bg-black/30 px-1.5 py-0.5 font-mono text-[10px] uppercase">
            {diagnostic.stage}
          </span>
          <span className="leading-relaxed">{diagnostic.message}</span>
        </div>
      </div>
      {diagnostic.block_id && (
        <button
          type="button"
          onClick={() => onFocusBlock(diagnostic.block_id!)}
          className="shrink-0 rounded border border-white/15 bg-white/5 px-2 py-1 font-mono text-[11px] font-medium transition-colors hover:bg-white/15"
        >
          Locate
        </button>
      )}
    </div>
  );
}
