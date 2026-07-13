export const API_BASE_URL = import.meta.env.VITE_API_BASE_URL ?? "http://localhost:8000";

export type ModuleType = "lp" | "transporte" | "redes" | "ilp" | "dinamica" | "inventarios";

export interface SolveRequest {
  statement: string;
}

export interface LPVariable {
  name: string;
  label: string;
  value: number;
}

export interface LPConstraint {
  name: string;
  expression: Record<string, number>;
  relation: string;
  rhs: number;
  shadow_price: number;
  slack: number;
  binding: boolean;
}

export interface LPSolution {
  status: string;
  objective_sense: "max" | "min";
  objective_value: number;
  variables: LPVariable[];
  constraints: LPConstraint[];
  message?: string;
  // Trazas reales por método (Gráfico/Simplex/Gran M/Dos Fases/Software),
  // calculadas todas de una vez por el backend. Ver Backend/app/solvers/simplex_trace.py.
  procedures?: Record<string, any>;
}

export interface TransportAllocationItem {
  origin: string;
  destination: string;
  units: number;
  unit_cost: number;
}

export interface TransportSolution {
  status: string;
  balance_note?: string | null;
  objective_value: number;
  total_cost: number;
  allocation_matrix: number[][];
  allocation: TransportAllocationItem[];
  origins: string[];
  destinations: string[];
  message?: string;
  // Trazas reales de Vogel (solución inicial) y MODI (optimización). Ver
  // Backend/app/solvers/transport_trace.py.
  procedures?: Record<string, any>;
}

export interface NetworkEdge {
  from: string;
  to: string;
  weight: number;
}

export interface NetworkFlow {
  from: string;
  to: string;
  flow: number;
}

export interface NetworkAssignment {
  worker: string;
  task: string;
  cost: number;
}

export type NetworkSolution =
  | {
      status: "optimal";
      subtype: "shortest_path";
      optimal_path: string[];
      objective_value: number;
      total_distance: number;
      procedure?: Record<string, any>;
    }
  | {
      status: "optimal";
      subtype: "mst";
      tree_edges: NetworkEdge[];
      objective_value: number;
      procedure?: Record<string, any>;
    }
  | {
      status: "optimal";
      subtype: "max_flow";
      max_flow_value: number;
      objective_value: number;
      flows: NetworkFlow[];
      procedure?: Record<string, any>;
    }
  | {
      status: "optimal";
      subtype: "min_cost_flow";
      objective_value: number;
      flows: NetworkFlow[];
      procedure?: Record<string, any>;
    }
  | {
      status: "optimal";
      subtype: "assignment";
      objective_value: number;
      assignment: NetworkAssignment[];
      procedure?: Record<string, any>;
    }
  | {
      status: string;
      message?: string;
      subtype?: string;
    };

export interface ILPVariable {
  name: string;
  label: string;
  value: number;
  type: string;
}

export interface ILPSolution {
  status: string;
  objective_sense: "max" | "min";
  objective_value: number;
  variables: ILPVariable[];
  lp_relaxation: {
    objective_value: number | null;
    variables: ILPVariable[] | null;
  };
  optimality_gap_pct: number | null;
  message?: string;
  // Traza real del árbol de Branch & Bound. Ver
  // Backend/app/solvers/branch_and_bound_trace.py.
  branch_and_bound?: Record<string, any>;
}

export interface DynamicPolicyStep {
  stage: number;
  units_assigned: number;
  remaining_before: number;
}

export interface DynamicCandidateEval {
  units_candidate: number;
  immediate_return: number | null;
  future_state: number;
  future_return: number;
  total_return: number | null;
  is_optimal: boolean;
}

export interface DynamicStateEval {
  state: number;
  optimal_return: number;
  optimal_decision: number;
  evaluations: DynamicCandidateEval[];
  formula_summary: string;
}

export interface DynamicStageTrace {
  stage: number;
  stage_label: string;
  description: string;
  states: DynamicStateEval[];
}

export interface DynamicForwardStep {
  stage: number;
  stage_label: string;
  state_before: number;
  decision_units: number;
  immediate_return: number;
  state_after: number;
  explanation: string;
}

export interface DynamicTrace {
  method: string;
  name: string;
  description: string;
  objective_sense: string;
  num_stages: number;
  resource_units: number;
  stages_trace: DynamicStageTrace[];
  forward_trace: {
    initial_units: number;
    steps: DynamicForwardStep[];
    total_objective_value: number;
  };
}

export interface DynamicSolution {
  status: string;
  objective_sense: string;
  objective_value: number;
  dp_table: number[][];
  decision_table: number[][];
  optimal_policy: DynamicPolicyStep[];
  num_stages: number;
  resource_units: number;
  variables?: { name: string; value: number; label?: string }[];
  procedure?: DynamicTrace;
  procedures?: DynamicTrace;
  message?: string;
}

export interface InventoryCalculationStep {
  label: string;
  formula: string;
  substitution: string;
  result: string;
}

export interface InventorySolutionBase {
  status: string;
  subtype: string;
  objective_value: number;
  total_cost?: number;
  message?: string;
  // Desarrollo explícito de cada fórmula (fórmula → sustitución → resultado).
  calculation_steps?: InventoryCalculationStep[];
}

export interface InventoryEOQBasicSolution extends InventorySolutionBase {
  subtype: "eoq_basic";
  Q_star: number;
  orders_per_year: number;
  months_between_orders: number;
}

export interface InventoryEOQBackordersSolution extends InventorySolutionBase {
  subtype: "eoq_backorders";
  Q_star: number;
  max_planned_shortage: number;
}

