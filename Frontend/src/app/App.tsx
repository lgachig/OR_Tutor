import { createContext, useContext, useEffect, useMemo, useState } from "react";
import Markdown from "react-markdown";
import remarkMath from "remark-math";
import rehypeKatex from "rehype-katex";
import "katex/dist/katex.min.css";
import {
  LayoutDashboard, TrendingUp, Truck, Network, Binary, GitBranch, Package,
  MessageSquare, FileText, BookOpen, Settings, Plus, ChevronRight, Send,
  CheckCircle, AlertCircle, Clock, BarChart2, Users, Zap, BookMarked,
  Download, Search, Filter, Eye, Edit3, Trash2, X, Menu, Bell, User,
  ArrowRight, Play, RefreshCw, Save, ChevronDown, Info, Target,
  Activity, Database, Globe, Lock, Star, Award, PieChart, Loader2
} from "lucide-react";
import { Alert, AlertDescription, AlertTitle } from "./components/ui/alert";
import { Skeleton } from "./components/ui/skeleton";
import { LPGraph } from "./components/LPGraph";
import { TransportGraph } from "./components/TransportGraph";
import {
  BackendSolution,
  ChatHistoryItem,
  ChatResponse,
  DynamicSolution,
  ILPSolution,
  InventorySolution,
  LPSolution,
  ModuleType,
  NetworkSolution,
  ProblemDetails,
  ProblemRecord,
  SensitivityParameter,
  SensitivityResponse,
  SolveResponse,
  TransportSolution,
  getChatHistory,
  getHistory,
  runSensitivity,
  sendChatMessage,
  solveProblem,
  getProblem,
  sendGeneralChatMessage,
} from "../lib/api";

// ─── Types ───────────────────────────────────────────────────────────────────
type Screen =
  | "dashboard" | "lp" | "transporte" | "redes" | "ilp"
  | "dinamica" | "inventarios" | "chat" | "registro" | "biblioteca"
  | "configuracion" | "wizard";

type ActiveProblem = SolveResponse & { statement: string } & Partial<ProblemDetails>;

type AppContextValue = {
  activeProblems: Record<string, ActiveProblem>;
  setActiveProblems: React.Dispatch<React.SetStateAction<Record<string, ActiveProblem>>>;
};

const AppContext = createContext<AppContextValue | null>(null);

function useAppContext() {
  const context = useContext(AppContext);
  if (!context) {
    throw new Error("AppContext no disponible");
  }
  return context;
}

const moduleDisplayNames: Record<ModuleType, string> = {
  lp: "Programación Lineal",
  transporte: "Transporte",
  redes: "Redes",
  ilp: "PL Entera",
  dinamica: "Prog. Dinámica",
  inventarios: "Inventarios",
};

const screenByModule: Record<ModuleType, Screen> = {
  lp: "lp",
  transporte: "transporte",
  redes: "redes",
  ilp: "ilp",
  dinamica: "dinamica",
  inventarios: "inventarios",
};

const moduleByScreen: Partial<Record<Screen, ModuleType>> = {
  lp: "lp",
  transporte: "transporte",
  redes: "redes",
  ilp: "ilp",
  dinamica: "dinamica",
  inventarios: "inventarios",
};

function isModuleType(value: string): value is ModuleType {
  return value in moduleDisplayNames;
}

function formatNumber(value: number, fractionDigits = 2) {
  if (!Number.isFinite(value)) return "—";
  return new Intl.NumberFormat("es-ES", {
    maximumFractionDigits: fractionDigits,
    minimumFractionDigits: 0,
  }).format(value);
}

function formatScalar(value: unknown): string {
  if (value === null || value === undefined) return "—";
  if (typeof value === "number") return formatNumber(value, 4);
  if (typeof value === "boolean") return value ? "Sí" : "No";
  if (typeof value === "string") return value;
  return JSON.stringify(value);
}

function renderValue(value: unknown, parentKey?: string): string {
  if (Array.isArray(value)) {
    if (parentKey === "constraints") {
      return value.map((c) => {
        if (c && typeof c === "object" && "name" in c && "relation" in c && "rhs" in c) {
          const coefs = Object.entries((c as any).coefficients || {}).map(([k, v]) => `${v}${k}`).join(" + ");
          return `[${(c as any).name}] ${coefs} ${(c as any).relation} ${(c as any).rhs}`;
        }
        return renderValue(c);
      }).join("  |  ");
    }
    return value.map((item) => renderValue(item)).join(", ");
  }
  if (parentKey === "objective" && value && typeof value === "object") {
    const o = value as any;
    const coefs = Object.entries(o.coefficients || {}).map(([k, v]) => `${v}${k}`).join(" + ");
    return `${o.sense === "max" ? "MAX" : "MIN"} Z = ${coefs}`;
  }
  if (value && typeof value === "object") {
    return Object.entries(value)
      .map(([k, v]) => `${k}: ${renderValue(v)}`)
      .join(" | ");
  }
  return formatScalar(value);
}

// ─── Shared Components ────────────────────────────────────────────────────────
function Badge({ children, color = "blue" }: { children: React.ReactNode; color?: string }) {
  const colors: Record<string, string> = {
    blue: "bg-blue-100 text-blue-700 border-blue-200",
    green: "bg-emerald-100 text-emerald-700 border-emerald-200",
    amber: "bg-amber-100 text-amber-700 border-amber-200",
    red: "bg-red-100 text-red-700 border-red-200",
    purple: "bg-purple-100 text-purple-700 border-purple-200",
    gray: "bg-slate-100 text-slate-600 border-slate-200",
  };
  return (
    <span className={`inline-flex items-center px-2 py-0.5 rounded text-xs font-medium border ${colors[color] || colors.blue}`}>
      {children}
    </span>
  );
}

function ProgressBar({ value, color = "blue" }: { value: number; color?: string }) {
  const colors: Record<string, string> = {
    blue: "bg-blue-500", green: "bg-emerald-500", amber: "bg-amber-500", purple: "bg-purple-500",
  };
  return (
    <div className="w-full bg-slate-100 rounded-full h-1.5">
      <div className={`h-1.5 rounded-full transition-all ${colors[color] || colors.blue}`} style={{ width: `${value}%` }} />
    </div>
  );
}

function FormulaBlock({ children }: { children: React.ReactNode }) {
  return (
    <div className="bg-slate-50 border border-slate-200 rounded-lg p-4 font-mono text-sm text-slate-800 leading-relaxed overflow-x-auto shadow-inner">
      {typeof children === "string" ? <FormattedMarkdown text={children} /> : children}
    </div>
  );
}

function FormattedMarkdown({ text, className = "" }: { text: string; className?: string }) {
  return (
    <div className={`prose prose-sm max-w-none prose-slate prose-p:my-1 prose-ul:my-1 prose-ol:my-1 ${className}`}>
      <Markdown remarkPlugins={[remarkMath]} rehypePlugins={[rehypeKatex]}>
        {text}
      </Markdown>
    </div>
  );
}

function SectionTitle({ children }: { children: React.ReactNode }) {
  return <h3 className="text-sm font-semibold text-slate-500 uppercase tracking-wider mb-3">{children}</h3>;
}

function Card({ children, className = "" }: { children: React.ReactNode; className?: string }) {
  return (
    <div className={`bg-white border border-slate-200 rounded-lg shadow-sm ${className}`}>
      {children}
    </div>
  );
}

// ─── AI Chat Panel ────────────────────────────────────────────────────────────
type ChatMessage = {
  role: "user" | "assistant";
  text: string;
  time: string;
  toolCalls?: Array<Record<string, unknown>>;
};

function AIChatPanel({ module, conversationId }: { module: string; conversationId?: number | null }) {
  const { activeProblems, setActiveProblems } = useAppContext();
  const activeProblem = conversationId ? Object.values(activeProblems).find(p => p.conversation_id === conversationId) : null;
  const [isOpen, setIsOpen] = useState(false);
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [generalMessages, setGeneralMessages] = useState<ChatMessage[]>([]);
  const [input, setInput] = useState("");
  const [loadingHistory, setLoadingHistory] = useState(false);
  const [sending, setSending] = useState(false);
  const [error, setError] = useState<string | null>(null);



  useEffect(() => {
    if (!conversationId) {
      setMessages(generalMessages);
      return;
    }

    let cancelled = false;
    setLoadingHistory(true);
    setError(null);

    getChatHistory(conversationId)
      .then((history) => {
        if (cancelled) return;
        const formatted: ChatMessage[] = history.map((item) => ({
          role: item.role === "assistant" ? "assistant" : "user",
          text: item.content,
          time: item.created_at ? new Date(item.created_at).toLocaleTimeString("es-ES", { hour: "2-digit", minute: "2-digit" }) : "",
        }));
        setMessages(formatted);
      })
      .catch((err: unknown) => {
        if (cancelled) return;
        setError(err instanceof Error ? err.message : "No se pudo cargar el historial");
      })
      .finally(() => {
        if (!cancelled) setLoadingHistory(false);
      });

    return () => {
      cancelled = true;
    };
  }, [conversationId, generalMessages]);

  async function send(text: string) {
    if (!text.trim() || sending) return;

    const now = new Date();
    const time = `${now.getHours()}:${String(now.getMinutes()).padStart(2, "0")}`;
    setError(null);
    setSending(true);

    const newMessage: ChatMessage = { role: "user", text, time };
    setMessages((current) => [...current, newMessage]);
    if (!conversationId) {
      setGeneralMessages((current) => [...current, newMessage]);
    }
    setInput("");

    try {
      if (conversationId) {
        const response = await sendChatMessage(conversationId, text);
        const assistantMsg: ChatMessage = {
          role: "assistant",
          text: response.reply,
          time,
          toolCalls: response.tool_calls,
        };
        setMessages((current) => [...current, assistantMsg]);

        if (response.tool_calls && response.tool_calls.some((t) => t.tool === "update_problem_permanently")) {
          const pid = activeProblem?.id || activeProblem?.problem_id;
          if (pid) {
            getProblem(pid).then((newProblem) => {
              setActiveProblems((prev) => ({
                ...prev,
                [newProblem.module_type]: {
                  ...newProblem,
                  problem_id: newProblem.id,
                  conversation_id: activeProblem?.conversation_id,
                } as any,
              }));
            }).catch(console.error);
          }
        }
      } else {
        const historyForApi = generalMessages.map((m) => ({ role: m.role, content: m.text }));
        const response = await sendGeneralChatMessage(text, historyForApi);
        const assistantMsg: ChatMessage = {
          role: "assistant",
          text: response.reply,
          time,
          toolCalls: response.tool_calls,
        };
        setMessages((current) => [...current, assistantMsg]);
        setGeneralMessages((current) => [...current, assistantMsg]);
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "No se pudo enviar el mensaje");
      setMessages((current) => current.slice(0, -1));
      if (!conversationId) {
        setGeneralMessages((current) => current.slice(0, -1));
      }
    } finally {
      setSending(false);
    }
  }

  if (!isOpen) {
    return (
      <button
        onClick={() => setIsOpen(true)}
        className="fixed bottom-6 right-6 w-14 h-14 bg-blue-600 rounded-full shadow-lg flex items-center justify-center text-white hover:bg-blue-700 transition-colors z-50 cursor-pointer"
      >
        <MessageSquare size={24} />
      </button>
    );
  }

  return (
    <div className="fixed bottom-6 right-6 w-96 h-[600px] max-h-[85vh] bg-white border border-slate-200 rounded-xl shadow-2xl flex flex-col z-50 overflow-hidden">
      <div className="px-4 py-3 border-b border-slate-200 bg-slate-50 flex items-center gap-2">
        <div className="w-2 h-2 rounded-full bg-emerald-500 animate-pulse" />
        <span className="text-sm font-semibold text-slate-800">IA Socrática</span>
        <Badge color="green">Activo</Badge>
        {conversationId ? <Badge color="blue">Conversación #{conversationId}</Badge> : <Badge color="amber">Modo Biblioteca (RAG)</Badge>}
        <button onClick={() => setIsOpen(false)} className="ml-auto text-slate-400 hover:text-slate-600 transition-colors cursor-pointer p-1">
          <X size={16} />
        </button>
      </div>

      {error && (
        <div className="p-3 border-b border-slate-200">
          <Alert variant="destructive">
            <AlertTitle>Error</AlertTitle>
            <AlertDescription>{error}</AlertDescription>
          </Alert>
        </div>
      )}

      <div className="flex-1 overflow-y-auto p-4 space-y-3 scrollbar-thin">
        {loadingHistory ? (
          <div className="space-y-3">
            <Skeleton className="h-16 w-[85%] rounded-xl" />
            <Skeleton className="ml-auto h-16 w-[80%] rounded-xl" />
            <Skeleton className="h-16 w-[75%] rounded-xl" />
          </div>
        ) : messages.length === 0 ? (
          <div className="rounded-xl border border-dashed border-slate-200 bg-slate-50 p-4 text-xs text-slate-500 leading-relaxed text-center">
            {conversationId
              ? "Pregunta sobre el problema actual o pide un análisis de sensibilidad."
              : "Pregunta cualquier concepto de Investigación Operativa. Consultaré directamente tu biblioteca de PDFs (Modo RAG Socrático)."
            }
          </div>
        ) : (
          <>
            {messages.map((message, index) => (
              <div key={`${message.role}-${index}`} className={`flex gap-2 ${message.role === "user" ? "flex-row-reverse" : ""}`}>
                {message.role === "assistant" && (
                  <div className="w-7 h-7 rounded-full bg-blue-600 flex items-center justify-center flex-shrink-0 mt-0.5">
                    <Zap size={13} className="text-white" />
                  </div>
                )}
                <div className={`max-w-[85%] ${message.role === "assistant" ? "" : "items-end"}`}>
                  <div className={`px-3 py-2 rounded-xl text-sm leading-relaxed ${message.role === "assistant"
                    ? "bg-blue-50 text-slate-800 border border-blue-100 rounded-tl-sm prose prose-sm prose-slate max-w-none prose-p:my-1 prose-ul:my-1 prose-li:my-0"
                    : "bg-blue-600 text-white rounded-tr-sm"
                    }`}>
                    {message.role === "assistant" ? (
                      <Markdown remarkPlugins={[remarkMath]} rehypePlugins={[rehypeKatex]}>{message.text}</Markdown>
                    ) : (
                      message.text
                    )}
                  </div>
                  <div className={`flex items-center gap-2 mt-0.5 ${message.role === "user" ? "justify-end" : ""}`}>
                    <span className="text-[10px] text-slate-400 block">{message.time}</span>
                    {message.toolCalls && message.toolCalls.length > 0 && (
                      <Badge color="purple">🔧 Recalculado con Python</Badge>
                    )}
                  </div>
                </div>
              </div>
            ))}
            {sending && (
              <div className="flex gap-2">
                <div className="w-7 h-7 rounded-full bg-blue-600 flex items-center justify-center flex-shrink-0 mt-0.5">
                  <Zap size={13} className="text-white" />
                </div>
                <div className="max-w-[85%]">
                  <div className="px-4 py-3 bg-blue-50 border border-blue-100 rounded-xl rounded-tl-sm flex items-center gap-1.5 h-9">
                    <div className="w-1.5 h-1.5 bg-blue-400 rounded-full animate-bounce [animation-delay:-0.3s]" />
                    <div className="w-1.5 h-1.5 bg-blue-400 rounded-full animate-bounce [animation-delay:-0.15s]" />
                    <div className="w-1.5 h-1.5 bg-blue-400 rounded-full animate-bounce" />
                  </div>
                </div>
              </div>
            )}
          </>
        )}
      </div>


      <div className="p-3 border-t border-slate-200">
        <div className="flex gap-2 items-end">
          <textarea
            value={input}
            onChange={(e) => setInput(e.target.value)}
            onKeyDown={(e) => {
              if (e.key === "Enter" && !e.shiftKey) {
                e.preventDefault();
                void send(input);
              }
            }}
            placeholder={conversationId ? "Escribe tu pregunta o pega tu modelo..." : "Pregunta sobre la teoría de Inv. Operativa (RAG)..."}
            rows={2}
            disabled={sending}
            className="flex-1 text-sm border border-slate-200 rounded-lg px-3 py-2 resize-none focus:outline-none focus:ring-2 focus:ring-blue-500/30 focus:border-blue-400 bg-slate-50 disabled:opacity-60"
          />
          <button
            onClick={() => void send(input)}
            disabled={sending}
            className="w-9 h-9 bg-blue-600 hover:bg-blue-700 rounded-lg flex items-center justify-center text-white transition-colors flex-shrink-0 cursor-pointer disabled:opacity-50"
          >
            <Send size={15} />
          </button>
        </div>
        <button className="mt-2 w-full text-[11px] text-slate-500 hover:text-blue-600 transition-colors cursor-pointer">
          Registrar interacción →
        </button>
      </div>
    </div>
  );
}

function Dashboard({ setScreen }: { setScreen: (s: Screen) => void }) {
  const [historyItems, setHistoryItems] = useState<ProblemRecord[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    getHistory()
      .then(setHistoryItems)
      .catch(console.error)
      .finally(() => setLoading(false));
  }, []);

  const modules = [
    { id: "lp" as Screen, icon: TrendingUp, name: "Programación Lineal", desc: "Modelos LP, Simplex, análisis de sensibilidad", progress: 72, color: "blue", badge: "En progreso" },
    { id: "transporte" as Screen, icon: Truck, name: "Transporte", desc: "Matriz de costos, MODI, Stepping Stone", progress: 45, color: "purple", badge: "En progreso" },
    { id: "redes" as Screen, icon: Network, name: "Redes y Flujos", desc: "Ruta mínima, flujo máximo, asignación", progress: 20, color: "amber", badge: "Iniciado" },
    { id: "ilp" as Screen, icon: Binary, name: "PL Entera (ILP)", desc: "Branch & Bound, variables binarias", progress: 0, color: "red", badge: "No iniciado" },
    { id: "dinamica" as Screen, icon: GitBranch, name: "Prog. Dinámica", desc: "Etapas, estados, función de retorno f*", progress: 35, color: "green", badge: "En progreso" },
    { id: "inventarios" as Screen, icon: Package, name: "Inventarios", desc: "EOQ, punto de reorden, lote económico", progress: 58, color: "blue", badge: "En progreso" },
  ];

  const stats = [
    { label: "Problemas resueltos", value: historyItems.length.toString(), icon: CheckCircle, color: "text-emerald-600" },
    { label: "Modelos validados", value: historyItems.length > 0 ? (historyItems.length - 1).toString() : "0", icon: Target, color: "text-blue-600" },
    { label: "Interacciones IA", value: "—", icon: MessageSquare, color: "text-purple-600" },
  ];

  const colorMap: Record<string, string> = {
    blue: "bg-blue-100 text-blue-600",
    purple: "bg-purple-100 text-purple-600",
    amber: "bg-amber-100 text-amber-600",
    red: "bg-red-100 text-red-600",
    green: "bg-emerald-100 text-emerald-600",
  };

  const progressColor: Record<string, string> = { blue: "blue", purple: "purple", amber: "amber", red: "red", green: "green" };

  return (
    <div className="flex-1 overflow-y-auto p-6 space-y-6 bg-[#f8f9fb]">
      {/* Welcome Banner */}
      <div className="bg-gradient-to-r from-[#0f1629] to-[#1e3a6e] rounded-xl p-6 text-white relative overflow-hidden">
        <div className="absolute right-0 top-0 w-64 h-full opacity-10">
          <div className="w-48 h-48 rounded-full border-2 border-white absolute -right-12 -top-12" />
          <div className="w-32 h-32 rounded-full border border-white absolute right-16 bottom-4" />
        </div>
        <Badge color="blue">Semestre 2026-I</Badge>
        <h1 className="text-2xl font-bold mt-2 mb-1">OR Tutor — Tu asistente socrático</h1>
        <p className="text-blue-200 text-sm max-w-xl">Investigación Operativa con Inteligencia Artificial. Construye modelos, valídalos con IA y desarrolla tu razonamiento matemático paso a paso.</p>
        <div className="mt-4 flex gap-3">
          <button onClick={() => setScreen("wizard")} className="px-4 py-2 bg-blue-500 hover:bg-blue-400 rounded-lg text-sm font-medium transition-colors cursor-pointer flex items-center gap-2">
            <Plus size={15} /> Nuevo problema
          </button>
          <button className="px-4 py-2 bg-white/10 hover:bg-white/20 rounded-lg text-sm font-medium transition-colors cursor-pointer">
            Ver historial
          </button>
        </div>
      </div>

      {/* Stats */}
      <div className="grid grid-cols-4 gap-4">
        {stats.map((s) => (
          <Card key={s.label} className="p-4">
            <div className="flex items-center gap-3">
              <div className={`w-9 h-9 rounded-lg flex items-center justify-center bg-slate-50 ${s.color}`}>
                <s.icon size={18} />
              </div>
              <div>
                <div className="text-xl font-bold text-slate-900">{s.value}</div>
                <div className="text-xs text-slate-500">{s.label}</div>
              </div>
            </div>
          </Card>
        ))}
      </div>

      <div className="grid grid-cols-3 gap-6">
        {/* Module Cards */}
        <div className="col-span-2 space-y-4">
          <SectionTitle>Módulos del curso</SectionTitle>
          <div className="grid grid-cols-2 gap-4">
            {modules.map((m) => (
              <Card key={m.id} className="p-4 hover:shadow-md transition-shadow cursor-pointer group">
                <div className="flex items-start justify-between mb-3">
                  <div className={`w-9 h-9 rounded-lg flex items-center justify-center ${colorMap[m.color]}`}>
                    <m.icon size={18} />
                  </div>
                  <Badge color={m.badge === "Completado" ? "green" : m.badge === "No iniciado" ? "gray" : "blue"}>
                    {m.badge}
                  </Badge>
                </div>
                <h3 className="text-sm font-semibold text-slate-800 mb-1">{m.name}</h3>
                <p className="text-xs text-slate-500 mb-3 leading-relaxed">{m.desc}</p>
                <div className="mb-3">
                  <div className="flex justify-between text-xs text-slate-500 mb-1">
                    <span>Progreso</span><span>{m.progress}%</span>
                  </div>
                  <ProgressBar value={m.progress} color={progressColor[m.color]} />
                </div>
                <button
                  onClick={() => setScreen(m.id)}
                  className="w-full py-1.5 text-xs font-medium text-blue-600 border border-blue-200 hover:bg-blue-50 rounded-lg transition-colors cursor-pointer flex items-center justify-center gap-1"
                >
                  Continuar <ChevronRight size={13} />
                </button>
              </Card>
            ))}
          </div>
        </div>

        {/* Right Panel */}
        <div className="space-y-4">

          {/* Actividad reciente */}
          <SectionTitle>Actividad reciente</SectionTitle>
          <Card className="divide-y divide-slate-100">
            {loading ? (
              <div className="p-4 text-center text-xs text-slate-500">Cargando historial...</div>
            ) : historyItems.length === 0 ? (
              <div className="p-4 text-center text-xs text-slate-500">No has resuelto ningún problema aún.</div>
            ) : (
              historyItems.slice(0, 5).map((r) => (
                <div key={r.id} className="p-3 hover:bg-slate-50 transition-colors cursor-pointer" onClick={() => setScreen((r.module_type as Screen) || "lp")}>
                  <div className="flex items-start justify-between gap-2">
                    <div className="flex-1 min-w-0">
                      <div className="text-xs font-medium text-slate-800 truncate">{r.statement}</div>
                      <div className="text-[11px] text-slate-500 mt-0.5">{moduleDisplayNames[r.module_type as ModuleType] || r.module_type} · {new Date(r.created_at).toLocaleDateString()}</div>
                    </div>
                    <Badge color="green">Resuelto</Badge>
                  </div>
                </div>
              ))
            )}
          </Card>
        </div>
      </div>
    </div>
  );
}

