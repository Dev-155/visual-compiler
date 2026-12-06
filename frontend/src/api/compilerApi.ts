export type Severity = 'error' | 'warning';
export type Stage = 'parser' | 'semantic' | 'codegen' | 'runtime';

export interface Diagnostic {
  severity: Severity;
  stage: Stage;
  message: string;
  block_id: string | null;
}

export interface SymbolEntry {
  name: string;
  var_type: 'number' | 'string' | 'bool' | 'unknown';
  scope_depth: number;
  block_id: string | null;
}

export interface BytecodeInstruction {
  index: number;
  opcode: string;
  arg: number | null;
  block_id: string | null;
  comment: string | null;
}

export interface BytecodeProgram {
  instructions: BytecodeInstruction[];
  constants: unknown[];
  names: string[];
  disassembly: string;
}

export interface ExecutionResult {
  success: boolean;
  output: string[];
  steps: number;
  elapsed_ms: number;
  final_variables: Record<string, unknown>;
  diagnostics: Diagnostic[];
}

export interface CompileResponse {
  success: boolean;
  diagnostics: Diagnostic[];
  ast: Record<string, unknown> | null;
  symbols: SymbolEntry[];
  bytecode: BytecodeProgram | null;
}

export interface RunResponse extends CompileResponse {
  execution: ExecutionResult | null;
}

export async function compileWorkspace(workspace: Record<string, unknown>): Promise<CompileResponse> {
  const res = await fetch('/api/compile', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ workspace }),
  });
  if (!res.ok) {
    throw new Error(`Compile request failed with status ${res.status}`);
  }
  return res.json();
}

export async function runWorkspace(workspace: Record<string, unknown>): Promise<RunResponse> {
  const res = await fetch('/api/run', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ workspace }),
  });
  if (!res.ok) {
    throw new Error(`Run request failed with status ${res.status}`);
  }
  return res.json();
}