export interface InventoryEOQDiscountsSolution extends InventorySolutionBase {
  subtype: "eoq_discounts";
  Q_star: number;
  best_price_break: {
    price_break_min_qty: number;
    unit_price: number;
    Q_theoretical: number;
    Q_used: number;
    H_used: number;
    total_cost: number;
  };
  all_candidates: Array<{
    price_break_min_qty: number;
    unit_price: number;
    Q_theoretical: number;
    Q_used: number;
    H_used: number;
    total_cost: number;
  }>;
}

export interface InventoryEPQSolution extends InventorySolutionBase {
  subtype: "epq";
  Q_star: number;
  max_inventory_level: number;
}

export interface InventoryReorderPointSolution extends InventorySolutionBase {
  subtype: "reorder_point";
  reorder_point: number;
  daily_demand: number;
  extra?: {
    reorder_point: number;
    daily_demand: number;
  };
}

export type InventorySolution =
  | InventoryEOQBasicSolution
  | InventoryEOQBackordersSolution
  | InventoryEOQDiscountsSolution
  | InventoryEPQSolution
  | InventoryReorderPointSolution
  | InventorySolutionBase;

export type BackendSolution =
  | LPSolution
  | TransportSolution
  | NetworkSolution
  | ILPSolution
  | DynamicSolution
  | InventorySolution
  | Record<string, unknown>;

export interface SolveResponse {
  problem_id: number;
  module_type: ModuleType;
  confidence?: number | null;
  assumptions_note?: string | null;
  params: Record<string, unknown>;
  solution: BackendSolution;
  conversation_id: number;
}

export interface SensitivityVariableComparison {
  variable: string;
  old_value: number;
  new_value: number;
  changed: boolean;
}

export interface SensitivityConstraintChange {
  constraint: string;
  was_binding: boolean | null;
  is_binding_now: boolean | null;
}

export interface SensitivityComparison {
  feasibility_changed?: boolean;
  was_feasible?: boolean;
  is_feasible_now?: boolean;
  basis_changed?: boolean;
  entering_variables?: string[];
  leaving_variables?: string[];
  variables_comparison?: SensitivityVariableComparison[];
  constraints_binding_changes?: SensitivityConstraintChange[];
  old_objective_value?: number | null;
  new_objective_value?: number | null;
  error?: string;
}

export interface SensitivityPoint {
  delta_pct: number;
  original_param_value?: number;
  new_param_value: number;
  change_reason?: string;
  new_objective_value: number | null;
  objective_change_pct: number | null;
  comparison?: SensitivityComparison;
}

export interface SensitivityParameter {
  path: string;
  original_value: number;
  elasticity_approx: number | null;
  critical?: boolean;
  basis_changes_in_range?: boolean;
  feasibility_changes_in_range?: boolean;
  points: SensitivityPoint[];
}

export interface SensitivityResponse {
  problem_id: number;
  sensitivity: {
    base_objective_value: number | null;
    parameters: SensitivityParameter[];
  };
  ai_analysis?: string;
}

export interface ChatRequest {
  conversation_id: number;
  message: string;
}

export interface ChatResponse {
  reply: string;
  tool_calls: Array<Record<string, unknown>>;
}

export interface ChatHistoryItem {
  role: string;
  content: string;
  created_at?: string;
}

export interface ProblemRecord {
  id: number;
  statement: string;
  module_type: ModuleType | null;
  created_at: string;
}

export interface ProblemDetails {
  id: number;
  statement: string;
  module_type: ModuleType | null;
  params: Record<string, unknown>;
  solution: BackendSolution;
  sensitivity: {
    base_objective_value: number | null;
    parameters: SensitivityParameter[];
  } | null;
}

async function requestJson<T>(path: string, options: RequestInit = {}): Promise<T> {
  const response = await fetch(`${API_BASE_URL}${path}`, {
    headers: {
      "Content-Type": "application/json",
      ...(options.headers || {}),
    },
    ...options,
  });

  const contentType = response.headers.get("content-type") || "";
  const payload = contentType.includes("application/json") ? await response.json() : await response.text();

  if (!response.ok) {
    const detail = typeof payload === "string" ? payload : payload?.detail || payload?.message || "Error inesperado";
    throw new Error(detail);
  }

  return payload as T;
}

export function solveProblem(statement: string) {
  return requestJson<SolveResponse>("/api/problems/solve", {
    method: "POST",
    body: JSON.stringify({ statement } satisfies SolveRequest),
  });
}

export function runSensitivity(problemId: number) {
  return requestJson<SensitivityResponse>(`/api/problems/${problemId}/sensitivity`, {
    method: "POST",
  });
}

export function getProblem(problemId: number) {
  return requestJson<ProblemDetails>(`/api/problems/${problemId}?t=${Date.now()}`, {
    cache: "no-store",
  });
}

export function sendChatMessage(conversationId: number, message: string) {
  return requestJson<ChatResponse>("/api/chat", {
    method: "POST",
    body: JSON.stringify({ conversation_id: conversationId, message } satisfies ChatRequest),
  });
}

export function getChatHistory(conversationId: number) {
  return requestJson<ChatHistoryItem[]>(`/api/chat/${conversationId}/history`);
}

export function sendGeneralChatMessage(message: string, history: { role: string; content: string }[]) {
  return requestJson<ChatResponse>("/api/chat/general", {
    method: "POST",
    body: JSON.stringify({ message, history }),
  });
}

export function getHistory() {
  return requestJson<ProblemRecord[]>("/api/history");
}