function useCurrentProblem(moduleType: ModuleType) {
  const { activeProblems } = useAppContext();
  const problem = activeProblems[moduleType] || null;
  return { activeProblem: problem, problem };
}

function SensitivityCard({
  problemId,
  title = "Análisis de sensibilidad",
  emptyLabel = "Ejemplo — resuelve un problema para ver la sensibilidad real",
}: {
  problemId?: number | null;
  title?: string;
  emptyLabel?: string;
}) {
  const [data, setData] = useState<SensitivityResponse | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const sensitivityRows = data?.sensitivity?.parameters ?? [];

  useEffect(() => {
    if (problemId && !data && !loading && !error) {
      void handleRun();
    }
  }, [problemId]);

  async function handleRun() {
    if (!problemId || loading) return;
    setLoading(true);
    setError(null);
    try {
      const result = await runSensitivity(problemId);
      setData(result);
    } catch (err) {
      setError(err instanceof Error ? err.message : "No se pudo calcular la sensibilidad");
    } finally {
      setLoading(false);
    }
  }

  return (
    <Card className="p-5">
      <div className="flex items-center justify-between gap-3 mb-3">
        <div className="flex items-center gap-2">
          <span className="w-6 h-6 bg-purple-600 text-white rounded-full flex items-center justify-center text-xs font-bold">9</span>
          <h3 className="text-sm font-semibold text-slate-800">{title}</h3>
        </div>
        <button
          onClick={() => void handleRun()}
          disabled={!problemId || loading}
          className="px-3 py-1.5 text-xs rounded-lg border border-purple-200 text-purple-700 hover:bg-purple-50 transition-colors disabled:opacity-50"
        >
          {loading ? "Calculando..." : "Análisis de sensibilidad"}
        </button>
      </div>

      {!problemId && (
        <Alert>
          <AlertTitle>Ejemplo</AlertTitle>
          <AlertDescription>{emptyLabel}</AlertDescription>
        </Alert>
      )}

      {error && (
        <div className="mt-3">
          <Alert variant="destructive">
            <AlertTitle>Error</AlertTitle>
            <AlertDescription>{error}</AlertDescription>
          </Alert>
        </div>
      )}

      {loading ? (
        <div className="space-y-3 mt-3">
          <Skeleton className="h-8 w-full" />
          <Skeleton className="h-8 w-full" />
          <Skeleton className="h-20 w-full" />
        </div>
      ) : data?.ai_analysis ? (
        <div className="mt-4 p-6 rounded-xl border border-slate-200 bg-white shadow-sm text-sm text-slate-700 whitespace-pre-wrap leading-relaxed prose prose-sm prose-slate max-w-none prose-p:my-2">
          <Markdown remarkPlugins={[remarkMath]} rehypePlugins={[rehypeKatex]}>{data.ai_analysis}</Markdown>
        </div>
      ) : sensitivityRows.length > 0 ? (
        <div className="mt-4 space-y-4">
          {sensitivityRows.map((parameter) => (
            <div key={parameter.path} className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm">
              <div className="flex items-center gap-2 mb-2">
                <h4 className="font-semibold text-slate-800 text-sm">Parámetro:</h4>
                <span className="font-mono text-sm text-blue-700 bg-blue-50 px-2 py-0.5 rounded">{parameter.path}</span>
                {parameter.critical && <Badge color="red">Crítico</Badge>}
              </div>
              <p className="text-sm text-slate-600 mb-4">
                El valor original de este parámetro es <strong>{formatNumber(parameter.original_value, 4)}</strong>.
                {parameter.elasticity_approx != null && (
                  <span> Su elasticidad aproximada es <strong>{parameter.elasticity_approx}</strong>.</span>
                )}
              </p>

              <div className="space-y-2">
                {parameter.points.map((point) => {
                  const cmp = point.comparison;
                  const enter = cmp?.entering_variables ?? [];
                  const leave = cmp?.leaving_variables ?? [];
                  return (
                    <div key={point.delta_pct} className="text-sm text-slate-700 bg-slate-50 p-3 rounded-lg border border-slate-100">
                      <div>
                        <strong>Cambio al {point.delta_pct > 0 ? "+" : ""}{point.delta_pct}%: </strong>
                        Si el valor cambia a <strong>{formatNumber(point.new_param_value, 4)}</strong>,
                        el nuevo valor óptimo (Z) sería <strong>{point.new_objective_value ?? "—"}</strong>
                        {point.objective_change_pct != null && (
                          <span className="text-slate-500"> (variación del {point.objective_change_pct > 0 ? "+" : ""}{point.objective_change_pct}%)</span>
                        )}.
                      </div>

                      {(enter.length > 0 || leave.length > 0) && (
                        <div className="mt-2 flex gap-3 text-xs">
                          {enter.length > 0 && <span className="text-emerald-700 font-medium">Entra a la base: {enter.join(", ")}</span>}
                          {leave.length > 0 && <span className="text-red-700 font-medium">Sale de la base: {leave.join(", ")}</span>}
                        </div>
                      )}
                      {cmp?.feasibility_changed && (
                        <div className="mt-1 text-xs text-amber-700 font-medium">
                          ¡Cambia la factibilidad! Pasa de ser {cmp.was_feasible ? "factible" : "infactible"} a {cmp.is_feasible_now ? "factible" : "infactible"}.
                        </div>
                      )}
                      {cmp?.constraints_binding_changes && cmp.constraints_binding_changes.length > 0 && (
                        <div className="mt-1 text-xs text-slate-500">
                          Restricciones que cambian de estado (binding): {cmp.constraints_binding_changes.map((c) => c.constraint).join(", ")}.
                        </div>
                      )}
                    </div>
                  );
                })}
              </div>
            </div>
          ))}
        </div>
      ) : (
        <div className="mt-3 rounded-lg border border-dashed border-slate-200 bg-slate-50 p-3 text-xs text-slate-500">
          {problemId ? "Pulsa el botón para calcular la sensibilidad real del problema activo." : emptyLabel}
        </div>
      )}
    </Card>
  );
}

// ─── Vista de una tabla Simplex (snapshot) ─────────────────────────────────────
function TableauView({ tableau }: { tableau: { headers: string[]; basis: string[]; rows: number[][]; z_row: number[] } }) {
  return (
    <div className="overflow-x-auto">
      <table className="w-full text-[11px] border border-slate-200">
        <thead>
          <tr className="bg-slate-100">
            <th className="px-2 py-1 border border-slate-200 text-left">Base</th>
            {tableau.headers.map((h) => (
              <th key={h} className="px-2 py-1 border border-slate-200 font-mono">{h}</th>
            ))}
          </tr>
        </thead>
        <tbody>
          {tableau.rows.map((row, i) => (
            <tr key={i} className="odd:bg-white even:bg-slate-50">
              <td className="px-2 py-1 border border-slate-200 font-mono font-semibold text-blue-700">{tableau.basis[i]}</td>
              {row.map((val, j) => (
                <td key={j} className="px-2 py-1 border border-slate-200 font-mono text-right">{formatNumber(val, 3)}</td>
              ))}
            </tr>
          ))}
          <tr className="bg-amber-50">
            <td className="px-2 py-1 border border-slate-200 font-mono font-semibold">Z</td>
            {tableau.z_row.map((val, j) => (
              <td key={j} className="px-2 py-1 border border-slate-200 font-mono text-right">{formatNumber(val, 3)}</td>
            ))}
          </tr>
        </tbody>
      </table>
    </div>
  );
}

// ─── Bloque de una iteración de Simplex/Gran M/Dos Fases ───────────────────────
function IterationBlock({ iteration, index }: { iteration: Record<string, any>; index: number }) {
  return (
    <div className="rounded-lg border border-slate-200 p-3 space-y-2">
      <div className="text-xs font-semibold text-slate-700">Iteración {index + 1}</div>
      <div className="text-xs text-slate-600"><FormattedMarkdown text={iteration.note} /></div>
      {iteration.tableau_before && (
        <div>
          <div className="text-[11px] text-slate-500 mb-1">Tabla antes del pivoteo</div>
          <TableauView tableau={iteration.tableau_before} />
        </div>
      )}
      {iteration.tableau_after && (
        <div>
          <div className="text-[11px] text-slate-500 mb-1">
            Tabla después de pivotear (entra <span className="font-mono text-emerald-700">{iteration.entering_variable}</span>, sale <span className="font-mono text-red-700">{iteration.leaving_variable}</span>)
          </div>
          <TableauView tableau={iteration.tableau_after} />
        </div>
      )}
    </div>
  );
}

// ─── Tarjeta de procedimiento REAL según el método de LP seleccionado ──────────
// Corrige el bug de "el selector de método no cambia nada": lee
// solution.procedures[method] (calculado por Backend/app/solvers/simplex_trace.py)
// y renderiza la traza real correspondiente a Gráfico/Simplex/Gran M/Dos Fases/Software.
function MethodProcedureCard({ method, procedures, hasProblem }: { method: string; procedures?: Record<string, any>; hasProblem: boolean }) {
  const proc = procedures?.[method];

  return (
    <Card className="p-5">
      <div className="flex items-center gap-2 mb-3">
        <span className="w-6 h-6 bg-indigo-600 text-white rounded-full flex items-center justify-center text-xs font-bold">7.1</span>
        <h3 className="text-sm font-semibold text-slate-800">Procedimiento — {method}</h3>
      </div>

      {!hasProblem && (
        <Alert>
          <AlertTitle>Ejemplo</AlertTitle>
          <AlertDescription>Resuelve un problema para ver aquí el procedimiento real paso a paso del método seleccionado.</AlertDescription>
        </Alert>
      )}

      {hasProblem && !proc && (
        <div className="text-xs text-slate-500">Este problema aún no tiene una traza calculada para "{method}".</div>
      )}

      {hasProblem && proc && proc.available === false && (
        <Alert>
          <AlertTitle>No disponible para este modelo</AlertTitle>
          <AlertDescription>{proc.reason}</AlertDescription>
        </Alert>
      )}

      {hasProblem && proc && method === "Gráfico" && proc.available && (
        <div className="space-y-3">
          <div className="text-xs text-slate-600">
            Vértices reales de la región factible (intersección de restricciones), evaluando Z en cada uno:
          </div>
          <div className="overflow-x-auto">
            <table className="w-full text-xs">
              <thead>
                <tr className="bg-slate-50 border-b border-slate-200">
                  <th className="px-3 py-2 text-left">{proc.x_variable}</th>
                  <th className="px-3 py-2 text-left">{proc.y_variable}</th>
                  <th className="px-3 py-2 text-left">Z</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {proc.feasible_vertices?.map((v: any, i: number) => {
                  const isOptimal = v.x === proc.optimal_vertex?.x && v.y === proc.optimal_vertex?.y;
                  return (
                    <tr key={i} className={isOptimal ? "bg-emerald-50 font-semibold" : ""}>
                      <td className="px-3 py-2 font-mono">{formatNumber(v.x, 3)}</td>
                      <td className="px-3 py-2 font-mono">{formatNumber(v.y, 3)}</td>
                      <td className="px-3 py-2 font-mono">{formatNumber(v.z, 3)} {isOptimal && "← óptimo"}</td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
          <div className="mt-4">
            <LPGraph
              vertices={proc.feasible_vertices}
              xName={proc.x_variable}
              yName={proc.y_variable}
              objectiveSense={proc.optimal_vertex?.sense ?? "MAX"}
            />
          </div>
          <div className="text-xs text-slate-500"><FormattedMarkdown text={proc.note} /></div>
        </div>
      )}

      {hasProblem && proc && method === "Simplex" && proc.available && (
        <div className="space-y-3">
          {proc.iterations?.map((it: any, i: number) => <IterationBlock key={i} iteration={it} index={i} />)}
          <div className="text-xs font-semibold text-emerald-700">Z* = {formatNumber(proc.final_objective_value, 4)}</div>
        </div>
      )}

      {hasProblem && proc && method === "Gran M" && proc.available && (
        <div className="space-y-3">
          <div className="text-xs text-slate-600"><FormattedMarkdown text={proc.note + " (M = " + (proc.M?.toLocaleString?.() ?? proc.M) + ")"} /></div>
          {proc.iterations?.map((it: any, i: number) => <IterationBlock key={i} iteration={it} index={i} />)}
          <div className="text-xs font-semibold text-emerald-700">Z* = {formatNumber(proc.final_objective_value, 4)}</div>
        </div>
      )}

      {hasProblem && proc && method === "Dos Fases" && proc.available && (
        <div className="space-y-4">
          <div>
            <div className="text-xs font-semibold text-slate-700 mb-2">Fase 1 — minimizar suma de artificiales</div>
            {proc.phase1?.skipped ? (
              <div className="text-xs text-slate-500"><FormattedMarkdown text={proc.phase1.note} /></div>
            ) : (
              <div className="space-y-3">
                {proc.phase1?.iterations?.map((it: any, i: number) => <IterationBlock key={i} iteration={it} index={i} />)}
                <div className="text-xs text-slate-600">Suma de artificiales al final de fase 1: {formatNumber(proc.phase1?.sum_artificial_optimal, 4)}</div>
              </div>
            )}
          </div>
          {proc.phase2_iterations && (
            <div>
              <div className="text-xs font-semibold text-slate-700 mb-2">Fase 2 — optimizar el objetivo real</div>
              <div className="space-y-3">
                {proc.phase2_iterations.map((it: any, i: number) => <IterationBlock key={i} iteration={it} index={i} />)}
              </div>
            </div>
          )}
          {proc.final_objective_value != null && (
            <div className="text-xs font-semibold text-emerald-700">Z* = {formatNumber(proc.final_objective_value, 4)}</div>
          )}
        </div>
      )}

      {hasProblem && proc && method === "Software" && (
        <div className="text-xs text-slate-600"><FormattedMarkdown text={proc.note} /></div>
      )}
    </Card>
  );
}

// ─── Screen: LP Module ────────────────────────────────────────────────────────
function LPModule() {
  const { problem } = useCurrentProblem("lp");
  const [objType, setObjType] = useState<"MAX" | "MIN">("MAX");
  const [method, setMethod] = useState("Simplex");

  const model = problem?.params as {
    variables?: string[];
    var_labels?: Record<string, string>;
    objective?: { sense?: string; coefficients?: Record<string, number> };
    constraints?: Array<{ name?: string; coefficients?: Record<string, number>; relation?: string; rhs?: number }>;
  } | undefined;
  const solution = problem?.solution as LPSolution | undefined;
  const variableNames = model?.variables?.length ? model.variables : ["x1", "x2"];
  const variableLabels = model?.var_labels ?? { x1: "Unidades de A", x2: "Unidades de B" };
  const objectiveCoefficients = model?.objective?.coefficients ?? { x1: 5, x2: 4 };
  const constraints = model?.constraints ?? [
    { name: "Horas máquina", coefficients: { x1: 6, x2: 4 }, relation: "<=", rhs: 240 },
    { name: "Materia prima", coefficients: { x1: 4, x2: 8 }, relation: "<=", rhs: 500 },
  ];

  const dynamicObjective = `${model?.objective?.sense?.toUpperCase() ?? "MAX"}  Z = ${variableNames
    .map((variable) => `${objectiveCoefficients[variable] ?? 0}${variable}`)
    .join(" + ")}`;

  const dynamicConstraints = constraints.map((constraint) => {
    const expression = variableNames
      .map((variable) => `${constraint.coefficients?.[variable] ?? 0}${variable}`)
      .join(" + ");
    return `${expression}  ${constraint.relation ?? "<="}  ${constraint.rhs ?? 0}`;
  });

  const solutionVariables = solution?.variables ?? variableNames.map((variable, index) => ({
    name: variable,
    label: variableLabels[variable] ?? `Variable ${index + 1}`,
    value: index === 0 ? 30 : 15,
  }));

  const solutionValue = solution?.objective_value ?? 210;
  const moduleTitle = problem ? moduleDisplayNames.lp : "Prog. Lineal";

  return (
    <div className="flex-1 flex flex-col overflow-hidden">
      <div className="flex-1 flex overflow-hidden">
        <div className="flex-[3] overflow-y-auto p-6 space-y-5 bg-[#f8f9fb]">
          {!problem && (
            <Alert>
              <AlertTitle>Ejemplo</AlertTitle>
              <AlertDescription>Resuelve un problema para ver aquí tus datos reales del backend.</AlertDescription>
            </Alert>
          )}

          <Card className="p-5">
            <div className="flex items-center gap-2 mb-3">
              <span className="w-6 h-6 bg-blue-600 text-white rounded-full flex items-center justify-center text-xs font-bold">1</span>
              <h3 className="text-sm font-semibold text-slate-800">Descripción del problema</h3>
            </div>
            <textarea
              className="w-full h-24 text-sm border border-slate-200 rounded-lg px-3 py-2 resize-none focus:outline-none focus:ring-2 focus:ring-blue-500/30 focus:border-blue-400 bg-white"
              value={problem?.statement ?? "Una fábrica produce dos productos A y B. El producto A genera $5 de ganancia por unidad y el B genera $4. Se dispone de 240 horas de máquina y 500 kg de materia prima. Cada unidad de A requiere 6h máquina y 4kg MP; cada unidad de B requiere 4h máquina y 8kg MP. Maximizar la ganancia total."}
              readOnly
            />
          </Card>

          <Card className="p-5">
            <div className="flex items-center gap-2 mb-3">
              <span className="w-6 h-6 bg-blue-600 text-white rounded-full flex items-center justify-center text-xs font-bold">2</span>
              <h3 className="text-sm font-semibold text-slate-800">Tabla de datos</h3>
            </div>
            <div className="overflow-x-auto">
              <table className="w-full text-xs">
                <thead>
                  <tr className="bg-slate-50 border-b border-slate-200">
                    <th className="px-3 py-2 text-left font-semibold text-slate-600">Restricción</th>
                    {variableNames.map((variable) => (
                      <th key={variable} className="px-3 py-2 text-left font-semibold text-slate-600">
                        {variableLabels[variable] ?? variable}
                      </th>
                    ))}
                    <th className="px-3 py-2 text-left font-semibold text-slate-600">Disponibilidad</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {constraints.map((constraint) => (
                    <tr key={constraint.name} className="hover:bg-slate-50">
                      <td className="px-3 py-2 text-slate-700">{constraint.name ?? "Restricción"}</td>
                      {variableNames.map((variable) => (
                        <td key={variable} className="px-3 py-2 text-slate-700 font-mono">
                          {formatScalar(constraint.coefficients?.[variable])}
                        </td>
                      ))}
                      <td className="px-3 py-2 text-slate-700 font-mono">{formatScalar(constraint.rhs)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </Card>

          <Card className="p-5">
            <div className="flex items-center gap-2 mb-3">
              <span className="w-6 h-6 bg-blue-600 text-white rounded-full flex items-center justify-center text-xs font-bold">3</span>
              <h3 className="text-sm font-semibold text-slate-800">Variables de decisión</h3>
            </div>
            <div className="space-y-2">
              {variableNames.map((variable, index) => (
                <div key={variable} className="flex items-center gap-3 p-3 bg-slate-50 rounded-lg border border-slate-200">
                  <span className="font-mono text-blue-700 font-semibold text-sm w-8">{variable}</span>
                  <span className="flex-1 text-sm text-slate-700">{variableLabels[variable] ?? `Variable ${index + 1}`}</span>
                  <Badge color="gray">unidades</Badge>
                </div>
              ))}
              <button className="text-xs text-blue-600 hover:text-blue-800 flex items-center gap-1 cursor-pointer">
                <Plus size={12} /> Agregar variable
              </button>
            </div>
          </Card>

          <Card className="p-5">
            <div className="flex items-center gap-2 mb-3">
              <span className="w-6 h-6 bg-blue-600 text-white rounded-full flex items-center justify-center text-xs font-bold">4</span>
              <h3 className="text-sm font-semibold text-slate-800">Función objetivo</h3>
            </div>
            <div className="flex items-center gap-3">
              <div className="flex rounded-lg overflow-hidden border border-slate-200">
                {(["MAX", "MIN"] as const).map((type) => (
                  <button
                    key={type}
                    disabled
                    className={`px-4 py-2 text-xs font-semibold transition-colors cursor-not-allowed ${objType === type ? "bg-blue-600 text-white" : "bg-slate-100 text-slate-400 opacity-50"
                      }`}
                  >
                    {type}
                  </button>
                ))}
              </div>
              <span className="font-mono text-sm text-slate-700">Z =</span>
              <input value={dynamicObjective.replace(/^MAX\s+Z\s+=\s+|^MIN\s+Z\s+=\s+/, "")} readOnly className="flex-1 font-mono text-sm border border-slate-200 rounded-lg px-3 py-2 focus:outline-none focus:ring-2 focus:ring-blue-500/30 bg-white" />
            </div>
          </Card>

          <Card className="p-5">
            <div className="flex items-center gap-2 mb-3">
              <span className="w-6 h-6 bg-blue-600 text-white rounded-full flex items-center justify-center text-xs font-bold">5</span>
              <h3 className="text-sm font-semibold text-slate-800">Restricciones</h3>
            </div>
            <div className="overflow-x-auto">
              <table className="w-full text-xs">
                <thead>
                  <tr className="bg-slate-50 border-b border-slate-200">
                    {["Nombre", "Expresión", "Tipo", "Límite"].map((header) => (
                      <th key={header} className="px-3 py-2 text-left font-semibold text-slate-600">{header}</th>
                    ))}
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {constraints.map((constraint) => (
                    <tr key={`${constraint.name}-${constraint.rhs}`} className="hover:bg-slate-50">
                      <td className="px-3 py-2 text-slate-700 font-mono">{constraint.name ?? "Restricción"}</td>
                      <td className="px-3 py-2 text-slate-700 font-mono">{variableNames.map((variable) => `${constraint.coefficients?.[variable] ?? 0}${variable}`).join(" + ")}</td>
                      <td className="px-3 py-2"><span className="font-mono font-bold text-blue-700">{constraint.relation ?? "<="}</span></td>
                      <td className="px-3 py-2 text-slate-700 font-mono">{formatScalar(constraint.rhs)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
            <button className="mt-2 text-xs text-blue-600 hover:text-blue-800 flex items-center gap-1 cursor-pointer">
              <Plus size={12} /> Agregar restricción
            </button>
          </Card>

          <Card className="p-5">
            <div className="flex items-center justify-between mb-3">
              <div className="flex items-center gap-2">
                <span className="w-6 h-6 bg-blue-600 text-white rounded-full flex items-center justify-center text-xs font-bold">6</span>
                <h3 className="text-sm font-semibold text-slate-800">Modelo matemático completo</h3>
              </div>
              <Badge color="green"><CheckCircle size={11} className="mr-1" />{problem ? "Válido" : "Ejemplo"}</Badge>
            </div>
            <FormulaBlock>
              {`${dynamicObjective}\n\nSujeto a:\n${dynamicConstraints.map((constraint) => `  ${constraint}`).join("\n")}`}
            </FormulaBlock>
          </Card>

          <Card className="p-5">
            <div className="flex items-center gap-2 mb-3">
              <span className="w-6 h-6 bg-blue-600 text-white rounded-full flex items-center justify-center text-xs font-bold">7</span>
              <h3 className="text-sm font-semibold text-slate-800">Método de resolución</h3>
            </div>
            <div className="flex flex-wrap gap-2">
              {["Gráfico", "Simplex", "Gran M", "Dos Fases", "Software"].map((currentMethod) => (
                <button
                  key={currentMethod}
                  onClick={() => setMethod(currentMethod)}
                  className={`px-3 py-1.5 text-xs rounded-lg border transition-colors cursor-pointer ${method === currentMethod ? "bg-blue-600 text-white border-blue-600" : "bg-white text-slate-600 border-slate-200 hover:bg-slate-50"
                    }`}
                >
                  {currentMethod}
                </button>
              ))}
            </div>
          </Card>

          <MethodProcedureCard method={method} procedures={solution?.procedures} hasProblem={!!problem} />

          <Card className="p-5">
            <div className="flex items-center gap-2 mb-3">
              <span className="w-6 h-6 bg-emerald-600 text-white rounded-full flex items-center justify-center text-xs font-bold">8</span>
              <h3 className="text-sm font-semibold text-slate-800">Solución óptima</h3>
              <Badge color="green">Óptimo encontrado</Badge>
            </div>
            <div className="grid grid-cols-3 gap-3 mb-4">
              {solutionVariables.map((variable) => (
                <div key={variable.name} className="bg-emerald-50 border border-emerald-200 rounded-lg p-3 text-center">
                  <div className="text-lg font-bold text-emerald-700 font-mono">{formatNumber(variable.value, 4)} unidades</div>
                  <div className="text-xs text-emerald-600 mt-0.5">{variable.label ?? variable.name}</div>
                </div>
              ))}
              <div className="bg-emerald-50 border border-emerald-200 rounded-lg p-3 text-center">
                <div className="text-lg font-bold text-emerald-700 font-mono">${formatNumber(solutionValue, 4)}</div>
                <div className="text-xs text-emerald-600 mt-0.5">Z* (Ganancia)</div>
              </div>
            </div>
            <div className="bg-slate-50 rounded-lg p-3 text-xs space-y-1">
              {(solution?.constraints ?? constraints.map((constraint) => ({
                name: constraint.name ?? "Restricción",
                relation: constraint.relation ?? "<=",
                slack: 0,
                binding: true,
              }))).map((constraint, index) => {
                const isGreater = constraint.relation?.includes(">");
                const varName = isGreater ? `E${index + 1}` : `S${index + 1}`;
                const label = isGreater ? "Exceso" : "Holgura";
                return (
                  <div key={`${constraint.name ?? "restriction"}-${index}`} className="flex justify-between">
                    <span className="text-slate-500">{constraint.name ?? `Restricción ${index + 1}`}:</span>
                    <span className="font-mono text-slate-700">
                      {"slack" in constraint ? `${label} (${varName}) = ${formatScalar(constraint.slack)} ${constraint.binding ? "(activa)" : "(inactiva)"}` : "—"}
                    </span>
                  </div>
                );
              })}
            </div>
          </Card>

          <SensitivityCard
            key={JSON.stringify(problem?.params)}
            problemId={problem?.problem_id ?? null}
            emptyLabel="Resuelve un problema de programación lineal para calcular precios sombra y elasticidades reales."
          />
        </div>
        <AIChatPanel module={moduleTitle} conversationId={problem?.conversation_id ?? null} />
      </div>
    </div>
  );
}

// ─── Screen: Transporte ───────────────────────────────────────────────────────
function TransporteModule() {
  const { problem } = useCurrentProblem("transporte");
  const [initMethod, setInitMethod] = useState("Vogel");
  const [optMethod, setOptMethod] = useState("MODI");

  const model = problem?.params as {
    origins?: string[];
    destinations?: string[];
    supply?: number[];
    demand?: number[];
    costs?: number[][];
  } | undefined;
  const solution = problem?.solution as TransportSolution | undefined;
  const vam = solution?.procedures?.Vogel;
  const modi = solution?.procedures?.MODI;

  const origins = model?.origins?.length ? model.origins : ["O1", "O2", "O3"];
  const destinations = model?.destinations?.length ? model.destinations : ["D1", "D2", "D3", "D4"];
  const supply = model?.supply?.length ? model.supply : [120, 80, 60];
  const demand = model?.demand?.length ? model.demand : [90, 70, 50, 50];
  const costs = model?.costs?.length ? model.costs : [
    [2, 3, 1, 5],
    [7, 4, 3, 2],
    [6, 5, 8, 4],
  ];

  const getCellColor = (value: number) => {
    if (value <= 2) return "bg-emerald-100 text-emerald-800";
    if (value <= 4) return "bg-amber-50 text-amber-800";
    return "bg-red-50 text-red-800";
  };

  const totalSupply = supply.reduce((sum, value) => sum + value, 0);
  const totalDemand = demand.reduce((sum, value) => sum + value, 0);

  return (
    <div className="flex-1 flex overflow-hidden">
      <div className="flex-[3] overflow-y-auto p-6 space-y-5 bg-[#f8f9fb]">
        {!problem && (
          <Alert>
            <AlertTitle>Ejemplo</AlertTitle>
            <AlertDescription>Resuelve un problema de transporte para ver la matriz real y la asignación calculada por Python.</AlertDescription>
          </Alert>
        )}

        <div className="flex items-center gap-3 px-4 py-3 bg-emerald-50 border border-emerald-200 rounded-lg">
          <CheckCircle size={16} className="text-emerald-600" />
          <span className="text-sm font-medium text-emerald-800">
            {Math.abs(totalSupply - totalDemand) < 1e-6
              ? `BALANCEADO ✓ — Oferta total: ${totalSupply} = Demanda total: ${totalDemand}`
              : `DESBALANCEADO — Oferta total: ${totalSupply} / Demanda total: ${totalDemand}`}
          </span>
        </div>

        <Card className="p-5">
          <h3 className="text-sm font-semibold text-slate-800 mb-4">Matriz de costos unitarios (cij)</h3>
          <div className="overflow-x-auto">
            <table className="text-xs border-collapse">
              <thead>
                <tr>
                  <th className="w-20 px-3 py-2 bg-slate-100 border border-slate-200 text-slate-600">Origen \ Destino</th>
                  {destinations.map((destination) => (
                    <th key={destination} className="px-4 py-2 bg-slate-100 border border-slate-200 text-slate-600 font-semibold">{destination}</th>
                  ))}
                  <th className="px-3 py-2 bg-blue-50 border border-slate-200 text-blue-700 font-semibold">Oferta</th>
                </tr>
              </thead>
              <tbody>
                {costs.map((row, rowIndex) => (
                  <tr key={origins[rowIndex] ?? rowIndex}>
                    <td className="px-3 py-2 bg-slate-100 border border-slate-200 font-semibold text-slate-700">{origins[rowIndex] ?? `O${rowIndex + 1}`}</td>
                    {row.map((cell, colIndex) => (
                      <td key={`${rowIndex}-${colIndex}`} className={`px-4 py-2 border border-slate-200 font-mono font-semibold text-center ${getCellColor(cell)}`}>
                        {cell}
                      </td>
                    ))}
                    <td className="px-3 py-2 bg-blue-50 border border-slate-200 font-mono font-bold text-blue-800 text-center">{supply[rowIndex] ?? 0}</td>
                  </tr>
                ))}
                <tr>
                  <td className="px-3 py-2 bg-blue-50 border border-slate-200 font-semibold text-blue-700">Demanda</td>
                  {demand.map((value, index) => (
                    <td key={`${value}-${index}`} className="px-4 py-2 bg-blue-50 border border-slate-200 font-mono font-bold text-blue-800 text-center">{value}</td>
                  ))}
                  <td className="px-3 py-2 bg-blue-100 border border-slate-200 font-mono font-bold text-blue-900 text-center">{totalDemand}</td>
                </tr>
              </tbody>
            </table>
          </div>
          <div className="mt-3 flex items-center gap-3 text-[11px]">
            <span className="flex items-center gap-1"><span className="w-3 h-3 rounded bg-emerald-100 border border-emerald-300 inline-block" /> Costo bajo</span>
            <span className="flex items-center gap-1"><span className="w-3 h-3 rounded bg-amber-50 border border-amber-200 inline-block" /> Costo medio</span>
            <span className="flex items-center gap-1"><span className="w-3 h-3 rounded bg-red-50 border border-red-200 inline-block" /> Costo alto</span>
          </div>
        </Card>

        <Card className="p-5">
          <h3 className="text-sm font-semibold text-slate-800 mb-3">Método de solución inicial</h3>
          <div className="flex gap-2 mb-4">
            {["Esquina Noroeste", "Costo Mínimo", "Vogel"].map((method) => (
              <button
                key={method}
                onClick={() => setInitMethod(method)}
                className={`px-3 py-1.5 text-xs rounded-lg border transition-colors cursor-pointer ${initMethod === method ? "bg-blue-600 text-white border-blue-600" : "bg-white text-slate-600 border-slate-200 hover:bg-slate-50"
                  }`}
              >
                {method}
              </button>
            ))}
          </div>
          {problem && solution?.procedures?.[initMethod] ? (
            <div className="space-y-3">
              <div className="bg-amber-50 border border-amber-200 rounded-lg px-3 py-2 text-xs text-amber-800 flex items-center gap-2">
                <Info size={13} />
                Costo total de la solución inicial ({initMethod}): ${formatNumber(solution.procedures[initMethod].total_cost, 4)}
              </div>
              <div className="space-y-2 max-h-72 overflow-y-auto pr-1">
                {solution.procedures[initMethod].steps?.map((step: any, i: number) => (
                  <div key={i} className="rounded-lg border border-slate-200 p-2 text-[11px] text-slate-600">
                    <div className="font-semibold text-slate-700">Paso {i + 1}: asigna {step.allocated_units} unidades en (fila {step.selected_row}, columna {step.selected_col}), costo unitario {step.unit_cost}</div>
                    {step.closed?.length > 0 && <div className="mt-0.5">Se cierra: {step.closed.join(", ")}</div>}
                  </div>
                ))}
              </div>
            </div>
          ) : (
            <div className="bg-amber-50 border border-amber-200 rounded-lg px-3 py-2 text-xs text-amber-800 flex items-center gap-2">
              <Info size={13} />
              Resuelve un problema para ver la traza real paso a paso de este método.
            </div>
          )}
        </Card>

        <Card className="p-5">
          <h3 className="text-sm font-semibold text-slate-800 mb-3">Método de optimización</h3>
          <div className="flex gap-2 mb-4">
            {["MODI", "Stepping Stone"].map((method) => (
              <button
                key={method}
                onClick={() => setOptMethod(method)}
                className={`px-3 py-1.5 text-xs rounded-lg border transition-colors cursor-pointer ${optMethod === method ? "bg-purple-600 text-white border-purple-600" : "bg-white text-slate-600 border-slate-200 hover:bg-slate-50"
                  }`}
              >
                {method}
              </button>
            ))}
          </div>

          {problem && solution?.procedures?.[optMethod] && !solution.procedures[optMethod].error ? (
            <div className="mb-3 space-y-2 max-h-72 overflow-y-auto pr-1">
              {solution.procedures[optMethod].iterations?.map((it: any, i: number) => (
                <div key={i} className="rounded-lg border border-slate-200 p-2 text-[11px] text-slate-600">
                  <div className="font-semibold text-slate-700">Iteración {i + 1}</div>
                  <div className="mt-0.5"><FormattedMarkdown text={it.note} /></div>
                </div>
              ))}
              {solution.procedures[optMethod].final_total_cost != null && (
                <div className="text-xs text-slate-500">Costo total tras {optMethod}: ${formatNumber(solution.procedures[optMethod].final_total_cost, 4)}{solution.procedures[optMethod].matches_lp === false ? " (⚠ no coincide con el LP; revisar)" : ""}</div>
              )}
            </div>
          ) : problem && solution?.procedures?.[optMethod]?.error ? (
            <div className="mb-3 bg-red-50 border border-red-200 rounded-lg px-3 py-2 text-xs text-red-800">
              Error al calcular la traza: {solution.procedures[optMethod].error}
            </div>
          ) : null}

          <div className="p-4 bg-emerald-50 border border-emerald-200 rounded-lg">
            <div className="flex items-center justify-between mb-2">
              <span className="text-sm font-semibold text-emerald-800">Solución óptima encontrada</span>
              <Badge color="green">{problem ? "Backend real" : "Iteración 3"}</Badge>
            </div>
            <div className="text-2xl font-bold font-mono text-emerald-700">
              Costo mínimo: ${formatNumber(solution?.objective_value ?? 380, 4)}
            </div>
            <div className="text-xs text-emerald-600 mt-1 mb-4">
              {problem ? `Asignaciones reales devueltas: ${solution?.allocation?.length ?? 0}` : "Ahorro vs. solución inicial: $90 (19.1%)"}
            </div>
            {solution?.allocation && (
              <TransportGraph
                allocation={solution.allocation}
                origins={origins}
                destinations={destinations}
              />
            )}
          </div>
        </Card>


        {solution?.balance_note && (
          <Alert>
            <AlertTitle>Balance automático</AlertTitle>
            <AlertDescription>{solution.balance_note}</AlertDescription>
          </Alert>
        )}

        <SensitivityCard key={JSON.stringify(problem?.params)} problemId={problem?.problem_id ?? null} emptyLabel="Resuelve un problema de transporte para calcular la sensibilidad de costos y ofertas/demandas." />
        <AIChatPanel module="Transporte" conversationId={problem?.conversation_id ?? null} />
      </div>
    </div>
  );
}

// ─── Screen: Redes ────────────────────────────────────────────────────────────
function RedesModule() {
  const { problem } = useCurrentProblem("redes");
  const [activeModel, setActiveModel] = useState("Ruta más corta");
  const models = ["Ruta más corta", "Árbol expansión mínima", "Flujo máximo", "Flujo costo mínimo", "Asignación"];

  const model = problem?.params as {
    subtype?: string;
    nodes?: Array<string | { id: string }>;
    arcs?: Array<{ from: string; to: string; weight?: number }>;
    source?: string;
    sink?: string;
    directed?: boolean;
    cost_matrix?: number[][];
    workers?: string[];
    tasks?: string[];
    maximize?: boolean;
  } | undefined;
  const solution = problem?.solution as NetworkSolution | undefined;
  const subtype = model?.subtype ?? (solution && "subtype" in solution ? solution.subtype : "shortest_path");

  useEffect(() => {
    if (subtype === "mst") setActiveModel("Árbol expansión mínima");
    else if (subtype === "max_flow") setActiveModel("Flujo máximo");
    else if (subtype === "min_cost_flow") setActiveModel("Flujo costo mínimo");
    else if (subtype === "assignment") setActiveModel("Asignación");
    else setActiveModel("Ruta más corta");
  }, [subtype]);

  const nodes = useMemo(() => {
    const rawNodes = model?.nodes;
    if (Array.isArray(rawNodes) && rawNodes.length > 0) {
      return rawNodes.map((node, index) => {
        const id = typeof node === "string" ? node : node.id;
        return { id, x: 80 + index * 90, y: index % 2 === 0 ? 120 : 60, type: index === 0 ? "source" : index === rawNodes.length - 1 ? "sink" : "intermediate" };
      });
    }
    return [
      { id: "A", x: 80, y: 120, type: "source" },
      { id: "B", x: 220, y: 60, type: "intermediate" },
      { id: "C", x: 220, y: 180, type: "intermediate" },
      { id: "D", x: 360, y: 60, type: "intermediate" },
      { id: "E", x: 360, y: 180, type: "intermediate" },
      { id: "F", x: 500, y: 120, type: "sink" },
    ];
  }, [model?.nodes]);

  const arcs = model?.arcs?.length ? model.arcs : [
    { from: "A", to: "B", weight: 4 },
    { from: "A", to: "C", weight: 2 },
    { from: "B", to: "D", weight: 3 },
    { from: "B", to: "E", weight: 6 },
    { from: "C", to: "B", weight: 1 },
    { from: "C", to: "E", weight: 5 },
    { from: "D", to: "F", weight: 2 },
    { from: "E", to: "F", weight: 3 },
  ];

  const nodeById = (id: string) => nodes.find((node) => node.id === id) ?? nodes[0];
  const nodeColor = (type: string) => {
    if (type === "source") return "#3b82f6";
    if (type === "sink") return "#10b981";
    return "#64748b";
  };

  const optimalPath = solution && "optimal_path" in solution ? solution.optimal_path : ["A", "C", "B", "D", "F"];
  const treeEdgeSet = solution && "tree_edges" in solution
    ? new Set(solution.tree_edges.flatMap((e) => [`${e.from}->${e.to}`, `${e.to}->${e.from}`]))
    : null;
  const flowEdgeSet = solution && "flows" in solution
    ? new Set(solution.flows.filter((f) => f.flow > 0).map((f) => `${f.from}->${f.to}`))
    : null;
  const isOptimal = (from: string, to: string) => {
    if (treeEdgeSet) return treeEdgeSet.has(`${from}->${to}`);
    if (flowEdgeSet) return flowEdgeSet.has(`${from}->${to}`);
    for (let index = 0; index < optimalPath.length - 1; index += 1) {
      if (optimalPath[index] === from && optimalPath[index + 1] === to) return true;
    }
    return false;
  };
  const subtypeLabels: Record<string, string> = {
    shortest_path: "Ruta más corta",
    mst: "Árbol expansión mínima",
    max_flow: "Flujo máximo",
    min_cost_flow: "Flujo costo mínimo",
    assignment: "Asignación",
  };

  const stats = (() => {
    if (solution && "assignment" in solution) {
      return [
        { label: "Trabajadores", value: formatScalar(model?.workers?.length ?? solution.assignment.length) },
        { label: "Tareas", value: formatScalar(model?.tasks?.length ?? solution.assignment.length) },
        { label: "Costo total", value: `$${formatNumber(solution.objective_value, 4)}` },
        { label: "Emparejamientos", value: formatScalar(solution.assignment.length) },
      ];
    }
    if (solution && "max_flow_value" in solution) {
      return [
        { label: "Nodos totales", value: formatScalar(nodes.length) },
        { label: "Arcos totales", value: formatScalar(arcs.length) },
        { label: "Flujo máximo", value: formatScalar(solution.max_flow_value) },
        { label: "Coste / objetivo", value: formatScalar(solution.objective_value) },
      ];
    }
    if (solution && "tree_edges" in solution) {
      return [
        { label: "Nodos totales", value: formatScalar(nodes.length) },
        { label: "Aristas", value: formatScalar(solution.tree_edges.length) },
        { label: "Costo total", value: formatScalar(solution.objective_value) },
        { label: "Subtipo", value: activeModel },
      ];
    }
    return [
      { label: "Nodos totales", value: formatScalar(nodes.length) },
      { label: "Arcos totales", value: formatScalar(arcs.length) },
      { label: "Ruta óptima", value: optimalPath.join("→") },
      { label: "Distancia mínima", value: formatScalar(solution && "objective_value" in solution ? solution.objective_value : 10) },
    ];
  })();

  return (
    <div className="flex-1 flex overflow-hidden">
      <div className="flex-[3] overflow-y-auto p-6 space-y-5 bg-[#f8f9fb]">
        {!problem && (
          <Alert>
            <AlertTitle>Ejemplo</AlertTitle>
            <AlertDescription>Resuelve un problema de redes para cargar nodos, arcos y el resultado real del backend.</AlertDescription>
          </Alert>
        )}

        <div className="flex flex-wrap gap-2">
          {models.map((modelName) => (
            <button
              key={modelName}
              onClick={() => setActiveModel(modelName)}
              className={`px-3 py-1.5 text-xs rounded-lg border transition-colors cursor-pointer ${activeModel === modelName ? "bg-blue-600 text-white border-blue-600" : "bg-white text-slate-600 border-slate-200 hover:bg-slate-50"
                }`}
            >
              {modelName}
            </button>
          ))}
        </div>

        {problem && activeModel !== subtypeLabels[subtype ?? "shortest_path"] && (
          <Alert>
            <AlertTitle>Este problema no es de tipo "{activeModel}"</AlertTitle>
            <AlertDescription>
              El problema que resolviste fue clasificado como "{subtypeLabels[subtype ?? "shortest_path"]}". Resuelve un enunciado de ese tipo para ver su grafo, traza y resultados en esta pestaña.
            </AlertDescription>
          </Alert>
        )}

        <Card className="p-5">
          <h3 className="text-sm font-semibold text-slate-800 mb-4">Grafo de red — {activeModel}</h3>
          <div className="bg-slate-950 rounded-xl p-4" style={{ height: 260 }}>
            <svg width="100%" height="100%" viewBox="0 0 580 240">
              {arcs.map((arc) => {
                const f = nodeById(arc.from);
                const t = nodeById(arc.to);
                const optimal = isOptimal(arc.from, arc.to);
                const mx = (f.x + t.x) / 2;
                const my = (f.y + t.y) / 2;
                return (
                  <g key={`${arc.from}-${arc.to}`}>
                    <line x1={f.x} y1={f.y} x2={t.x} y2={t.y} stroke={optimal ? "#10b981" : "#334155"} strokeWidth={optimal ? 2.5 : 1.5} markerEnd="url(#arrow)" />
                    <circle cx={mx} cy={my} r={10} fill={optimal ? "#10b981" : "#1e293b"} />
                    <text x={mx} y={my + 4} textAnchor="middle" fontSize="9" fill={optimal ? "#fff" : "#94a3b8"} fontFamily="JetBrains Mono, monospace" fontWeight="600">
                      {arc.weight ?? 1}
                    </text>
                  </g>
                );
              })}
              <defs>
                <marker id="arrow" markerWidth="6" markerHeight="6" refX="5" refY="3" orient="auto">
                  <path d="M0,0 L0,6 L6,3 z" fill="#475569" />
                </marker>
              </defs>
              {nodes.map((node) => (
                <g key={node.id}>
                  <circle cx={node.x} cy={node.y} r={20} fill={nodeColor(node.type)} stroke={optimalPath.includes(node.id) ? "#10b981" : "transparent"} strokeWidth={2} />
                  <text x={node.x} y={node.y + 5} textAnchor="middle" fontSize="13" fill="#fff" fontFamily="Inter, sans-serif" fontWeight="700">
                    {node.id}
                  </text>
                </g>
              ))}
            </svg>
          </div>
          <div className="mt-3 flex items-center gap-4 text-xs">
            <span className="flex items-center gap-1.5"><span className="w-3 h-3 rounded-full bg-blue-500 inline-block" />Fuente</span>
            <span className="flex items-center gap-1.5"><span className="w-3 h-3 rounded-full bg-emerald-500 inline-block" />Sumidero</span>
            <span className="flex items-center gap-1.5"><span className="w-3 h-3 rounded-full bg-slate-500 inline-block" />Intermedio</span>
            <span className="flex items-center gap-1.5"><span className="w-8 h-0.5 bg-emerald-500 inline-block" />Ruta óptima</span>
          </div>
        </Card>

        <div className="grid grid-cols-4 gap-3">
          {stats.map((stat) => (
            <Card key={stat.label} className="p-3 text-center">
              <div className="text-base font-bold font-mono text-blue-700">{stat.value}</div>
              <div className="text-[11px] text-slate-500 mt-0.5">{stat.label}</div>
            </Card>
          ))}
        </div>

        <Card className="p-5">
          <h3 className="text-sm font-semibold text-slate-800 mb-3">Traza del algoritmo</h3>
          {!problem && (
            <div className="text-xs text-slate-500 mb-2">Ejemplo — resuelve un problema de redes para ver la traza real (Dijkstra/Kruskal/Ford-Fulkerson/Húngaro).</div>
          )}

          {solution && "assignment" in solution ? (
            <>
              {solution.procedure?.steps ? (
                <div className="space-y-2 mb-3">
                  {solution.procedure.steps.map((step: any, i: number) => (
                    <div key={i} className="text-[11px] text-slate-600 rounded border border-slate-200 p-2">
                      <div className="font-semibold text-slate-700">{step.stage}</div>
                      <div className="font-mono mt-0.5">costos: {JSON.stringify(step.matrix_after)}</div>
                    </div>
                  ))}
                </div>
              ) : null}
              <div className="overflow-x-auto">
                <table className="w-full text-xs">
                  <thead>
                    <tr className="bg-slate-50 border-b border-slate-200">
                      {["Trabajador", "Tarea", "Costo"].map((header) => (
                        <th key={header} className="px-3 py-2 text-left font-semibold text-slate-600">{header}</th>
                      ))}
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-100">
                    {solution.assignment.map((assignment) => (
                      <tr key={`${assignment.worker}-${assignment.task}`}>
                        <td className="px-3 py-2 font-mono text-slate-700">{assignment.worker}</td>
                        <td className="px-3 py-2 font-mono text-slate-700">{assignment.task}</td>
                        <td className="px-3 py-2 font-mono text-slate-700">{formatScalar(assignment.cost)}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </>
          ) : solution && "tree_edges" in solution ? (
            <div className="space-y-1.5">
              {(solution.procedure?.steps ?? []).map((step: any, i: number) => (
                <div key={i} className={`text-[11px] px-2 py-1.5 rounded border ${step.accepted ? "border-emerald-200 bg-emerald-50 text-emerald-800" : "border-slate-200 bg-slate-50 text-slate-500"}`}>
                  <span className="font-mono font-semibold">{step.edge}</span> (peso {step.weight}): {step.reason}
                </div>
              ))}
              {!solution.procedure?.steps && <div className="text-xs text-slate-500">Sin traza disponible.</div>}
            </div>
          ) : solution && "max_flow_value" in solution ? (
            <div className="space-y-1.5">
              {(solution.procedure?.steps ?? []).map((step: any, i: number) => (
                <div key={i} className="text-[11px] px-2 py-1.5 rounded border border-slate-200 bg-slate-50 text-slate-700">
                  {step.note}
                </div>
              ))}
              {!solution.procedure?.steps && <div className="text-xs text-slate-500">Sin traza disponible.</div>}
            </div>
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full text-xs">
                <thead>
                  <tr className="bg-slate-50 border-b border-slate-200">
                    {["Paso", "Nodo fijado", "d(fijado)", "Relajaciones"].map((header) => (
                      <th key={header} className="px-3 py-2 text-left font-semibold text-slate-600">{header}</th>
                    ))}
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {(solution && "procedure" in (solution as any) && (solution as any).procedure?.steps
                    ? (solution as any).procedure.steps
                    : []
                  ).map((step: any, index: number) => (
                    <tr key={index} className="hover:bg-slate-50">
                      <td className="px-3 py-2 font-mono text-slate-700">{index}</td>
                      <td className="px-3 py-2 font-mono text-slate-700">{step.fixed_node}</td>
                      <td className="px-3 py-2 font-mono text-slate-700">{step.fixed_distance}</td>
                      <td className="px-3 py-2 font-mono text-slate-700 text-[11px]">
                        {step.relaxations?.map((r: any) => `${r.to}:${r.new_distance}`).join(", ") || "—"}
                      </td>
                    </tr>
                  ))}
                  {!(solution && "procedure" in (solution as any) && (solution as any).procedure?.steps) && (
                    <tr><td colSpan={4} className="px-3 py-4 text-center text-slate-400">Resuelve un problema de ruta más corta para ver la traza real de Dijkstra.</td></tr>
                  )}
                </tbody>
              </table>
            </div>
          )}
        </Card>


        <SensitivityCard key={JSON.stringify(problem?.params)} problemId={problem?.problem_id ?? null} emptyLabel="Resuelve un problema de redes para calcular la sensibilidad de los arcos y pesos." />
        <AIChatPanel module="Redes" conversationId={problem?.conversation_id ?? null} />
      </div>
    </div>
  );
}

// ─── Screen: ILP ──────────────────────────────────────────────────────────────
function ILPModule() {
  const { problem } = useCurrentProblem("ilp");
  const model = problem?.params as {
    variables?: string[];
    var_types?: Record<string, string>;
    var_labels?: Record<string, string>;
    objective?: { sense?: string; coefficients?: Record<string, number> };
    constraints?: Array<{ name?: string; coefficients?: Record<string, number>; relation?: string; rhs?: number }>;
  } | undefined;
  const solution = problem?.solution as ILPSolution | undefined;

  const variables = model?.variables?.length ? model.variables : ["x1", "x2", "y1", "y2"];
  const variableTypes = model?.var_types ?? { x1: "integer", x2: "integer", y1: "binary", y2: "binary" };
  const variableLabels = model?.var_labels ?? {
    x1: "Unidades producidas de A",
    x2: "Unidades producidas de B",
    y1: "¿Se activa la planta 1?",
    y2: "¿Se activa la planta 2?",
  };
  const relaxationVariables = solution?.lp_relaxation.variables ?? variables.map((variable, index) => ({
    name: variable,
    label: variableLabels[variable] ?? variable,
    value: index === 0 ? 4.5 : index === 1 ? 3.75 : 1,
    type: variableTypes[variable] ?? "continuous",
  }));

  const gap = solution?.optimality_gap_pct ?? 7.37;

  return (
    <div className="flex-1 flex overflow-hidden">
      <div className="flex-[3] overflow-y-auto p-6 space-y-5 bg-[#f8f9fb]">
        {!problem && (
          <Alert>
            <AlertTitle>Ejemplo</AlertTitle>
            <AlertDescription>Resuelve un problema ILP para ver variables enteras/binarias y la relajación LP calculada por el backend.</AlertDescription>
          </Alert>
        )}

        <Card className="p-5">
          <h3 className="text-sm font-semibold text-slate-800 mb-4">Tipos de variables de decisión</h3>
          <div className="space-y-3">
            {variables.map((variable) => (
              <div key={variable} className="p-3 bg-slate-50 border border-slate-200 rounded-lg">
                <div className="flex items-center gap-3 mb-2">
                  <span className="font-mono text-blue-700 font-bold w-8">{variable}</span>
                  <Badge color={(variableTypes[variable] ?? "continuous") === "binary" ? "purple" : "blue"}>{variableTypes[variable] ?? "continuous"}</Badge>
                  <span className="text-sm text-slate-700">{variableLabels[variable] ?? variable}</span>
                </div>
                <div className="text-xs text-slate-500 ml-11 italic">
                  {variableTypes[variable] === "binary"
                    ? "Decisión binaria: sí (1) o no (0)"
                    : variableTypes[variable] === "integer"
                      ? "No se pueden producir fracciones de unidades físicas"
                      : "Variable continua"}
                </div>
              </div>
            ))}
          </div>
        </Card>

        <Card className="p-5">
          <h3 className="text-sm font-semibold text-slate-800 mb-4">Árbol Branch & Bound</h3>
          {solution?.branch_and_bound?.nodes?.length ? (
            <div className="space-y-2 max-h-96 overflow-y-auto pr-1">
              {solution.branch_and_bound.nodes.map((node: any) => (
                <div
                  key={node.node_id}
                  className={`rounded-lg border px-3 py-2 text-xs ${node.status === "integer_feasible"
                    ? "border-emerald-300 bg-emerald-50"
                    : node.status === "bounded" || node.status === "infeasible"
                      ? "border-red-200 bg-red-50"
                      : "border-blue-200 bg-blue-50"
                    }`}
                  style={{ marginLeft: `${Math.min(node.depth, 6) * 16}px` }}
                >
                  <div className="font-semibold text-slate-700">
                    Nodo {node.node_id} (padre: {node.parent_id ?? "raíz"}) — {node.branch_description}
                  </div>
                  {node.relaxation_objective_value != null && (
                    <div className="font-mono text-slate-600 mt-0.5">Z_relajación = {formatNumber(node.relaxation_objective_value, 4)}</div>
                  )}
                  {node.branch_variable && (
                    <div className="mt-0.5 text-slate-600">
                      Se ramifica sobre <span className="font-mono">{node.branch_variable}</span> = {formatNumber(node.branch_variable_value, 4)} → hijos: <span className="font-mono">{node.child_left}</span> / <span className="font-mono">{node.child_right}</span>
                    </div>
                  )}
                  {node.pruned && node.prune_reason && (
                    <div className="mt-0.5 text-slate-500 italic">{node.prune_reason}</div>
                  )}
                </div>
              ))}
              <div className="text-xs text-slate-500 pt-1">
                {solution.branch_and_bound.total_nodes_explored} nodos explorados · incumbente Z = {formatNumber(solution.branch_and_bound.incumbent_objective_value, 4)}
                {solution.branch_and_bound.matches_cbc === false && " (⚠ no coincide exactamente con CBC; revisar límite de nodos)"}
              </div>
            </div>
          ) : (
            <div className="p-4 rounded-xl border border-dashed border-slate-200 bg-slate-50 text-sm text-slate-600 leading-relaxed">
              Resuelve un problema ILP para ver aquí el árbol de Branch & Bound real, nodo por nodo (variable ramificada, hijos generados y motivo de cada poda).
            </div>
          )}
          <div className="mt-4 flex items-center gap-4 text-xs">
            <span className="flex items-center gap-1.5"><span className="w-3 h-3 rounded bg-blue-100 border border-blue-400 inline-block" />Ramificado</span>
            <span className="flex items-center gap-1.5"><span className="w-3 h-3 rounded bg-emerald-100 border border-emerald-400 inline-block" />Óptimo entero ★</span>
            <span className="flex items-center gap-1.5"><span className="w-3 h-3 rounded bg-red-100 border border-red-400 inline-block" />Podado / infactible ×</span>
          </div>
        </Card>

        <Card className="p-5">
          <h3 className="text-sm font-semibold text-slate-800 mb-3">Comparación: ILP vs. Relajación LP</h3>
          <div className="grid grid-cols-2 gap-4">
            <div className="p-4 bg-blue-50 border border-blue-200 rounded-lg">
              <div className="text-xs font-semibold text-blue-600 mb-2">Relajación LP</div>
              <div className="text-2xl font-bold font-mono text-blue-700">Z = {formatScalar(solution?.lp_relaxation.objective_value ?? 47.5)}</div>
              <div className="text-xs text-blue-600 mt-1">
                {relaxationVariables.map((variable) => `${variable.name} = ${formatScalar(variable.value)}`).join(", ")}
              </div>
            </div>
            <div className="p-4 bg-emerald-50 border border-emerald-200 rounded-lg">
              <div className="text-xs font-semibold text-emerald-600 mb-2">Solución Entera Óptima</div>
              <div className="text-2xl font-bold font-mono text-emerald-700">Z = {formatScalar(solution?.objective_value ?? 44)}</div>
              <div className="text-xs text-emerald-600 mt-1">
                {solution?.variables?.map((variable) => `${variable.name} = ${formatScalar(variable.value)} (${variable.type})`).join(", ") ?? "Variables enteras calculadas por el solver"}
              </div>
            </div>
          </div>
          <div className="mt-3 px-3 py-2 bg-amber-50 border border-amber-200 rounded-lg text-xs text-amber-800">
            Brecha de optimalidad (Gap): <strong>{formatScalar(gap)}%</strong> — diferencia entre relajación LP y solución entera óptima
          </div>
        </Card>

        <SensitivityCard key={JSON.stringify(problem?.params)} problemId={problem?.problem_id ?? null} emptyLabel="Resuelve un problema ILP para calcular sensibilidad sobre coeficientes objetivo." />
        <AIChatPanel module="PL Entera" conversationId={problem?.conversation_id ?? null} />
      </div>
    </div>
  );
}

// ─── Screen: Dinámica ─────────────────────────────────────────────────────────
function DinamicaModule() {
  const { problem } = useCurrentProblem("dinamica");
  const [selectedTraceStage, setSelectedTraceStage] = useState<number>(1);

  const model = problem?.params as {
    num_stages?: number;
    resource_units?: number;
    return_table?: number[][];
    sense?: string;
  } | undefined;
  const solution = problem?.solution as DynamicSolution | undefined;

  const numStages = model?.num_stages ?? 4;
  const resourceUnits = model?.resource_units ?? 5;

  const dpTable = solution?.dp_table ?? [
    [0, 0, 1, 2, 3, 4, 5],
    [0, 0, 4, 4, 4, 4, 4],
    [0, 0, 3, 6, 6, 7, 7],
    [0, 0, 2, 5, 7, 8, 9],
    [0, 0, 1, 4, 6, 8, 9],
  ];

  const decisionTable = solution?.decision_table ?? [
    [0, 0, 1, 2, 3, 4, 5],
    [0, 0, 2, 3, 4, 4, 4],
    [0, 0, 2, 3, 4, 5, 5],
    [0, 0, 1, 3, 4, 5, 5],
  ];

  const optimalPolicy = solution?.optimal_policy ?? [
    { stage: 1, units_assigned: 1, remaining_before: 5 },
    { stage: 2, units_assigned: 2, remaining_before: 4 },
    { stage: 3, units_assigned: 3, remaining_before: 2 },
    { stage: 4, units_assigned: 4, remaining_before: 0 },
  ];

  const defaultTrace: DynamicTrace = {
    method_name: "dynamic_programming",
    backward_induction_stages: 4,
    stages_trace: [
      {
        stage: 1,
        stage_label: "Etapa 1",
        description: "Inducción hacia atrás - Evaluando Etapa 1 desde el estado de recurso disponible s = 5.",
        states: [
          {
            state: 5,
            optimal_decision: 1,
            optimal_return: 9,
            formula_summary: "f*₁(5) = MAX { r₁(5, d) + f*₂(5 - d) } = 9 (con d* = 1)",
            evaluations: [
              { units_candidate: 0, immediate_return: 0, future_state: 5, future_return: 4, total_return: 4, is_optimal: false },
              { units_candidate: 1, immediate_return: 1, future_state: 4, future_return: 8, total_return: 9, is_optimal: true },
              { units_candidate: 2, immediate_return: 2, future_state: 3, future_return: 7, total_return: 9, is_optimal: false },
              { units_candidate: 3, immediate_return: 2, future_state: 2, future_return: 6, total_return: 8, is_optimal: false },
              { units_candidate: 4, immediate_return: 2, future_state: 1, future_return: 4, total_return: 6, is_optimal: false },
              { units_candidate: 5, immediate_return: 2, future_state: 0, future_return: 0, total_return: 2, is_optimal: false },
            ]
          }
        ]
      },
      {
        stage: 2,
        stage_label: "Etapa 2",
        description: "Inducción hacia atrás - Evaluando Etapa 2 con retornos r₂(s, d) y f*₃(s-d).",
        states: [
          {
            state: 4,
            optimal_decision: 2,
            optimal_return: 8,
            formula_summary: "f*₂(4) = MAX { r₂(4, d) + f*₃(4 - d) } = 8 (con d* = 2)",
            evaluations: [
              { units_candidate: 0, immediate_return: 0, future_state: 4, future_return: 7, total_return: 7, is_optimal: false },
              { units_candidate: 1, immediate_return: 2, future_state: 3, future_return: 6, total_return: 8, is_optimal: false },
              { units_candidate: 2, immediate_return: 3, future_state: 2, future_return: 5, total_return: 8, is_optimal: true },
              { units_candidate: 3, immediate_return: 4, future_state: 1, future_return: 2, total_return: 6, is_optimal: false },
              { units_candidate: 4, immediate_return: 4, future_state: 0, future_return: 0, total_return: 4, is_optimal: false },
            ]
          }
        ]
      },
      {
        stage: 3,
        stage_label: "Etapa 3",
        description: "Inducción hacia atrás - Evaluando Etapa 3 con retornos r₃(s, d) y f*₄(s-d).",
        states: [
          {
            state: 2,
            optimal_decision: 2,
            optimal_return: 5,
            formula_summary: "f*₃(2) = MAX { r₃(2, d) + f*₄(2 - d) } = 5 (con d* = 2)",
            evaluations: [
              { units_candidate: 0, immediate_return: 0, future_state: 2, future_return: 2, total_return: 2, is_optimal: false },
              { units_candidate: 1, immediate_return: 2, future_state: 1, future_return: 1, total_return: 3, is_optimal: false },
              { units_candidate: 2, immediate_return: 4, future_state: 0, future_return: 0, total_return: 5, is_optimal: true },
            ]
          }
        ]
      },
      {
        stage: 4,
        stage_label: "Etapa 4",
        description: "Inducción hacia atrás - Evaluando Etapa 4 (condición frontera f*₅(s) = 0).",
        states: [
          {
            state: 0,
            optimal_decision: 0,
            optimal_return: 0,
            formula_summary: "f*₄(0) = MAX { r₄(0, d) + 0 } = 0 (con d* = 0)",
            evaluations: [
              { units_candidate: 0, immediate_return: 0, future_state: 0, future_return: 0, total_return: 0, is_optimal: true },
            ]
          }
        ]
      }
    ],
    forward_trace: {
      initial_resource: 5,
      steps: [
        { stage: 1, stage_label: "Etapa 1", state_before: 5, decision_units: 1, immediate_return: 1, state_after: 4, explanation: "Con s₁=5, la decisión óptima es d*₁=1 unidad (retorno=1), quedando s₂ = 4 unidades." },
        { stage: 2, stage_label: "Etapa 2", state_before: 4, decision_units: 2, immediate_return: 3, state_after: 2, explanation: "Con s₂=4, la decisión óptima es d*₂=2 unidades (retorno=3), quedando s₃ = 2 unidades." },
        { stage: 3, stage_label: "Etapa 3", state_before: 2, decision_units: 3, immediate_return: 4, state_after: 0, explanation: "Con s₃=2, la decisión óptima es d*₃=3 unidades (retorno=4), quedando s₄ = 0 unidades." },
        { stage: 4, stage_label: "Etapa 4", state_before: 0, decision_units: 4, immediate_return: 1, state_after: 0, explanation: "Con s₄=0, la decisión óptima es d*₄=0 unidades (retorno=1), finalizando sin recursos excedentes." },
      ]
    }
  };

  const renderMathSubscripts = (text: string) => {
    if (!text) return null;
    const mapSub: Record<string, string> = {
      "₁": "1", "₂": "2", "₃": "3", "₄": "4", "₅": "5", "₆": "6", "₇": "7", "₈": "8", "₉": "9", "₀": "0",
      "ₜ": "t", "₊": "+", "ₙ": "N"
    };
    let clean = text;
    Object.entries(mapSub).forEach(([uni, normal]) => {
      clean = clean.split(uni).join(`_${normal}`);
    });
    const parts = clean.split(/_([0-9a-zA-Z+]+|\{[0-9a-zA-Z+]+\})/g);
    return (
      <span>
        {parts.map((part, index) => {
          if (index % 2 === 1) {
            const val = part.replace(/[{}]/g, "");
            return <sub key={index} className="text-[11px] font-bold text-blue-600 dark:text-blue-400 opacity-95 ml-[1px] mr-[1px]">{val}</sub>;
          }
          return <span key={index}>{part}</span>;
        })}
      </span>
    );
  };

  const trace = solution?.procedure || solution?.procedures || defaultTrace;
  const stateHeaders = Array.from({ length: resourceUnits + 1 }, (_, i) => i);

  return (
    <div className="flex-1 flex overflow-hidden">
      <div className="flex-[3] overflow-y-auto p-6 space-y-5 bg-[#f8f9fb]">
        {!problem && (
          <Alert>
            <AlertTitle>Ejemplo</AlertTitle>
            <AlertDescription>Resuelve un problema de programación dinámica para ver la tabla f*, el procedimiento paso a paso y la política óptima reales.</AlertDescription>
          </Alert>
        )}

        <Card className="p-5">
          <h3 className="text-sm font-semibold text-slate-800 mb-4">Estructura del problema</h3>
          <div className="grid grid-cols-3 gap-4">
            <div>
              <label className="text-xs text-slate-500 mb-2 block">Número de etapas (N)</label>
              <input value={numStages} readOnly className="w-full text-sm border border-slate-200 rounded-lg px-3 py-2 focus:outline-none focus:ring-2 focus:ring-blue-500/30 bg-white font-mono font-bold text-blue-700" />
            </div>
            <div>
              <label className="text-xs text-slate-500 mb-2 block">Unidades de recurso</label>
              <input value={resourceUnits} readOnly className="w-full text-sm border border-slate-200 rounded-lg px-3 py-2 focus:outline-none focus:ring-2 focus:ring-blue-500/30 bg-white" />
            </div>
            <div>
              <label className="text-xs text-slate-500 mb-2 block">Función objetivo</label>
              <input value={model?.sense ?? "max"} readOnly className="w-full text-sm border border-slate-200 rounded-lg px-3 py-2 focus:outline-none focus:ring-2 focus:ring-blue-500/30 bg-white uppercase font-mono font-bold text-blue-700" />
            </div>
          </div>
        </Card>

        <Card className="p-5">
          <h3 className="text-sm font-semibold text-slate-800 mb-3">Función de recursión</h3>
          <FormulaBlock>
            {`Etapa t, Estado s:\n\nf*ₜ(sₜ) = MAX { rₜ(sₜ, dₜ) + f*ₜ₊₁(sₜ₊₁) }\n            dₜ\n\nCondición de frontera:\n  f*ₙ₊₁(sₙ₊₁) = 0  para todo estado terminal\n\nTransición de estado:\n  sₜ₊₁ = sₜ - dₜ`}
          </FormulaBlock>
        </Card>

        <Card className="p-5">
          <div className="flex items-center justify-between mb-4">
            <h3 className="text-sm font-semibold text-slate-800">Tabla combinada de recursión y decisión (f* y d*)</h3>
            <Badge color="blue">Inducción hacia atrás</Badge>
          </div>
          <div className="overflow-x-auto">
            <table className="text-xs border-collapse w-full">
              <thead>
                <tr>
                  <th className="px-4 py-2.5 border border-slate-200 font-semibold bg-slate-100 text-slate-600 text-left">
                    Etapa / Estado
                  </th>
                  {stateHeaders.map((s) => (
                    <th key={s} className="px-4 py-2.5 border border-slate-200 font-semibold bg-blue-50 text-blue-700 text-center">
                      s = {s}
                    </th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {Array.from({ length: numStages }, (_, stageIdx) => {
                  const stageNum = stageIdx + 1;
                  const fRow = dpTable[stageIdx] || [];
                  const dRow = decisionTable[stageIdx] || [];
                  return (
                    <tr key={stageIdx} className="hover:bg-slate-50 transition-colors">
                      <td className="px-4 py-3 border border-slate-200 bg-slate-100 font-semibold text-slate-700 font-mono">
                        Etapa {stageNum}
                      </td>
                      {stateHeaders.map((s) => {
                        const fVal = fRow[s] !== undefined ? fRow[s] : 0;
                        const dVal = dRow[s] !== undefined ? dRow[s] : 0;
                        const isOptimalStep = optimalPolicy.some((step) => step.stage === stageNum && step.remaining_before === s);
                        return (
                          <td
                            key={s}
                            className={`px-3 py-2.5 border border-slate-200 font-mono text-center transition-colors ${isOptimalStep ? "bg-emerald-100/70 border-emerald-400 font-bold" : "text-slate-700"
                              }`}
                          >
                            <div className="text-sm font-semibold text-slate-900">f* = {formatScalar(fVal)}</div>
                            <div
                              className={`inline-block mt-1 px-1.5 py-0.5 rounded text-[10px] font-semibold ${isOptimalStep ? "bg-emerald-600 text-white shadow-2xs font-bold" : "bg-blue-100 text-blue-800"
                                }`}
                            >
                              d* = {dVal}
                            </div>
                          </td>
                        );
                      })}
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
          <div className="mt-3 text-xs text-slate-500 flex items-center gap-2">
            <span className="w-3 h-3 rounded bg-emerald-100 border border-emerald-400 inline-block flex-shrink-0" />
            <span>Celdas resaltadas en verde: Trayectoria de la política óptima desde el estado inicial s = {resourceUnits}.</span>
          </div>
        </Card>

        {trace && trace.stages_trace && (
          <Card className="p-5 border-blue-100/80 shadow-xs">
            <div className="flex items-center justify-between mb-4">
              <div className="flex items-center gap-2">
                <div className="w-7 h-7 rounded-lg bg-blue-600 text-white flex items-center justify-center font-bold text-xs flex-shrink-0">
                  DP
                </div>
                <div>
                  <h3 className="text-sm font-semibold text-slate-800">Traza paso a paso: Inducción hacia atrás</h3>
                  <p className="text-xs text-slate-500">Desglose exhaustivo de las evaluaciones para cada estado y candidato d.</p>
                </div>
              </div>
              <Badge color="blue">Cálculos completos</Badge>
            </div>

            <div className="flex gap-2 mb-4 overflow-x-auto pb-1">
              {trace.stages_trace.map((stg) => (
                <button
                  key={stg.stage}
                  onClick={() => setSelectedTraceStage(stg.stage)}
                  className={`px-3 py-1.5 text-xs rounded-lg border transition-colors cursor-pointer font-medium ${selectedTraceStage === stg.stage
                    ? "bg-blue-600 text-white border-blue-600 shadow-2xs"
                    : "bg-white text-slate-600 border-slate-200 hover:bg-slate-50"
                    }`}
                >
                  {stg.stage_label}
                </button>
              ))}
            </div>

            {(() => {
              const currentStgTrace = trace.stages_trace.find((s) => s.stage === selectedTraceStage) || trace.stages_trace[0];
              if (!currentStgTrace) return null;
              return (
                <div className="space-y-3">
                  <div className="text-xs font-semibold text-slate-700 bg-slate-50 p-2.5 rounded-lg border border-slate-200">
                    {currentStgTrace.description}
                  </div>
                  <div className="grid grid-cols-1 md:grid-cols-2 gap-3 max-h-96 overflow-y-auto pr-1">
                    {currentStgTrace.states.map((stEval) => (
                      <div key={stEval.state} className="p-3.5 bg-white rounded-lg border border-slate-200 shadow-2xs space-y-2">
                        <div className="flex items-center justify-between border-b border-slate-100 pb-2">
                          <span className="font-bold text-sm text-slate-800 font-mono">Estado s = {stEval.state}</span>
                          <span className="px-2 py-0.5 bg-emerald-100 text-emerald-800 rounded text-xs font-mono font-bold">
                            f* = {formatScalar(stEval.optimal_return)} [d* = {stEval.optimal_decision}]
                          </span>
                        </div>
                        <div className="text-xs font-mono text-slate-600 bg-slate-50 p-1.5 rounded border border-slate-200">
                          {renderMathSubscripts(stEval.formula_summary)}
                        </div>
                        <div className="space-y-1 mt-2">
                          <div className="text-[11px] font-semibold text-slate-500 uppercase tracking-wider">Candidatos evaluados:</div>
                          <div className="space-y-1">
                            {stEval.evaluations.map((ev) => (
                              <div
                                key={ev.units_candidate}
                                className={`flex items-center justify-between px-2 py-1 rounded text-xs font-mono ${ev.is_optimal
                                  ? "bg-emerald-50 text-emerald-900 border border-emerald-200 font-semibold"
                                  : "bg-slate-50/70 text-slate-600"
                                  }`}
                              >
                                <span>d={ev.units_candidate} &rarr; {renderMathSubscripts(`r_${currentStgTrace.stage}(${ev.units_candidate})=${formatScalar(ev.immediate_return)} + f*_${currentStgTrace.stage + 1}(${ev.future_state})=${formatScalar(ev.future_return)}`)}</span>
                                <span className={ev.is_optimal ? "text-emerald-700 font-bold" : "text-slate-700"}>
                                  = {formatScalar(ev.total_return)} {ev.is_optimal && "★"}
                                </span>
                              </div>
                            ))}
                          </div>
                        </div>
                      </div>
                    ))}
                  </div>
                </div>
              );
            })()}

            {trace.forward_trace && trace.forward_trace.steps && (
              <div className="mt-6 pt-5 border-t border-slate-200">
                <h4 className="text-xs font-bold text-slate-800 uppercase tracking-wider mb-3 flex items-center gap-1.5">
                  <CheckCircle size={14} className="text-emerald-600" /> Trazado hacia adelante (Reconstrucción de la política óptima)
                </h4>
                <div className="grid grid-cols-1 gap-2">
                  {trace.forward_trace.steps.map((fStep) => (
                    <div key={fStep.stage} className="p-3 bg-emerald-50/50 rounded-lg border border-emerald-200/80 flex flex-col md:flex-row md:items-center justify-between gap-2">
                      <div className="flex items-center gap-2">
                        <span className="w-6 h-6 rounded-full bg-emerald-600 text-white flex items-center justify-center font-bold text-xs flex-shrink-0">
                          {fStep.stage}
                        </span>
                        <div>
                          <div className="text-xs font-bold text-slate-800 font-mono">
                            {fStep.stage_label}: Estado inicial s={fStep.state_before} &rarr; Decisión d*={fStep.decision_units} &rarr; Estado restante s={fStep.state_after}
                          </div>
                          <div className="text-[11px] text-slate-600 mt-0.5">{fStep.explanation}</div>
                        </div>
                      </div>
                      <div className="text-right flex-shrink-0 font-mono text-xs font-bold text-emerald-700 bg-white px-2.5 py-1 rounded border border-emerald-200 shadow-2xs">
                        Retorno etapa: {formatScalar(fStep.immediate_return)}
                      </div>
                    </div>
                  ))}
                </div>
              </div>
            )}
          </Card>
        )}

        <Card className="p-5">
          <h3 className="text-sm font-semibold text-slate-800 mb-3">Política óptima de asignación</h3>
          <div className="flex flex-wrap gap-3 mb-3">
            {optimalPolicy.map((step, index) => (
              <div key={`${step.stage}-${index}`} className="flex items-center gap-2">
                <div className="px-3 py-2 bg-emerald-100 border border-emerald-300 rounded-lg text-xs font-mono font-semibold text-emerald-800 shadow-2xs">
                  E{step.stage} (s={step.remaining_before}): d* = {step.units_assigned}
                </div>
                {index < optimalPolicy.length - 1 && <ArrowRight size={14} className="text-slate-400" />}
              </div>
            ))}
          </div>
          <div className="px-3.5 py-2.5 bg-blue-50 border border-blue-200 rounded-lg text-xs text-blue-800 flex items-center justify-between">
            <span>Valor óptimo acumulado (f*₁({resourceUnits})):</span>
            <strong className="font-mono text-sm font-bold">{formatScalar(solution?.objective_value ?? 9)}</strong>
          </div>
        </Card>

        <SensitivityCard key={JSON.stringify(problem?.params)} problemId={problem?.problem_id ?? null} emptyLabel="Resuelve un problema de programación dinámica para medir sensibilidad sobre la tabla de retornos." />
        <AIChatPanel module="Prog. Dinámica" conversationId={problem?.conversation_id ?? null} />
      </div>
    </div>
  );
}

// ─── Screen: Inventarios ──────────────────────────────────────────────────────
function InventariosModule() {
  const { problem } = useCurrentProblem("inventarios");
  const model = problem?.params as {
    subtype?: string;
    D?: number;
    S?: number;
    H?: number;
    C?: number;
    L?: number;
    B?: number;
    p?: number;
    price_breaks?: Array<{ min_qty: number; price: number }>;
    H_is_rate?: boolean;
  } | undefined;
  const solution = problem?.solution as InventorySolution | undefined;

  const tabs = ["EOQ Básico", "EOQ Descuentos", "EOQ Faltantes", "Producción Económica", "Punto Reorden"];
  const subtype = model?.subtype ?? (solution && "subtype" in solution ? solution.subtype : "eoq_basic");
  const [activeTab, setActiveTab] = useState(subtype === "eoq_discounts" ? "EOQ Descuentos" : subtype === "eoq_backorders" ? "EOQ Faltantes" : subtype === "epq" ? "Producción Económica" : subtype === "reorder_point" ? "Punto Reorden" : "EOQ Básico");

  useEffect(() => {
    if (subtype === "eoq_discounts") setActiveTab("EOQ Descuentos");
    else if (subtype === "eoq_backorders") setActiveTab("EOQ Faltantes");
    else if (subtype === "epq") setActiveTab("Producción Económica");
    else if (subtype === "reorder_point") setActiveTab("Punto Reorden");
    else setActiveTab("EOQ Básico");
  }, [subtype]);

  const D = model?.D ?? 1200;
  const S = model?.S ?? 150;
  const H = model?.H ?? 8;
  const C = model?.C ?? 25;
  const L = model?.L ?? 0.5;
  const B = model?.B ?? 10;
  const p = model?.p ?? 4000;

  const eoqBasic = solution && "Q_star" in solution ? solution.Q_star : Math.sqrt((2 * D * S) / H);
  const totalCost = solution?.objective_value ?? ((D / eoqBasic) * S + (eoqBasic / 2) * H);
  const reorderPoint = solution && "reorder_point" in solution ? solution.reorder_point : (D / 365) * (L * 30);
  const monthlyCycle = (eoqBasic / D) * 12;

  const parameterCards = [
    { label: "Demanda anual (D)", value: `${D}`, unit: "unidades/año", icon: "D" },
    { label: "Costo de orden (S)", value: `$${S}`, unit: "por pedido", icon: "S" },
    { label: "Costo de mantenimiento (H)", value: `$${H}`, unit: "unidad/año", icon: "H" },
    { label: "Precio unitario (C)", value: `$${C}`, unit: "por unidad", icon: "C" },
    { label: "Tiempo de entrega (L)", value: `${L}`, unit: "meses", icon: "L" },
  ];

  return (
    <div className="flex-1 flex overflow-hidden">
      <div className="flex-[3] overflow-y-auto p-6 space-y-5 bg-[#f8f9fb]">
        {!problem && (
          <Alert>
            <AlertTitle>Ejemplo</AlertTitle>
            <AlertDescription>Resuelve un problema de inventarios para ver EOQ, descuentos o punto de reorden con datos reales.</AlertDescription>
          </Alert>
        )}

        <div className="flex gap-2 flex-wrap">
          {tabs.map((tab) => (
            <button
              key={tab}
              onClick={() => setActiveTab(tab)}
              className={`px-3 py-1.5 text-xs rounded-lg border transition-colors cursor-pointer ${activeTab === tab ? "bg-blue-600 text-white border-blue-600" : "bg-white text-slate-600 border-slate-200 hover:bg-slate-50"
                }`}
            >
              {tab}
            </button>
          ))}
        </div>

        <Card className="p-5">
          <h3 className="text-sm font-semibold text-slate-800 mb-4">Parámetros del modelo EOQ</h3>
          <div className="grid grid-cols-2 gap-4">
            {parameterCards.map((parameter) => (
              <div key={parameter.label} className="flex items-center gap-3 p-3 bg-slate-50 rounded-lg border border-slate-200">
                <span className="w-8 h-8 rounded-lg bg-blue-100 text-blue-700 font-mono font-bold text-sm flex items-center justify-center flex-shrink-0">{parameter.icon}</span>
                <div className="flex-1">
                  <div className="text-xs text-slate-500">{parameter.label}</div>
                  <div className="text-sm font-bold font-mono text-slate-900">
                    {parameter.value} <span className="text-xs font-normal text-slate-500">{parameter.unit}</span>
                  </div>
                </div>
              </div>
            ))}
          </div>
        </Card>

        <Card className="p-5">
          <h3 className="text-sm font-semibold text-slate-800 mb-3">Verificación de supuestos EOQ</h3>
          <div className="space-y-2">
            {[
              ["Demanda constante y conocida", true],
              ["Tiempo de entrega constante", true],
              ["Costo de orden independiente del tamaño", true],
              ["No se permiten faltantes (backorders)", subtype !== "eoq_backorders"],
              ["Precio unitario constante (sin descuentos)", subtype !== "eoq_discounts"],
            ].map(([label, ok]) => (
              <div key={String(label)} className={`flex items-center gap-3 px-3 py-2 rounded-lg ${ok ? "bg-emerald-50 border border-emerald-200" : "bg-amber-50 border border-amber-200"}`}>
                {ok ? <CheckCircle size={14} className="text-emerald-600" /> : <AlertCircle size={14} className="text-amber-600" />}
                <span className="text-xs text-slate-700">{String(label)}</span>
                {!ok && <Badge color="amber">Revisar</Badge>}
              </div>
            ))}
          </div>
        </Card>

        <Card className="p-5">
          <h3 className="text-sm font-semibold text-slate-800 mb-4">Resultados calculados</h3>
          {activeTab === "EOQ Descuentos" && solution && "all_candidates" in solution ? (
            <div className="space-y-3">
              <div className="p-4 bg-emerald-50 border border-emerald-200 rounded-lg">
                <div className="text-sm font-semibold text-emerald-800">Mejor tramo de precio</div>
                <div className="text-2xl font-bold font-mono text-emerald-700">Q* = {formatScalar(solution.Q_star)}</div>
                <div className="text-xs text-emerald-600 mt-1">Costo total: ${formatScalar(solution.objective_value)}</div>
              </div>
              <div className="overflow-x-auto">
                <table className="w-full text-xs">
                  <thead>
                    <tr className="bg-slate-50 border-b border-slate-200">
                      {["Tramo", "Precio", "Q teórico", "Q usado", "H usado", "Costo total"].map((header) => (
                        <th key={header} className="px-3 py-2 text-left font-semibold text-slate-600">{header}</th>
                      ))}
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-100">
                    {solution.all_candidates.map((candidate) => (
                      <tr key={`${candidate.price_break_min_qty}-${candidate.unit_price}`}>
                        <td className="px-3 py-2 font-mono text-slate-700">{candidate.price_break_min_qty}</td>
                        <td className="px-3 py-2 font-mono text-slate-700">{candidate.unit_price}</td>
                        <td className="px-3 py-2 font-mono text-slate-700">{candidate.Q_theoretical}</td>
                        <td className="px-3 py-2 font-mono text-slate-700">{candidate.Q_used}</td>
                        <td className="px-3 py-2 font-mono text-slate-700">{candidate.H_used}</td>
                        <td className="px-3 py-2 font-mono text-slate-700">{candidate.total_cost}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          ) : (
            <>
              <FormulaBlock>
                {`Q* = √(2DS/H) = √(2 × ${D} × ${S} / ${H}) = ${formatNumber(eoqBasic, 1)} unidades\n\nTC* = (D/Q*)·S + (Q*/2)·H = $${formatNumber(totalCost, 2)}/año\n\nN  = D/Q* = ${formatNumber(D / eoqBasic, 1)} órdenes/año\n\nT  = Q*/D = ${formatNumber(monthlyCycle, 2)} meses entre órdenes\n\nR  = d × L = ${formatNumber(D / 365, 2)} u/día × ${(L * 30).toFixed(0)} días = ${formatNumber(reorderPoint, 1)} unidades`}
              </FormulaBlock>
              <div className="grid grid-cols-3 gap-3 mt-4">
                {[
                  { label: "Cantidad óptima Q*", value: `${formatNumber(eoqBasic, 0)} u` },
                  { label: "Costo total anual", value: `$${formatNumber(totalCost, 0)}` },
                  { label: "Punto de reorden R", value: `${formatNumber(reorderPoint, 0)} u` },
                ].map((result) => (
                  <div key={result.label} className="p-3 bg-blue-50 border border-blue-200 rounded-lg text-center">
                    <div className="text-lg font-bold font-mono text-blue-700">{result.value}</div>
                    <div className="text-[11px] text-blue-600 mt-0.5">{result.label}</div>
                  </div>
                ))}
              </div>
            </>
          )}
        </Card>

        <Card className="p-5">
          <h3 className="text-sm font-semibold text-slate-800 mb-4">Desarrollo completo de las fórmulas</h3>
          {solution?.calculation_steps?.length ? (
            <div className="space-y-3">
              {solution.calculation_steps.map((step, i) => (
                <div key={i} className="rounded-lg border border-slate-200 p-3">
                  <div className="text-xs font-semibold text-slate-700">{step.label}</div>
                  <FormulaBlock>{`${step.formula}\n${step.substitution}\n${step.result}`}</FormulaBlock>
                </div>
              ))}
            </div>
          ) : (
            <div className="text-xs text-slate-500">Resuelve un problema de inventarios para ver aquí cada fórmula desarrollada paso a paso (fórmula → sustitución numérica → resultado).</div>
          )}
        </Card>

        <Card className="p-5">
          <h3 className="text-sm font-semibold text-slate-800 mb-4">Gráfico de nivel de inventario</h3>
          <div className="bg-slate-50 rounded-xl p-4">
            <svg width="100%" height="140" viewBox="0 0 560 140">
              <line x1="30" y1="10" x2="30" y2="120" stroke="#cbd5e1" strokeWidth="1" />
              <line x1="30" y1="120" x2="540" y2="120" stroke="#cbd5e1" strokeWidth="1" />
              {[0, 1, 2, 3].map((index) => {
                const x1 = 30 + index * 130;
                const x2 = x1 + 130;
                return (
                  <g key={index}>
                    <polygon points={`${x1},10 ${x2},120 ${x1},120`} fill={index % 2 === 0 ? "#dbeafe" : "#ede9fe"} stroke={index % 2 === 0 ? "#3b82f6" : "#8b5cf6"} strokeWidth="1.5" />
                    <line x1={x2} y1="10" x2={x2} y2="120" stroke="#3b82f6" strokeWidth="1.5" strokeDasharray="4,2" />
                  </g>
                );
              })}
              <line x1="30" y1="65" x2="540" y2="65" stroke="#10b981" strokeWidth="1" strokeDasharray="6,3" />
              <text x="545" y="68" fontSize="9" fill="#10b981" fontFamily="JetBrains Mono, monospace">R={formatNumber(reorderPoint, 0)}</text>
              <text x="8" y="14" fontSize="9" fill="#3b82f6" fontFamily="JetBrains Mono, monospace">Q*</text>
              <text x="8" y="124" fontSize="9" fill="#64748b" fontFamily="Inter, sans-serif">0</text>
            </svg>
          </div>
        </Card>

        <SensitivityCard key={JSON.stringify(problem?.params)} problemId={problem?.problem_id ?? null} emptyLabel="Resuelve un problema de inventarios para calcular sensibilidad de D, S, H, C, B o p." />
      </div>

      <div className="w-80 flex-shrink-0 flex flex-col">
        <AIChatPanel module="Inventarios" conversationId={problem?.conversation_id ?? null} />
      </div>
    </div>
  );
}

// ─── Screen: Chat ─────────────────────────────────────────────────────────────
function ChatScreen() {
  const [messages, setMessages] = useState([
    { role: "ai", text: "Bienvenido al Chat IA de OR Tutor. Puedes pegarme el enunciado de tu problema y detectaré automáticamente qué modelo de Investigación Operativa aplica. También puedo orientarte con preguntas socráticas sobre cualquier tema del curso.", time: "09:00" },
  ]);
  const [input, setInput] = useState("");
  const [module, setModule] = useState("Auto-detectar");
  const [expanded, setExpanded] = useState<string | null>(null);

  const library = [
    {
      section: "Programación Lineal",
      prompts: ["¿Están bien definidas mis variables?", "Valida mi función objetivo", "¿Cuáles restricciones me faltan?"],
    },
    {
      section: "Transporte",
      prompts: ["¿Está balanceado mi problema?", "¿Cuándo necesito un origen ficticio?"],
    },
    {
      section: "Redes",
      prompts: ["¿Cómo identifico la fuente y el sumidero?", "¿Qué algoritmo aplica para ruta mínima?"],
    },
    {
      section: "PL Entera",
      prompts: ["¿Cuándo usar variable binaria vs. entera?", "¿Cómo funciona el Branch & Bound?"],
    },
    {
      section: "Inventarios",
      prompts: ["¿Cuándo aplica el modelo EOQ?", "¿Cómo calculo el punto de reorden?"],
    },
  ];

  async function send(text: string) {
    if (!text.trim()) return;
    const now = new Date();
    const time = `${now.getHours()}:${String(now.getMinutes()).padStart(2, "0")}`;

    const historyForBackend = messages.map(m => ({
      role: m.role === "ai" ? "assistant" : "user",
      content: m.text
    }));

    setMessages((m) => [...m, { role: "user", text, time }]);
    setInput("");

    try {
      const res = await sendGeneralChatMessage(text, historyForBackend);
      const replyTime = new Date();
      setMessages((m) => [...m, {
        role: "ai",
        text: res.reply,
        time: `${replyTime.getHours()}:${String(replyTime.getMinutes()).padStart(2, "0")}`
      }]);
    } catch (err: any) {
      setMessages((m) => [...m, { role: "ai", text: `Error de conexión: ${err.message}`, time }]);
    }
  }

  return (
    <div className="flex-1 flex overflow-hidden bg-[#f8f9fb]">
      {/* Main Chat */}
      <div className="flex-1 flex flex-col">
        {/* Header */}
        <div className="bg-white border-b border-slate-200 px-6 py-3 flex items-center gap-4">
          <div className="flex items-center gap-2">
            <div className="w-2 h-2 rounded-full bg-emerald-500 animate-pulse" />
            <span className="text-sm font-semibold text-slate-800">Chat IA Global</span>
          </div>
          <select
            value={module}
            onChange={(e) => setModule(e.target.value)}
            className="text-xs border border-slate-200 rounded-lg px-3 py-1.5 bg-white focus:outline-none focus:ring-2 focus:ring-blue-500/30 cursor-pointer"
          >
            {["Auto-detectar", "Prog. Lineal", "Transporte", "Redes", "PL Entera", "Prog. Dinámica", "Inventarios"].map((m) => (
              <option key={m}>{m}</option>
            ))}
          </select>
          <div className="ml-auto flex gap-2">
            <button className="text-xs px-3 py-1.5 border border-slate-200 rounded-lg text-slate-600 hover:bg-slate-50 flex items-center gap-1.5 cursor-pointer">
              <Download size={12} /> Exportar PDF
            </button>
            <button className="text-xs px-3 py-1.5 border border-slate-200 rounded-lg text-slate-600 hover:bg-slate-50 flex items-center gap-1.5 cursor-pointer">
              <Save size={12} /> Guardar evidencia
            </button>
          </div>
        </div>

        {/* Messages */}
        <div className="flex-1 overflow-y-auto p-6 space-y-4">
          {messages.map((m, i) => (
            <div key={i} className={`flex gap-3 ${m.role === "user" ? "flex-row-reverse" : ""}`}>
              {m.role === "ai" && (
                <div className="w-8 h-8 rounded-full bg-blue-600 flex items-center justify-center flex-shrink-0 mt-0.5">
                  <Zap size={15} className="text-white" />
                </div>
              )}
              <div className="max-w-[70%]">
                <div className={`px-4 py-3 rounded-2xl text-sm leading-relaxed prose prose-sm max-w-none prose-p:my-1 prose-ul:my-1 prose-ol:my-1 ${m.role === "ai"
                  ? "bg-white border border-slate-200 text-slate-800 shadow-sm rounded-tl-sm prose-slate"
                  : "bg-blue-600 text-white rounded-tr-sm prose-invert"
                  }`}>
                  <Markdown remarkPlugins={[remarkMath]} rehypePlugins={[rehypeKatex]}>{m.text}</Markdown>
                </div>
                <span className={`text-[11px] text-slate-400 mt-1 block ${m.role === "user" ? "text-right" : ""}`}>{m.time}</span>
              </div>
            </div>
          ))}
        </div>

        {/* Input */}
        <div className="bg-white border-t border-slate-200 p-4">
          <div className="flex gap-3">
            <textarea
              value={input}
              onChange={(e) => setInput(e.target.value)}
              onKeyDown={(e) => { if (e.key === "Enter" && !e.shiftKey) { e.preventDefault(); send(input); } }}
              placeholder="Pega el enunciado de tu problema o escribe tu pregunta... (Enter para enviar)"
              rows={3}
              className="flex-1 text-sm border border-slate-200 rounded-xl px-4 py-3 resize-none focus:outline-none focus:ring-2 focus:ring-blue-500/30 focus:border-blue-400 bg-slate-50"
            />
            <button
              onClick={() => send(input)}
              className="w-12 h-12 bg-blue-600 hover:bg-blue-700 rounded-xl flex items-center justify-center text-white transition-colors self-end flex-shrink-0 cursor-pointer"
            >
              <Send size={18} />
            </button>
          </div>
        </div>
      </div>

      {/* Prompt Library */}
      <div className="w-72 flex-shrink-0 bg-white border-l border-slate-200 overflow-y-auto">
        <div className="px-4 py-3 border-b border-slate-200">
          <h3 className="text-sm font-semibold text-slate-800">Biblioteca de prompts</h3>
          <p className="text-xs text-slate-500 mt-0.5">Preguntas socráticas por módulo</p>
        </div>
        <div className="divide-y divide-slate-100">
          {library.map((section) => (
            <div key={section.section}>
              <button
                onClick={() => setExpanded(expanded === section.section ? null : section.section)}
                className="w-full flex items-center justify-between px-4 py-3 text-xs font-semibold text-slate-700 hover:bg-slate-50 transition-colors cursor-pointer"
              >
                {section.section}
                <ChevronDown size={13} className={`transition-transform ${expanded === section.section ? "rotate-180" : ""}`} />
              </button>
              {expanded === section.section && (
                <div className="px-3 pb-3 space-y-1.5">
                  {section.prompts.map((p) => (
                    <button
                      key={p}
                      onClick={() => { setInput(p); send(p); }}
                      className="w-full text-left text-xs px-3 py-2 bg-blue-50 hover:bg-blue-100 text-blue-700 rounded-lg transition-colors cursor-pointer"
                    >
                      {p}
                    </button>
                  ))}
                </div>
              )}
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}

// ─── Screen: Registro ─────────────────────────────────────────────────────────
function RegistroScreen() {
  const [rows, setRows] = useState<ProblemRecord[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let cancelled = false;
    setLoading(true);
    setError(null);
    getHistory()
      .then((history) => {
        if (!cancelled) setRows(history);
      })
      .catch((err: unknown) => {
        if (!cancelled) setError(err instanceof Error ? err.message : "No se pudo cargar el historial");
      })
      .finally(() => {
        if (!cancelled) setLoading(false);
      });
    return () => {
      cancelled = true;
    };
  }, []);

  const stats = [
    { label: "Interacciones totales", value: formatScalar(rows.length) },
    { label: "Correcciones realizadas", value: formatScalar(rows.filter((row) => row.module_type).length) },
    { label: "Validaciones exitosas", value: formatScalar(rows.length) },
  ];

  return (
    <div className="flex-1 overflow-y-auto p-6 bg-[#f8f9fb] space-y-5">
      <div className="flex items-center justify-between">
        <div>
          <h2 className="text-lg font-bold text-slate-900">Registro de Interacciones con IA</h2>
          <p className="text-sm text-slate-500">Historial persistido por el backend</p>
        </div>
        <div className="flex gap-2">
          <button className="text-xs px-3 py-2 border border-slate-200 rounded-lg text-slate-600 hover:bg-slate-50 flex items-center gap-1.5 cursor-pointer bg-white">
            <Filter size={13} /> Filtrar
          </button>
          <button className="text-xs px-3 py-2 border border-slate-200 rounded-lg text-slate-600 hover:bg-slate-50 flex items-center gap-1.5 cursor-pointer bg-white">
            <Download size={13} /> Exportar PDF/Excel
          </button>
          <button className="text-xs px-3 py-2 bg-blue-600 hover:bg-blue-700 rounded-lg text-white flex items-center gap-1.5 cursor-pointer">
            <Plus size={13} /> Agregar interacción
          </button>
        </div>
      </div>

      {error && (
        <Alert variant="destructive">
          <AlertTitle>Error</AlertTitle>
          <AlertDescription>{error}</AlertDescription>
        </Alert>
      )}

      <div className="grid grid-cols-3 gap-4">
        {stats.map((stat) => (
          <Card key={stat.label} className="p-4 text-center">
            <div className="text-2xl font-bold text-blue-700 font-mono">{stat.value}</div>
            <div className="text-xs text-slate-500 mt-1">{stat.label}</div>
          </Card>
        ))}
      </div>

      <Card className="overflow-hidden">
        <div className="overflow-x-auto">
          <table className="w-full text-xs">
            <thead>
              <tr className="bg-slate-50 border-b border-slate-200">
                {["#", "Fecha", "Módulo", "Enunciado"].map((header) => (
                  <th key={header} className="px-3 py-3 text-left font-semibold text-slate-600 whitespace-nowrap">{header}</th>
                ))}
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {loading ? (
                <tr>
                  <td className="px-3 py-3" colSpan={4}>
                    <div className="space-y-2">
                      <Skeleton className="h-4 w-full" />
                      <Skeleton className="h-4 w-3/4" />
                    </div>
                  </td>
                </tr>
              ) : rows.length === 0 ? (
                <tr>
                  <td className="px-3 py-6 text-slate-500 text-center" colSpan={4}>
                    No hay problemas resueltos todavía.
                  </td>
                </tr>
              ) : (
                rows.map((row) => (
                  <tr key={row.id} className="hover:bg-slate-50 transition-colors">
                    <td className="px-3 py-3 text-slate-500 font-mono">{row.id}</td>
                    <td className="px-3 py-3 text-slate-700 whitespace-nowrap">{new Date(row.created_at).toLocaleDateString("es-ES")}</td>
                    <td className="px-3 py-3">
                      <Badge color="blue">{row.module_type ? moduleDisplayNames[row.module_type] : "Sin clasificar"}</Badge>
                    </td>
                    <td className="px-3 py-3 text-slate-700 max-w-[420px] truncate" title={row.statement}>{row.statement}</td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      </Card>
    </div>
  );
}

// ─── Screen: Biblioteca ───────────────────────────────────────────────────────
function BibliotecaScreen() {
  const [search, setSearch] = useState("");
  const [filter, setFilter] = useState("Todos");

  const resources = [
    { title: "Guía completa de Programación Lineal", module: "Prog. Lineal", type: "PDF", icon: FileText, color: "blue", desc: "Formulación, Simplex, análisis de sensibilidad" },
    { title: "Plantilla de formulación LP", module: "Prog. Lineal", type: "Template", icon: Edit3, color: "blue", desc: "Formato estándar para entrega de modelos" },
    { title: "Ejemplo resuelto: Problema de mezcla", module: "Prog. Lineal", type: "Ejemplo", icon: Eye, color: "green", desc: "Caso completo con solución gráfica y Simplex" },
    { title: "Métodos de solución en transporte", module: "Transporte", type: "PDF", icon: FileText, color: "purple", desc: "Esquina NW, Costo mínimo, Vogel, MODI" },
    { title: "Banco de prompts: Transporte", module: "Transporte", type: "Prompts", icon: MessageSquare, color: "purple", desc: "50+ preguntas socráticas para el módulo" },
    { title: "Algoritmos en grafos: guía práctica", module: "Redes", type: "PDF", icon: FileText, color: "amber", desc: "Dijkstra, Ford-Fulkerson, Kruskal, Hungaro" },
    { title: "Plantilla de árbol B&B", module: "PL Entera", type: "Template", icon: Edit3, color: "red", desc: "Diagrama interactivo de Branch & Bound" },
    { title: "Rúbrica de evaluación IO", module: "General", type: "Rúbrica", icon: Award, color: "gray", desc: "Criterios de calificación por módulo y etapa" },
    { title: "Checklist de validación de modelos", module: "General", type: "Checklist", icon: CheckCircle, color: "green", desc: "Lista de verificación antes de entregar" },
    { title: "EOQ y variantes: fórmulas clave", module: "Inventarios", type: "PDF", icon: FileText, color: "blue", desc: "EOQ básico, con faltantes, con descuentos" },
    { title: "Banco de prompts: Prog. Dinámica", module: "Prog. Dinámica", type: "Prompts", icon: MessageSquare, color: "green", desc: "Preguntas orientadoras para DP determinística" },
    { title: "Referencia: Notación matemática IO", module: "General", type: "Referencia", icon: Globe, color: "gray", desc: "Símbolos, notaciones y convenciones estándar" },
  ];

  const modules = ["Todos", "Prog. Lineal", "Transporte", "Redes", "PL Entera", "Prog. Dinámica", "Inventarios", "General"];

  const typeColors: Record<string, string> = {
    PDF: "blue", Template: "purple", Ejemplo: "green", Prompts: "amber", Rúbrica: "gray", Checklist: "green", Referencia: "gray",
  };

  const iconBg: Record<string, string> = {
    blue: "bg-blue-100 text-blue-600", purple: "bg-purple-100 text-purple-600", amber: "bg-amber-100 text-amber-600",
    red: "bg-red-100 text-red-600", green: "bg-emerald-100 text-emerald-600", gray: "bg-slate-100 text-slate-600",
  };

  const filtered = resources.filter((r) =>
    (filter === "Todos" || r.module === filter) &&
    (search === "" || r.title.toLowerCase().includes(search.toLowerCase()))
  );

  return (
    <div className="flex-1 overflow-y-auto p-6 bg-[#f8f9fb] space-y-5">
      <div className="flex items-center justify-between">
        <div>
          <h2 className="text-lg font-bold text-slate-900">Biblioteca de recursos</h2>
          <p className="text-sm text-slate-500">Guías, plantillas, ejemplos y banco de prompts</p>
        </div>
      </div>

      {/* Search + Filter */}
      <div className="flex gap-3">
        <div className="relative flex-1">
          <Search size={15} className="absolute left-3 top-1/2 -translate-y-1/2 text-slate-400" />
          <input
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Buscar recursos..."
            className="w-full pl-9 pr-4 py-2 text-sm border border-slate-200 rounded-lg bg-white focus:outline-none focus:ring-2 focus:ring-blue-500/30"
          />
        </div>
        <div className="flex gap-1.5">
          {modules.map((m) => (
            <button
              key={m}
              onClick={() => setFilter(m)}
              className={`px-3 py-2 text-xs rounded-lg border transition-colors cursor-pointer whitespace-nowrap ${filter === m ? "bg-blue-600 text-white border-blue-600" : "bg-white text-slate-600 border-slate-200 hover:bg-slate-50"
                }`}
            >{m}</button>
          ))}
        </div>
      </div>

      {/* Grid */}
      <div className="grid grid-cols-3 gap-4">
        {filtered.map((r, i) => (
          <Card key={i} className="p-4 hover:shadow-md transition-shadow group cursor-pointer">
            <div className="flex items-start gap-3 mb-3">
              <div className={`w-9 h-9 rounded-lg flex items-center justify-center flex-shrink-0 ${iconBg[r.color]}`}>
                <r.icon size={17} />
              </div>
              <div className="flex-1 min-w-0">
                <Badge color={typeColors[r.type] || "gray"}>{r.type}</Badge>
                <h4 className="text-sm font-semibold text-slate-800 mt-1 leading-snug">{r.title}</h4>
              </div>
            </div>
            <p className="text-xs text-slate-500 mb-3">{r.desc}</p>
            <div className="flex items-center justify-between">
              <Badge color="gray">{r.module}</Badge>
              <button className="text-xs text-blue-600 hover:text-blue-800 flex items-center gap-1 cursor-pointer">
                <Download size={12} /> Descargar
              </button>
            </div>
          </Card>
        ))}
      </div>
    </div>
  );
}

// ─── Screen: Configuración ────────────────────────────────────────────────────
function ConfiguracionScreen() {
  const [level, setLevel] = useState("Intermedio");
  const [strictness, setStrictness] = useState("Pista orientadora");
  const [lang, setLang] = useState("Español");

  return (
    <div className="flex-1 overflow-y-auto p-6 bg-[#f8f9fb] space-y-5 max-w-3xl">
      <div>
        <h2 className="text-lg font-bold text-slate-900">Configuración</h2>
        <p className="text-sm text-slate-500">Personaliza tu experiencia en OR Tutor</p>
      </div>

      {/* Profile */}
      <Card className="p-5">
        <h3 className="text-sm font-semibold text-slate-800 mb-4 flex items-center gap-2"><Users size={15} className="text-blue-600" /> Perfil del grupo</h3>
        <div className="grid grid-cols-2 gap-4">
          {[
            { label: "Nombre del grupo", value: "Grupo IO-07" },
            { label: "Profesor", value: "Dra. María Fernández" },
            { label: "Semestre", value: "2026-I" },
            { label: "Curso", value: "Investigación Operativa — ING2041" },
          ].map((f) => (
            <div key={f.label}>
              <label className="text-xs text-slate-500 mb-1 block">{f.label}</label>
              <input defaultValue={f.value} className="w-full text-sm border border-slate-200 rounded-lg px-3 py-2 focus:outline-none focus:ring-2 focus:ring-blue-500/30 bg-white" />
            </div>
          ))}
          <div className="col-span-2">
            <label className="text-xs text-slate-500 mb-1 block">Integrantes del grupo</label>
            <input defaultValue="Ana Torres, Carlos Ruiz, Diana López, Javier Morales" className="w-full text-sm border border-slate-200 rounded-lg px-3 py-2 focus:outline-none focus:ring-2 focus:ring-blue-500/30 bg-white" />
          </div>
        </div>
      </Card>

      {/* AI Preferences */}
      <Card className="p-5">
        <h3 className="text-sm font-semibold text-slate-800 mb-4 flex items-center gap-2"><Zap size={15} className="text-blue-600" /> Preferencias de IA</h3>
        <div className="space-y-5">
          <div>
            <label className="text-xs text-slate-600 font-medium mb-2 block">Idioma de respuestas</label>
            <div className="flex gap-2">
              {["Español", "English", "Portugués"].map((l) => (
                <button key={l} onClick={() => setLang(l)} className={`px-4 py-2 text-xs rounded-lg border transition-colors cursor-pointer ${lang === l ? "bg-blue-600 text-white border-blue-600" : "bg-white text-slate-600 border-slate-200"}`}>{l}</button>
              ))}
            </div>
          </div>
          <div>
            <label className="text-xs text-slate-600 font-medium mb-2 block">Nivel de detalle en respuestas</label>
            <div className="flex gap-2">
              {["Básico", "Intermedio", "Avanzado"].map((l) => (
                <button key={l} onClick={() => setLevel(l)} className={`px-4 py-2 text-xs rounded-lg border transition-colors cursor-pointer ${level === l ? "bg-purple-600 text-white border-purple-600" : "bg-white text-slate-600 border-slate-200"}`}>{l}</button>
              ))}
            </div>
            <p className="text-xs text-slate-400 mt-1.5">
              {level === "Básico" ? "Respuestas simples y ejemplos concretos para principiantes" :
                level === "Intermedio" ? "Balance entre orientación y formalismo matemático" :
                  "Respuestas con notación formal, demostraciones y teoría completa"}
            </p>
          </div>
          <div>
            <label className="text-xs text-slate-600 font-medium mb-2 block">Estrictez socrática</label>
            <div className="flex gap-2 flex-wrap">
              {["Nunca dar la respuesta", "Pista orientadora", "Guía completa"].map((s) => (
                <button key={s} onClick={() => setStrictness(s)} className={`px-4 py-2 text-xs rounded-lg border transition-colors cursor-pointer ${strictness === s ? "bg-amber-500 text-white border-amber-500" : "bg-white text-slate-600 border-slate-200"}`}>{s}</button>
              ))}
            </div>
            <p className="text-xs text-slate-400 mt-1.5">
              {strictness === "Nunca dar la respuesta" ? "La IA solo hace preguntas — nunca revela la solución" :
                strictness === "Pista orientadora" ? "La IA da pistas y valida sin revelar la respuesta directamente" :
                  "La IA puede mostrar el paso a paso completo cuando es necesario"}
            </p>
          </div>
        </div>
      </Card>

      {/* Export */}
      <Card className="p-5">
        <h3 className="text-sm font-semibold text-slate-800 mb-4 flex items-center gap-2"><Download size={15} className="text-blue-600" /> Exportación</h3>
        <div className="flex gap-3">
          <button className="px-4 py-2 text-xs border border-slate-200 rounded-lg hover:bg-slate-50 text-slate-700 cursor-pointer">Exportar todo (PDF)</button>
          <button className="px-4 py-2 text-xs border border-slate-200 rounded-lg hover:bg-slate-50 text-slate-700 cursor-pointer">Exportar registro IA</button>
          <button className="px-4 py-2 text-xs border border-slate-200 rounded-lg hover:bg-slate-50 text-slate-700 cursor-pointer">Exportar modelos</button>
        </div>
      </Card>

      <button className="px-6 py-2.5 bg-blue-600 hover:bg-blue-700 text-white text-sm font-medium rounded-lg transition-colors cursor-pointer">
        Guardar configuración
      </button>
    </div>
  );
}

// ─── Screen: Wizard ───────────────────────────────────────────────────────────
function WizardScreen({ setScreen }: { setScreen: (s: Screen) => void }) {
  const { setActiveProblems } = useAppContext();
  const [step, setStep] = useState(1);
  const [text, setText] = useState("");
  const [selected, setSelected] = useState<ModuleType | "">("");
  const [result, setResult] = useState<SolveResponse | null>(null);
  const [loading, setLoading] = useState(false);
  const [progress, setProgress] = useState(0);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let interval: number;
    if (loading) {
      setProgress(0);
      interval = window.setInterval(() => {
        setProgress((prev) => {
          if (prev < 30) return prev + 2;
          if (prev < 60) return prev + 1;
          if (prev < 90) return prev + 0.5;
          return prev;
        });
      }, 300);
    } else {
      setProgress(100);
    }
    return () => clearInterval(interval);
  }, [loading]);

  const models = [
    { id: "lp" as ModuleType, name: "Programación Lineal", desc: "Variables continuas, función objetivo lineal, restricciones lineales", color: "blue" },
    { id: "transporte" as ModuleType, name: "Transporte", desc: "Distribución de bienes desde orígenes a destinos con costo mínimo", color: "purple" },
    { id: "redes" as ModuleType, name: "Redes y Flujos", desc: "Problemas en grafos: ruta mínima, flujo máximo, árbol de expansión", color: "amber" },
    { id: "ilp" as ModuleType, name: "PL Entera (ILP)", desc: "Variables enteras o binarias, decisiones sí/no, selección de proyectos", color: "red" },
    { id: "dinamica" as ModuleType, name: "Prog. Dinámica", desc: "Problemas secuenciales en etapas con recursión hacia adelante/atrás", color: "green" },
    { id: "inventarios" as ModuleType, name: "Inventarios", desc: "EOQ, punto de reorden, gestión de stock con demanda conocida", color: "blue" },
  ];

  const colorBg: Record<string, string> = {
    blue: "border-blue-300 bg-blue-50",
    purple: "border-purple-300 bg-purple-50",
    amber: "border-amber-300 bg-amber-50",
    red: "border-red-300 bg-red-50",
    green: "border-emerald-300 bg-emerald-50",
  };

  const currentModuleType = selected || result?.module_type || null;
  const currentModel = models.find((model) => model.id === currentModuleType) ?? models[0];
  const extractedParams = result?.params ?? {};

  async function analyze() {
    if (text.trim().length < 20 || loading) return;
    setLoading(true);
    setError(null);
    setResult(null);
    try {
      const response = await solveProblem(text);
      setResult(response);
      setSelected(response.module_type);
      setStep(2);
    } catch (err) {
      setError(err instanceof Error ? err.message : "No se pudo analizar el problema");
    } finally {
      setLoading(false);
    }
  }

  function confirmProblem() {
    if (!result) return;
    const activeProblem: ActiveProblem = {
      ...result,
      statement: text,
    };
    setActiveProblems((prev) => ({
      ...prev,
      [result.module_type]: activeProblem
    }));
    setScreen(screenByModule[result.module_type]);
  }

  return (
    <div className="flex-1 overflow-y-auto p-8 bg-[#f8f9fb]">
      <div className="max-w-3xl mx-auto">
        <div className="flex items-center gap-0 mb-8">
          {["Enunciado", "Tipo de modelo", "Parámetros", "Confirmar"].map((label, index, array) => (
            <div key={label} className="flex items-center flex-1">
              <div className={`flex items-center gap-2 ${index < step - 1 ? "opacity-50" : ""}`}>
                <div className={`w-7 h-7 rounded-full flex items-center justify-center text-xs font-bold flex-shrink-0 ${index + 1 === step ? "bg-blue-600 text-white" : index + 1 < step ? "bg-emerald-500 text-white" : "bg-slate-200 text-slate-500"}`}>
                  {index + 1 < step ? <CheckCircle size={14} /> : index + 1}
                </div>
                <span className={`text-xs font-medium whitespace-nowrap ${index + 1 === step ? "text-blue-700" : "text-slate-500"}`}>{label}</span>
              </div>
              {index < array.length - 1 && <div className={`flex-1 h-px mx-3 ${index + 1 < step ? "bg-emerald-400" : "bg-slate-200"}`} />}
            </div>
          ))}
        </div>

        {step === 1 && (
          <Card className="p-6">
            <h2 className="text-base font-semibold text-slate-800 mb-2">Paso 1: Describe tu problema</h2>
            <p className="text-xs text-slate-500 mb-4">Copia o escribe el enunciado completo. La IA detectará el tipo de modelo automáticamente.</p>
            <textarea
              value={text}
              onChange={(e) => setText(e.target.value)}
              rows={8}
              placeholder="Ej: Una empresa fabrica dos productos A y B. Cada unidad de A genera $5 de ganancia y requiere 6 horas de máquina y 4 kg de materia prima..."
              className="w-full text-sm border border-slate-200 rounded-lg px-4 py-3 resize-none focus:outline-none focus:ring-2 focus:ring-blue-500/30 bg-white"
            />
            {error && (
              <div className="mt-4">
                <Alert variant="destructive">
                  <AlertTitle>Error</AlertTitle>
                  <AlertDescription>{error}</AlertDescription>
                </Alert>
              </div>
            )}

            {loading && (
              <div className="mt-4 p-4 border border-blue-200 bg-blue-50 rounded-xl">
                <div className="flex items-center gap-4 mb-3">
                  <Loader2 className="animate-spin text-blue-600 flex-shrink-0" size={24} />
                  <div>
                    <h3 className="text-sm font-bold text-blue-900 mb-0.5">
                      {progress < 30 ? "Analizando el enunciado..." :
                        progress < 60 ? "Extrayendo parámetros matemáticos..." :
                          "Resolviendo el modelo y redactando informe..."}
                    </h3>
                    <p className="text-xs text-blue-800 opacity-80">Por favor, espera. Este proceso requiere varios cálculos y análisis de IA.</p>
                  </div>
                </div>
                <div className="w-full bg-blue-100 rounded-full h-2.5">
                  <div className="bg-blue-600 h-2.5 rounded-full transition-all duration-300 ease-out" style={{ width: `${Math.min(progress, 100)}%` }}></div>
                </div>
                <div className="text-[10px] text-right text-blue-700 mt-1">{Math.floor(progress)}%</div>
              </div>
            )}

            <div className="flex justify-end mt-4">
              <button
                onClick={() => void analyze()}
                disabled={text.length < 20 || loading}
                className="px-5 py-2.5 bg-blue-600 hover:bg-blue-700 disabled:opacity-40 text-white text-sm font-medium rounded-lg transition-colors cursor-pointer flex items-center gap-2"
              >
                {loading ? (
                  <><Loader2 className="animate-spin" size={16} /> Analizando...</>
                ) : (
                  <>Analizar con IA <ArrowRight size={16} /></>
                )}
              </button>
            </div>
          </Card>
        )}

        {step === 2 && result && (
          <div className="space-y-4">
            <Card className="p-4 border-blue-200 bg-blue-50">
              <div className="flex items-center gap-2 mb-2">
                <Zap size={15} className="text-blue-600" />
                <span className="text-sm font-semibold text-blue-800">Análisis de IA</span>
                <Badge color="blue">Modelo sugerido: {moduleDisplayNames[result.module_type]}</Badge>
              </div>
              <p className="text-xs text-blue-700">
                El backend clasificó tu problema como <strong>{moduleDisplayNames[result.module_type]}</strong>.
                {result.assumptions_note ? ` ${result.assumptions_note}` : ""}
              </p>
            </Card>
            <div className="grid grid-cols-2 gap-3">
              {models.map((model) => (
                <button
                  key={model.id}
                  onClick={() => setSelected(model.id)}
                  className={`p-4 border-2 rounded-xl text-left transition-all cursor-pointer ${selected === model.id ? colorBg[model.color] : "border-slate-200 bg-white hover:border-slate-300"
                    } ${result.module_type === model.id ? `${colorBg[model.color]} border-2` : ""}`}
                >
                  <div className="flex items-center justify-between mb-1">
                    <span className="text-sm font-semibold text-slate-800">{model.name}</span>
                    {result.module_type === model.id && <Badge color="blue">Sugerido</Badge>}
                    {selected === model.id && result.module_type !== model.id && <CheckCircle size={15} className="text-emerald-600" />}
                  </div>
                  <p className="text-xs text-slate-500">{model.desc}</p>
                </button>
              ))}
            </div>
            <div className="flex justify-between">
              <button onClick={() => setStep(1)} className="px-4 py-2 text-sm text-slate-600 border border-slate-200 rounded-lg hover:bg-slate-50 cursor-pointer bg-white">Volver</button>
              <button onClick={() => setStep(3)} className="px-5 py-2.5 bg-blue-600 hover:bg-blue-700 text-white text-sm font-medium rounded-lg cursor-pointer flex items-center gap-2">
                Continuar <ArrowRight size={14} />
              </button>
            </div>
          </div>
        )}

        {step === 3 && result && (
          <Card className="p-6">
            <h2 className="text-base font-semibold text-slate-800 mb-2">Paso 3: Parámetros extraídos</h2>
            <p className="text-xs text-slate-500 mb-4">La IA ha identificado estos parámetros del enunciado. Verifica y ajusta si es necesario.</p>
            <div className="overflow-x-auto">
              <table className="w-full text-xs">
                <thead>
                  <tr className="bg-slate-50 border-b border-slate-200">
                    {["Parámetro", "Valor extraído", "Unidad", "¿Correcto?"].map((header) => (
                      <th key={header} className="px-3 py-2 text-left font-semibold text-slate-600">{header}</th>
                    ))}
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {Object.entries(extractedParams).map(([key, value]) => {
                    const paramTranslations: Record<string, string> = {
                      origins: "Orígenes",
                      destinations: "Destinos",
                      supply: "Oferta",
                      demand: "Demanda",
                      costs: "Costos unitarios",
                      variables: "Variables",
                      objective: "Objetivo",
                      constraints: "Restricciones",
                    };
                    return (
                      <tr key={key} className="hover:bg-slate-50">
                        <td className="px-3 py-2 font-mono text-slate-700">{paramTranslations[key] ?? key}</td>
                        <td className="px-3 py-2 font-mono text-slate-700 whitespace-pre-wrap">{renderValue(value, key)}</td>
                        <td className="px-3 py-2 font-mono text-slate-500">—</td>
                        <td className="px-3 py-2 font-mono text-emerald-600 font-bold">✓</td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>
            <div className="flex justify-between mt-5">
              <button onClick={() => setStep(2)} className="px-4 py-2 text-sm text-slate-600 border border-slate-200 rounded-lg hover:bg-slate-50 cursor-pointer bg-white">Volver</button>
              <button onClick={() => setStep(4)} className="px-5 py-2.5 bg-blue-600 hover:bg-blue-700 text-white text-sm font-medium rounded-lg cursor-pointer flex items-center gap-2">
                Confirmar <ArrowRight size={14} />
              </button>
            </div>
          </Card>
        )}

        {step === 4 && result && (
          <Card className="p-6 text-center">
            <div className="w-16 h-16 bg-emerald-100 rounded-full flex items-center justify-center mx-auto mb-4">
              <CheckCircle size={32} className="text-emerald-600" />
            </div>
            <h2 className="text-lg font-bold text-slate-800 mb-2">¡Problema configurado!</h2>
            <p className="text-sm text-slate-500 mb-6">Tu problema ha sido analizado e importado. Serás redirigido al módulo correcto con los datos pre-cargados.</p>
            <div className="flex gap-3 justify-center">
              <button onClick={confirmProblem} className="px-6 py-3 bg-blue-600 hover:bg-blue-700 text-white text-sm font-medium rounded-lg cursor-pointer flex items-center gap-2">
                <Play size={15} /> Ir al módulo {moduleDisplayNames[result.module_type]}
              </button>
              <button onClick={() => setStep(1)} className="px-6 py-3 border border-slate-200 text-slate-600 text-sm rounded-lg hover:bg-slate-50 cursor-pointer bg-white">
                Nuevo problema
              </button>
            </div>
          </Card>
        )}

        {loading && step === 2 && (
          <div className="space-y-4">
            <Skeleton className="h-20 w-full rounded-xl" />
            <Skeleton className="h-36 w-full rounded-xl" />
          </div>
        )}
      </div>
    </div>
  );
}

// ─── Sidebar ──────────────────────────────────────────────────────────────────
const navItems: { id: Screen; icon: React.ElementType; label: string }[] = [
  { id: "lp", icon: TrendingUp, label: "Prog. Lineal" },
  { id: "transporte", icon: Truck, label: "Transporte" },
  { id: "redes", icon: Network, label: "Redes" },
  { id: "ilp", icon: Binary, label: "PL Entera" },
  { id: "dinamica", icon: GitBranch, label: "Prog. Dinámica" },
  { id: "inventarios", icon: Package, label: "Inventarios" },
];

function Sidebar({ screen, setScreen }: { screen: Screen; setScreen: (s: Screen) => void }) {
  return (
    <div className="w-52 flex-shrink-0 flex flex-col h-full bg-[#0f1629] border-r border-[#1e2d4a]">
      {/* Logo */}
      <div className="px-4 py-5 border-b border-[#1e2d4a]">
        <div className="flex items-center gap-2">
          <div className="w-8 h-8 bg-blue-600 rounded-lg flex items-center justify-center">
            <BarChart2 size={17} className="text-white" />
          </div>
          <div>
            <div className="text-xs font-bold text-white leading-none">OR Tutor</div>
            <div className="text-[10px] text-blue-400 mt-0.5">Inv. Operativa AI</div>
          </div>
        </div>
      </div>

      {/* Nav */}
      <nav className="flex-1 overflow-y-auto py-3 space-y-0.5 px-2">
        <div className="px-2 py-1.5 text-[10px] font-semibold text-slate-500 uppercase tracking-wider">Módulos</div>
        {navItems.map((item) => (
          <NavItem key={item.id} item={item} active={screen === item.id} onClick={() => setScreen(item.id)} />
        ))}
      </nav>

    </div>
  );
}

function NavItem({ item, active, onClick }: { item: { icon: React.ElementType; label: string }; active: boolean; onClick: () => void }) {
  return (
    <button
      onClick={onClick}
      className={`w-full flex items-center gap-2.5 px-3 py-2 rounded-lg text-left text-xs font-medium transition-colors cursor-pointer ${active ? "bg-blue-600 text-white" : "text-slate-400 hover:bg-[#1e2d4a] hover:text-slate-200"
        }`}
    >
      <item.icon size={15} />
      {item.label}
    </button>
  );
}

// ─── Topbar ───────────────────────────────────────────────────────────────────
const breadcrumbs: Record<Screen, string[]> = {
  dashboard: ["OR Tutor", "Dashboard"],
  lp: ["Módulos", "Programación Lineal"],
  transporte: ["Módulos", "Transporte"],
  redes: ["Módulos", "Redes y Flujos"],
  ilp: ["Módulos", "PL Entera (ILP)"],
  dinamica: ["Módulos", "Prog. Dinámica"],
  inventarios: ["Módulos", "Inventarios"],
  chat: ["Herramientas", "Chat IA Global"],
  registro: ["Herramientas", "Registro IA"],
  biblioteca: ["Recursos", "Biblioteca"],
  configuracion: ["Sistema", "Configuración"],
  wizard: ["Nuevo", "Asistente de problema"],
};

function Topbar({ screen, setScreen }: { screen: Screen; setScreen: (s: Screen) => void }) {
  const { setActiveProblems } = useAppContext();
  const crumbs = breadcrumbs[screen] || [];
  return (
    <div className="h-12 flex-shrink-0 flex items-center px-6 gap-4 bg-white border-b border-slate-200">
      <div className="flex items-center gap-1.5 text-xs text-slate-500">
        {crumbs.map((c, i) => (
          <span key={c} className="flex items-center gap-1.5">
            {i > 0 && <ChevronRight size={12} className="text-slate-300" />}
            <span className={i === crumbs.length - 1 ? "text-slate-800 font-medium" : ""}>{c}</span>
          </span>
        ))}
      </div>
      <div className="ml-auto flex items-center gap-2">
        <button
          onClick={() => {
            setScreen("wizard");
          }}
          className="flex items-center gap-1.5 px-3 py-1.5 bg-blue-600 hover:bg-blue-700 text-white text-xs font-medium rounded-lg transition-colors cursor-pointer"
        >
          <Plus size={13} /> Nuevo problema
        </button>
      </div>
    </div>
  );
}

// ─── App Root ─────────────────────────────────────────────────────────────────
export default function App() {
  const [screen, setScreen] = useState<Screen>("wizard");
  const [activeProblems, setActiveProblems] = useState<Record<string, ActiveProblem>>({});

  const renderScreen = () => {
    switch (screen) {
      case "dashboard": return <Dashboard setScreen={setScreen} />;
      case "lp": return <LPModule />;
      case "transporte": return <TransporteModule />;
      case "redes": return <RedesModule />;
      case "ilp": return <ILPModule />;
      case "dinamica": return <DinamicaModule />;
      case "inventarios": return <InventariosModule />;
      case "chat": return <ChatScreen />;
      case "registro": return <RegistroScreen />;
      case "biblioteca": return <BibliotecaScreen />;
      case "configuracion": return <ConfiguracionScreen />;
      case "wizard": return <WizardScreen setScreen={setScreen} />;
      default: return <Dashboard setScreen={setScreen} />;
    }
  };

  return (
    <AppContext.Provider value={{ activeProblems, setActiveProblems }}>
      <div className="w-full h-screen flex overflow-hidden bg-white font-sans" style={{ fontFamily: "'Inter', 'DM Sans', sans-serif" }}>
        <Sidebar screen={screen} setScreen={setScreen} />
        <div className="flex-1 flex flex-col overflow-hidden">
          <Topbar screen={screen} setScreen={setScreen} />
          {renderScreen()}
        </div>
      </div>
    </AppContext.Provider>
  );
}
