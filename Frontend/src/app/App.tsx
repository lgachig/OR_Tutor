import { useState } from "react";
import {
  LayoutDashboard, TrendingUp, Truck, Network, Binary, GitBranch, Package,
  MessageSquare, FileText, BookOpen, Settings, Plus, ChevronRight, Send,
  CheckCircle, AlertCircle, Clock, BarChart2, Users, Zap, BookMarked,
  Download, Search, Filter, Eye, Edit3, Trash2, X, Menu, Bell, User,
  ArrowRight, Play, RefreshCw, Save, ChevronDown, Info, Target,
  Activity, Database, Globe, Lock, Star, Award, PieChart
} from "lucide-react";

// ─── Types ───────────────────────────────────────────────────────────────────
type Screen =
  | "dashboard" | "lp" | "transporte" | "redes" | "ilp"
  | "dinamica" | "inventarios" | "chat" | "registro" | "biblioteca"
  | "configuracion" | "wizard";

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
    <div className="bg-slate-950 border border-slate-700 rounded-lg p-4 font-mono text-sm text-emerald-400 leading-relaxed overflow-x-auto">
      {children}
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
function AIChatPanel({ module }: { module: string }) {
  const [messages, setMessages] = useState([
    {
      role: "ai",
      text: `Hola! Soy tu tutor socrático para ${module}. ¿Qué problema estás resolviendo hoy? Cuéntame sobre tu enunciado y te haré preguntas orientadoras para que construyas el modelo correctamente.`,
      time: "14:23",
    },
  ]);
  const [input, setInput] = useState("");

  const presets: Record<string, string[]> = {
    "Prog. Lineal": ["¿Están bien definidas mis variables?", "Valida mi función objetivo", "¿Cuáles restricciones me faltan?", "Hazme preguntas orientadoras", "Detecta errores en mi modelo"],
    "Transporte": ["¿Está balanceado mi problema?", "¿Qué método inicial usar?", "¿Cómo aplico MODI?", "Verifica mi matriz de costos", "¿Cuándo usar destino ficticio?"],
    "Redes": ["¿Cómo identifico la fuente?", "¿Qué algoritmo aplica aquí?", "Verifica mi grafo", "¿Cómo interpreto el flujo?", "Detecta errores en el árbol"],
    "PL Entera": ["¿Debo usar variable binaria?", "¿Cómo ramificar en B&B?", "Compara con relajación LP", "¿Cuál es la brecha de optimalidad?", "Valida integridad"],
    "Prog. Dinámica": ["¿Cómo definir las etapas?", "¿Cuál es mi función de retorno?", "Verifica la recursión", "Traza la política óptima", "¿Por qué usar DP aquí?"],
    "Inventarios": ["¿Es aplicable el EOQ?", "¿Cómo calculo el punto de reorden?", "Verifica mis supuestos", "¿Cuándo usar EOQ con faltantes?", "Interpreta la curva de costo"],
  };

  const modulePresets = presets[module] || presets["Prog. Lineal"];

  function send(text: string) {
    if (!text.trim()) return;
    const responses: string[] = [
      "Excelente pregunta. Antes de responder directamente, ¿puedes decirme qué criterio usarías para definir esa variable? Piensa en la unidad de medida.",
      "Interesante. ¿Has verificado que todas tus restricciones representan limitaciones reales del problema? ¿Alguna podría ser redundante?",
      "Bien. ¿Cuál es el objetivo de negocio aquí — maximizar ganancia o minimizar costo? ¿Qué pasa si cambias el signo?",
      "Antes de continuar, ¿puedes identificar cuántas variables de decisión tienes y si todas son controlables por el decisor?",
      "¿Has verificado que el sistema de restricciones tiene solución factible? Intenta graficar las restricciones principales primero.",
    ];
    const aiResponse = responses[Math.floor(Math.random() * responses.length)];
    const now = new Date();
    const time = `${now.getHours()}:${String(now.getMinutes()).padStart(2, "0")}`;
    setMessages((m) => [
      ...m,
      { role: "user", text, time },
      { role: "ai", text: aiResponse, time },
    ]);
    setInput("");
  }

  return (
    <div className="flex flex-col h-full bg-white border-l border-slate-200">
      {/* Header */}
      <div className="px-4 py-3 border-b border-slate-200 bg-slate-50 flex items-center gap-2">
        <div className="w-2 h-2 rounded-full bg-emerald-500 animate-pulse" />
        <span className="text-sm font-semibold text-slate-800">IA Socrática</span>
        <Badge color="green">Activo</Badge>
        <button className="ml-auto text-slate-400 hover:text-slate-600 transition-colors">
          <Save size={14} />
        </button>
      </div>

      {/* Messages */}
      <div className="flex-1 overflow-y-auto p-4 space-y-3 scrollbar-thin">
        {messages.map((m, i) => (
          <div key={i} className={`flex gap-2 ${m.role === "user" ? "flex-row-reverse" : ""}`}>
            {m.role === "ai" && (
              <div className="w-7 h-7 rounded-full bg-blue-600 flex items-center justify-center flex-shrink-0 mt-0.5">
                <Zap size={13} className="text-white" />
              </div>
            )}
            <div className={`max-w-[85%] ${m.role === "ai" ? "" : "items-end"}`}>
              <div className={`px-3 py-2 rounded-xl text-sm leading-relaxed ${
                m.role === "ai"
                  ? "bg-blue-50 text-slate-800 border border-blue-100 rounded-tl-sm"
                  : "bg-blue-600 text-white rounded-tr-sm"
              }`}>
                {m.text}
              </div>
              <span className={`text-[10px] text-slate-400 mt-0.5 block ${m.role === "user" ? "text-right" : ""}`}>{m.time}</span>
            </div>
          </div>
        ))}
      </div>

      {/* Presets */}
      <div className="px-3 py-2 border-t border-slate-100">
        <div className="flex flex-wrap gap-1.5">
          {modulePresets.map((p) => (
            <button
              key={p}
              onClick={() => send(p)}
              className="text-[11px] px-2.5 py-1 bg-slate-100 hover:bg-blue-50 hover:text-blue-700 border border-slate-200 hover:border-blue-200 rounded-full text-slate-600 transition-all cursor-pointer"
            >
              {p}
            </button>
          ))}
        </div>
      </div>

      {/* Input */}
      <div className="p-3 border-t border-slate-200">
        <div className="flex gap-2 items-end">
          <textarea
            value={input}
            onChange={(e) => setInput(e.target.value)}
            onKeyDown={(e) => { if (e.key === "Enter" && !e.shiftKey) { e.preventDefault(); send(input); } }}
            placeholder="Escribe tu pregunta o pega tu modelo..."
            rows={2}
            className="flex-1 text-sm border border-slate-200 rounded-lg px-3 py-2 resize-none focus:outline-none focus:ring-2 focus:ring-blue-500/30 focus:border-blue-400 bg-slate-50"
          />
          <button
            onClick={() => send(input)}
            className="w-9 h-9 bg-blue-600 hover:bg-blue-700 rounded-lg flex items-center justify-center text-white transition-colors flex-shrink-0 cursor-pointer"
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

// ─── Screen: Dashboard ────────────────────────────────────────────────────────
function Dashboard({ setScreen }: { setScreen: (s: Screen) => void }) {
  const modules = [
    { id: "lp" as Screen, icon: TrendingUp, name: "Programación Lineal", desc: "Modelos LP, Simplex, análisis de sensibilidad", progress: 72, color: "blue", badge: "En progreso" },
    { id: "transporte" as Screen, icon: Truck, name: "Transporte", desc: "Matriz de costos, MODI, Stepping Stone", progress: 45, color: "purple", badge: "En progreso" },
    { id: "redes" as Screen, icon: Network, name: "Redes y Flujos", desc: "Ruta mínima, flujo máximo, asignación", progress: 20, color: "amber", badge: "Iniciado" },
    { id: "ilp" as Screen, icon: Binary, name: "PL Entera (ILP)", desc: "Branch & Bound, variables binarias", progress: 0, color: "red", badge: "No iniciado" },
    { id: "dinamica" as Screen, icon: GitBranch, name: "Prog. Dinámica", desc: "Etapas, estados, función de retorno f*", progress: 35, color: "green", badge: "En progreso" },
    { id: "inventarios" as Screen, icon: Package, name: "Inventarios", desc: "EOQ, punto de reorden, lote económico", progress: 58, color: "blue", badge: "En progreso" },
  ];

  const stats = [
    { label: "Problemas resueltos", value: "24", icon: CheckCircle, color: "text-emerald-600" },
    { label: "Modelos validados", value: "18", icon: Target, color: "text-blue-600" },
    { label: "Interacciones IA", value: "147", icon: MessageSquare, color: "text-purple-600" },
    { label: "Horas estudiadas", value: "31h", icon: Clock, color: "text-amber-600" },
  ];

  const recent = [
    { module: "Prog. Lineal", problem: "Mezcla de productos — caso fábrica", time: "Hace 2h", status: "Completado" },
    { module: "Transporte", problem: "Distribución 3×4 con destino ficticio", time: "Ayer", status: "En progreso" },
    { module: "Inventarios", problem: "EOQ con descuentos por cantidad", time: "Hace 2 días", status: "Completado" },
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
          {/* Sesión actual */}
          <SectionTitle>Sesión actual</SectionTitle>
          <Card className="p-4">
            <div className="text-xs text-slate-500 mb-2">Última interacción con IA</div>
            <div className="bg-blue-50 border border-blue-100 rounded-lg p-3 text-xs text-slate-700 leading-relaxed mb-3">
              "La función objetivo Z = 5x₁ + 4x₂ parece correcta. Sin embargo, ¿has verificado que la restricción de capacidad de planta cubre ambos productos?"
            </div>
            <div className="flex gap-2 text-xs text-slate-500 mb-3">
              <Badge color="blue">Prog. Lineal</Badge>
              <span className="flex items-center gap-1"><Clock size={11} /> Hace 45 min</span>
            </div>
            <button onClick={() => setScreen("lp")} className="w-full py-2 bg-blue-600 hover:bg-blue-700 text-white rounded-lg text-xs font-medium transition-colors cursor-pointer">
              Continuar sesión →
            </button>
          </Card>

          {/* Actividad reciente */}
          <SectionTitle>Actividad reciente</SectionTitle>
          <Card className="divide-y divide-slate-100">
            {recent.map((r, i) => (
              <div key={i} className="p-3 hover:bg-slate-50 transition-colors cursor-pointer">
                <div className="flex items-start justify-between gap-2">
                  <div className="flex-1 min-w-0">
                    <div className="text-xs font-medium text-slate-800 truncate">{r.problem}</div>
                    <div className="text-[11px] text-slate-500 mt-0.5">{r.module} · {r.time}</div>
                  </div>
                  <Badge color={r.status === "Completado" ? "green" : "amber"}>{r.status}</Badge>
                </div>
              </div>
            ))}
          </Card>
        </div>
      </div>
    </div>
  );
}

// ─── Screen: LP Module ────────────────────────────────────────────────────────
function LPModule() {
  const [activeTab, setActiveTab] = useState("modelo");
  const tabs = ["Descripción", "Datos", "Variables", "Modelo", "Resolución", "Interpretación", "IA Socrática", "Validación"];

  const [objType, setObjType] = useState<"MAX" | "MIN">("MAX");
  const [method, setMethod] = useState("Simplex");

  return (
    <div className="flex-1 flex flex-col overflow-hidden">
      {/* Sub-tabs */}
      <div className="bg-white border-b border-slate-200 px-6">
        <div className="flex gap-0 overflow-x-auto">
          {tabs.map((t) => (
            <button
              key={t}
              onClick={() => setActiveTab(t.toLowerCase())}
              className={`px-4 py-3 text-xs font-medium whitespace-nowrap border-b-2 transition-colors cursor-pointer ${
                activeTab === t.toLowerCase()
                  ? "border-blue-500 text-blue-600"
                  : "border-transparent text-slate-500 hover:text-slate-700"
              }`}
            >
              {t}
            </button>
          ))}
        </div>
      </div>

      <div className="flex-1 flex overflow-hidden">
        {/* Left Panel */}
        <div className="flex-[3] overflow-y-auto p-6 space-y-5 bg-[#f8f9fb]">
          {/* Step 1 */}
          <Card className="p-5">
            <div className="flex items-center gap-2 mb-3">
              <span className="w-6 h-6 bg-blue-600 text-white rounded-full flex items-center justify-center text-xs font-bold">1</span>
              <h3 className="text-sm font-semibold text-slate-800">Descripción del problema</h3>
            </div>
            <textarea
              className="w-full h-24 text-sm border border-slate-200 rounded-lg px-3 py-2 resize-none focus:outline-none focus:ring-2 focus:ring-blue-500/30 focus:border-blue-400 bg-white"
              defaultValue="Una fábrica produce dos productos A y B. El producto A genera $5 de ganancia por unidad y el B genera $4. Se dispone de 240 horas de máquina y 500 kg de materia prima. Cada unidad de A requiere 6h máquina y 4kg MP; cada unidad de B requiere 4h máquina y 8kg MP. Maximizar la ganancia total."
            />
          </Card>

          {/* Step 2 – Data Table */}
          <Card className="p-5">
            <div className="flex items-center gap-2 mb-3">
              <span className="w-6 h-6 bg-blue-600 text-white rounded-full flex items-center justify-center text-xs font-bold">2</span>
              <h3 className="text-sm font-semibold text-slate-800">Tabla de datos</h3>
            </div>
            <div className="overflow-x-auto">
              <table className="w-full text-xs">
                <thead>
                  <tr className="bg-slate-50 border-b border-slate-200">
                    {["Recurso", "Producto A (x₁)", "Producto B (x₂)", "Disponibilidad"].map((h) => (
                      <th key={h} className="px-3 py-2 text-left font-semibold text-slate-600">{h}</th>
                    ))}
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {[
                    ["Horas máquina", "6 h/u", "4 h/u", "240 h"],
                    ["Materia prima (kg)", "4 kg/u", "8 kg/u", "500 kg"],
                    ["Ganancia unitaria", "$5/u", "$4/u", "—"],
                  ].map((row, i) => (
                    <tr key={i} className="hover:bg-slate-50">
                      {row.map((cell, j) => (
                        <td key={j} className="px-3 py-2 text-slate-700">{cell}</td>
                      ))}
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </Card>

          {/* Step 3 – Variables */}
          <Card className="p-5">
            <div className="flex items-center gap-2 mb-3">
              <span className="w-6 h-6 bg-blue-600 text-white rounded-full flex items-center justify-center text-xs font-bold">3</span>
              <h3 className="text-sm font-semibold text-slate-800">Variables de decisión</h3>
            </div>
            <div className="space-y-2">
              {[
                { var: "x₁", desc: "Unidades producidas del Producto A por semana", unit: "unidades/semana" },
                { var: "x₂", desc: "Unidades producidas del Producto B por semana", unit: "unidades/semana" },
              ].map((v) => (
                <div key={v.var} className="flex items-center gap-3 p-3 bg-slate-50 rounded-lg border border-slate-200">
                  <span className="font-mono text-blue-700 font-semibold text-sm w-8">{v.var}</span>
                  <span className="flex-1 text-sm text-slate-700">{v.desc}</span>
                  <Badge color="gray">{v.unit}</Badge>
                </div>
              ))}
              <button className="text-xs text-blue-600 hover:text-blue-800 flex items-center gap-1 cursor-pointer">
                <Plus size={12} /> Agregar variable
              </button>
            </div>
          </Card>

          {/* Step 4 – Objective */}
          <Card className="p-5">
            <div className="flex items-center gap-2 mb-3">
              <span className="w-6 h-6 bg-blue-600 text-white rounded-full flex items-center justify-center text-xs font-bold">4</span>
              <h3 className="text-sm font-semibold text-slate-800">Función objetivo</h3>
            </div>
            <div className="flex items-center gap-3">
              <div className="flex rounded-lg overflow-hidden border border-slate-200">
                {(["MAX", "MIN"] as const).map((t) => (
                  <button
                    key={t}
                    onClick={() => setObjType(t)}
                    className={`px-4 py-2 text-xs font-semibold transition-colors cursor-pointer ${
                      objType === t ? "bg-blue-600 text-white" : "bg-white text-slate-600 hover:bg-slate-50"
                    }`}
                  >{t}</button>
                ))}
              </div>
              <span className="font-mono text-sm text-slate-700">Z =</span>
              <input
                defaultValue="5x₁ + 4x₂"
                className="flex-1 font-mono text-sm border border-slate-200 rounded-lg px-3 py-2 focus:outline-none focus:ring-2 focus:ring-blue-500/30"
              />
            </div>
          </Card>

          {/* Step 5 – Constraints */}
          <Card className="p-5">
            <div className="flex items-center gap-2 mb-3">
              <span className="w-6 h-6 bg-blue-600 text-white rounded-full flex items-center justify-center text-xs font-bold">5</span>
              <h3 className="text-sm font-semibold text-slate-800">Restricciones</h3>
            </div>
            <div className="overflow-x-auto">
              <table className="w-full text-xs">
                <thead>
                  <tr className="bg-slate-50 border-b border-slate-200">
                    {["Nombre", "Expresión", "Tipo", "RHS"].map((h) => (
                      <th key={h} className="px-3 py-2 text-left font-semibold text-slate-600">{h}</th>
                    ))}
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {[
                    ["Horas máquina", "6x₁ + 4x₂", "≤", "240"],
                    ["Materia prima", "4x₁ + 8x₂", "≤", "500"],
                    ["No negatividad x₁", "x₁", "≥", "0"],
                    ["No negatividad x₂", "x₂", "≥", "0"],
                  ].map((row, i) => (
                    <tr key={i} className="hover:bg-slate-50">
                      {row.map((cell, j) => (
                        <td key={j} className="px-3 py-2">
                          <span className={j === 2 ? "font-mono font-bold text-blue-700" : "font-mono text-slate-700"}>{cell}</span>
                        </td>
                      ))}
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
            <button className="mt-2 text-xs text-blue-600 hover:text-blue-800 flex items-center gap-1 cursor-pointer">
              <Plus size={12} /> Agregar restricción
            </button>
          </Card>

          {/* Step 6 – Model Preview */}
          <Card className="p-5">
            <div className="flex items-center justify-between mb-3">
              <div className="flex items-center gap-2">
                <span className="w-6 h-6 bg-blue-600 text-white rounded-full flex items-center justify-center text-xs font-bold">6</span>
                <h3 className="text-sm font-semibold text-slate-800">Modelo matemático completo</h3>
              </div>
              <Badge color="green"><CheckCircle size={11} className="mr-1" />Válido</Badge>
            </div>
            <FormulaBlock>
              {`MAX  Z = 5x₁ + 4x₂\n\nSujeto a:\n  6x₁ + 4x₂  ≤  240    (capacidad máquina)\n  4x₁ + 8x₂  ≤  500    (materia prima)\n       x₁     ≥    0    (no negatividad)\n       x₂     ≥    0    (no negatividad)`}
            </FormulaBlock>
          </Card>

          {/* Step 7 – Method */}
          <Card className="p-5">
            <div className="flex items-center gap-2 mb-3">
              <span className="w-6 h-6 bg-blue-600 text-white rounded-full flex items-center justify-center text-xs font-bold">7</span>
              <h3 className="text-sm font-semibold text-slate-800">Método de resolución</h3>
            </div>
            <div className="flex flex-wrap gap-2">
              {["Gráfico", "Simplex", "Gran M", "Dos Fases", "Software"].map((m) => (
                <button
                  key={m}
                  onClick={() => setMethod(m)}
                  className={`px-3 py-1.5 text-xs rounded-lg border transition-colors cursor-pointer ${
                    method === m ? "bg-blue-600 text-white border-blue-600" : "bg-white text-slate-600 border-slate-200 hover:bg-slate-50"
                  }`}
                >{m}</button>
              ))}
            </div>
          </Card>

          {/* Step 8 – Solution */}
          <Card className="p-5">
            <div className="flex items-center gap-2 mb-3">
              <span className="w-6 h-6 bg-emerald-600 text-white rounded-full flex items-center justify-center text-xs font-bold">8</span>
              <h3 className="text-sm font-semibold text-slate-800">Solución óptima</h3>
              <Badge color="green">Óptimo encontrado</Badge>
            </div>
            <div className="grid grid-cols-3 gap-3 mb-4">
              {[
                { label: "x₁* (Producto A)", value: "30 unidades" },
                { label: "x₂* (Producto B)", value: "15 unidades" },
                { label: "Z* (Ganancia)", value: "$210" },
              ].map((r) => (
                <div key={r.label} className="bg-emerald-50 border border-emerald-200 rounded-lg p-3 text-center">
                  <div className="text-lg font-bold text-emerald-700 font-mono">{r.value}</div>
                  <div className="text-xs text-emerald-600 mt-0.5">{r.label}</div>
                </div>
              ))}
            </div>
            <div className="bg-slate-50 rounded-lg p-3 text-xs space-y-1">
              <div className="flex justify-between"><span className="text-slate-500">Holgura restricción 1:</span><span className="font-mono text-slate-700">S₁ = 0 (activa)</span></div>
              <div className="flex justify-between"><span className="text-slate-500">Holgura restricción 2:</span><span className="font-mono text-slate-700">S₂ = 260 (inactiva)</span></div>
            </div>
          </Card>

          {/* Step 9 – Sensitivity */}
          <Card className="p-5">
            <div className="flex items-center gap-2 mb-3">
              <span className="w-6 h-6 bg-purple-600 text-white rounded-full flex items-center justify-center text-xs font-bold">9</span>
              <h3 className="text-sm font-semibold text-slate-800">Análisis de sensibilidad</h3>
            </div>
            <div className="overflow-x-auto">
              <table className="w-full text-xs">
                <thead>
                  <tr className="bg-slate-50 border-b border-slate-200">
                    {["Variable", "Coef. actual", "Rango inferior", "Rango superior"].map((h) => (
                      <th key={h} className="px-3 py-2 text-left font-semibold text-slate-600">{h}</th>
                    ))}
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {[["x₁", "5", "3.0", "∞"], ["x₂", "4", "-∞", "6.67"]].map((row, i) => (
                    <tr key={i} className="hover:bg-slate-50">
                      {row.map((cell, j) => (
                        <td key={j} className="px-3 py-2 font-mono text-slate-700">{cell}</td>
                      ))}
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </Card>
        </div>

        {/* Right Panel – AI Chat */}
        <div className="w-80 flex-shrink-0 flex flex-col">
          <AIChatPanel module="Prog. Lineal" />
        </div>
      </div>
    </div>
  );
}

// ─── Screen: Transporte ───────────────────────────────────────────────────────
function TransporteModule() {
  const [initMethod, setInitMethod] = useState("Vogel");
  const [optMethod, setOptMethod] = useState("MODI");

  const costs = [
    [2, 3, 1, 5],
    [7, 4, 3, 2],
    [6, 5, 8, 4],
  ];
  const supply = [120, 80, 60];
  const demand = [90, 70, 50, 50];

  const getCellColor = (v: number) => {
    if (v <= 2) return "bg-emerald-100 text-emerald-800";
    if (v <= 4) return "bg-amber-50 text-amber-800";
    return "bg-red-50 text-red-800";
  };

  return (
    <div className="flex-1 flex overflow-hidden">
      <div className="flex-[3] overflow-y-auto p-6 space-y-5 bg-[#f8f9fb]">
        {/* Balance Check */}
        <div className="flex items-center gap-3 px-4 py-3 bg-emerald-50 border border-emerald-200 rounded-lg">
          <CheckCircle size={16} className="text-emerald-600" />
          <span className="text-sm font-medium text-emerald-800">BALANCEADO ✓ — Oferta total: 260 = Demanda total: 260</span>
        </div>

        {/* Cost Matrix */}
        <Card className="p-5">
          <h3 className="text-sm font-semibold text-slate-800 mb-4">Matriz de costos unitarios (cij)</h3>
          <div className="overflow-x-auto">
            <table className="text-xs border-collapse">
              <thead>
                <tr>
                  <th className="w-20 px-3 py-2 bg-slate-100 border border-slate-200 text-slate-600">Origen \ Destino</th>
                  {["D1", "D2", "D3", "D4"].map((d) => (
                    <th key={d} className="px-4 py-2 bg-slate-100 border border-slate-200 text-slate-600 font-semibold">{d}</th>
                  ))}
                  <th className="px-3 py-2 bg-blue-50 border border-slate-200 text-blue-700 font-semibold">Oferta</th>
                </tr>
              </thead>
              <tbody>
                {costs.map((row, i) => (
                  <tr key={i}>
                    <td className="px-3 py-2 bg-slate-100 border border-slate-200 font-semibold text-slate-700">O{i + 1}</td>
                    {row.map((cell, j) => (
                      <td key={j} className={`px-4 py-2 border border-slate-200 font-mono font-semibold text-center ${getCellColor(cell)}`}>
                        {cell}
                      </td>
                    ))}
                    <td className="px-3 py-2 bg-blue-50 border border-slate-200 font-mono font-bold text-blue-800 text-center">{supply[i]}</td>
                  </tr>
                ))}
                <tr>
                  <td className="px-3 py-2 bg-blue-50 border border-slate-200 font-semibold text-blue-700">Demanda</td>
                  {demand.map((d, j) => (
                    <td key={j} className="px-4 py-2 bg-blue-50 border border-slate-200 font-mono font-bold text-blue-800 text-center">{d}</td>
                  ))}
                  <td className="px-3 py-2 bg-blue-100 border border-slate-200 font-mono font-bold text-blue-900 text-center">260</td>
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

        {/* Initial Method */}
        <Card className="p-5">
          <h3 className="text-sm font-semibold text-slate-800 mb-3">Método de solución inicial</h3>
          <div className="flex gap-2 mb-4">
            {["Esquina Noroeste", "Costo Mínimo", "Vogel"].map((m) => (
              <button
                key={m}
                onClick={() => setInitMethod(m)}
                className={`px-3 py-1.5 text-xs rounded-lg border transition-colors cursor-pointer ${
                  initMethod === m ? "bg-blue-600 text-white border-blue-600" : "bg-white text-slate-600 border-slate-200 hover:bg-slate-50"
                }`}
              >{m}</button>
            ))}
          </div>
          <div className="bg-amber-50 border border-amber-200 rounded-lg px-3 py-2 text-xs text-amber-800 flex items-center gap-2">
            <Info size={13} />
            Método {initMethod}: generalmente da la mejor solución inicial. Costo total inicial: <strong>$470</strong>
          </div>
        </Card>

        {/* Optimal Method */}
        <Card className="p-5">
          <h3 className="text-sm font-semibold text-slate-800 mb-3">Método de optimización</h3>
          <div className="flex gap-2 mb-4">
            {["MODI", "Stepping Stone"].map((m) => (
              <button
                key={m}
                onClick={() => setOptMethod(m)}
                className={`px-3 py-1.5 text-xs rounded-lg border transition-colors cursor-pointer ${
                  optMethod === m ? "bg-purple-600 text-white border-purple-600" : "bg-white text-slate-600 border-slate-200 hover:bg-slate-50"
                }`}
              >{m}</button>
            ))}
          </div>
          <div className="p-4 bg-emerald-50 border border-emerald-200 rounded-lg">
            <div className="flex items-center justify-between mb-2">
              <span className="text-sm font-semibold text-emerald-800">Solución óptima encontrada</span>
              <Badge color="green">Iteración 3</Badge>
            </div>
            <div className="text-2xl font-bold font-mono text-emerald-700">Costo mínimo: $380</div>
            <div className="text-xs text-emerald-600 mt-1">Ahorro vs. solución inicial: $90 (19.1%)</div>
          </div>
        </Card>
      </div>

      <div className="w-80 flex-shrink-0 flex flex-col">
        <AIChatPanel module="Transporte" />
      </div>
    </div>
  );
}

// ─── Screen: Redes ────────────────────────────────────────────────────────────
function RedesModule() {
  const [activeModel, setActiveModel] = useState("Ruta más corta");
  const models = ["Ruta más corta", "Árbol expansión mínima", "Flujo máximo", "Flujo costo mínimo", "Asignación"];

  const nodes = [
    { id: "A", x: 80, y: 120, type: "source" },
    { id: "B", x: 220, y: 60, type: "intermediate" },
    { id: "C", x: 220, y: 180, type: "intermediate" },
    { id: "D", x: 360, y: 60, type: "intermediate" },
    { id: "E", x: 360, y: 180, type: "intermediate" },
    { id: "F", x: 500, y: 120, type: "sink" },
  ];

  const arcs = [
    { from: "A", to: "B", weight: 4 }, { from: "A", to: "C", weight: 2 },
    { from: "B", to: "D", weight: 3 }, { from: "B", to: "E", weight: 6 },
    { from: "C", to: "B", weight: 1 }, { from: "C", to: "E", weight: 5 },
    { from: "D", to: "F", weight: 2 }, { from: "E", to: "F", weight: 3 },
  ];

  const optimalPath = ["A", "C", "B", "D", "F"];

  const nodeById = (id: string) => nodes.find((n) => n.id === id)!;

  const isOptimal = (from: string, to: string) => {
    for (let i = 0; i < optimalPath.length - 1; i++) {
      if (optimalPath[i] === from && optimalPath[i + 1] === to) return true;
    }
    return false;
  };

  const nodeColor = (type: string) => {
    if (type === "source") return "#3b82f6";
    if (type === "sink") return "#10b981";
    return "#64748b";
  };

  return (
    <div className="flex-1 flex overflow-hidden">
      <div className="flex-[3] overflow-y-auto p-6 space-y-5 bg-[#f8f9fb]">
        {/* Model Selector */}
        <div className="flex flex-wrap gap-2">
          {models.map((m) => (
            <button
              key={m}
              onClick={() => setActiveModel(m)}
              className={`px-3 py-1.5 text-xs rounded-lg border transition-colors cursor-pointer ${
                activeModel === m ? "bg-blue-600 text-white border-blue-600" : "bg-white text-slate-600 border-slate-200 hover:bg-slate-50"
              }`}
            >{m}</button>
          ))}
        </div>

        {/* Graph Canvas */}
        <Card className="p-5">
          <h3 className="text-sm font-semibold text-slate-800 mb-4">Grafo de red — {activeModel}</h3>
          <div className="bg-slate-950 rounded-xl p-4" style={{ height: 260 }}>
            <svg width="100%" height="100%" viewBox="0 0 580 240">
              {/* Arcs */}
              {arcs.map((arc) => {
                const f = nodeById(arc.from);
                const t = nodeById(arc.to);
                const optimal = isOptimal(arc.from, arc.to);
                const mx = (f.x + t.x) / 2;
                const my = (f.y + t.y) / 2;
                return (
                  <g key={`${arc.from}-${arc.to}`}>
                    <line
                      x1={f.x} y1={f.y} x2={t.x} y2={t.y}
                      stroke={optimal ? "#10b981" : "#334155"}
                      strokeWidth={optimal ? 2.5 : 1.5}
                      markerEnd="url(#arrow)"
                    />
                    <circle cx={mx} cy={my} r={10} fill={optimal ? "#10b981" : "#1e293b"} />
                    <text x={mx} y={my + 4} textAnchor="middle" fontSize="9" fill={optimal ? "#fff" : "#94a3b8"} fontFamily="JetBrains Mono, monospace" fontWeight="600">
                      {arc.weight}
                    </text>
                  </g>
                );
              })}
              {/* Arrow marker */}
              <defs>
                <marker id="arrow" markerWidth="6" markerHeight="6" refX="5" refY="3" orient="auto">
                  <path d="M0,0 L0,6 L6,3 z" fill="#475569" />
                </marker>
              </defs>
              {/* Nodes */}
              {nodes.map((n) => (
                <g key={n.id}>
                  <circle cx={n.x} cy={n.y} r={20} fill={nodeColor(n.type)} stroke={optimalPath.includes(n.id) ? "#10b981" : "transparent"} strokeWidth={2} />
                  <text x={n.x} y={n.y + 5} textAnchor="middle" fontSize="13" fill="#fff" fontFamily="Inter, sans-serif" fontWeight="700">{n.id}</text>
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

        {/* Stats */}
        <div className="grid grid-cols-4 gap-3">
          {[
            { label: "Nodos totales", value: "6" },
            { label: "Arcos totales", value: "8" },
            { label: "Ruta óptima", value: "A→C→B→D→F" },
            { label: "Distancia mínima", value: "10" },
          ].map((s) => (
            <Card key={s.label} className="p-3 text-center">
              <div className="text-base font-bold font-mono text-blue-700">{s.value}</div>
              <div className="text-[11px] text-slate-500 mt-0.5">{s.label}</div>
            </Card>
          ))}
        </div>

        {/* Algorithm Trace */}
        <Card className="p-5">
          <h3 className="text-sm font-semibold text-slate-800 mb-3">Traza del algoritmo de Dijkstra</h3>
          <div className="overflow-x-auto">
            <table className="w-full text-xs">
              <thead>
                <tr className="bg-slate-50 border-b border-slate-200">
                  {["Iter.", "Nodo visitado", "d(A)", "d(B)", "d(C)", "d(D)", "d(E)", "d(F)"].map((h) => (
                    <th key={h} className="px-3 py-2 text-left font-semibold text-slate-600">{h}</th>
                  ))}
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {[
                  ["0", "A", "0", "∞", "∞", "∞", "∞", "∞"],
                  ["1", "A", "0", "4", "2", "∞", "∞", "∞"],
                  ["2", "C", "0", "3", "2", "∞", "7", "∞"],
                  ["3", "B", "0", "3", "2", "6", "7", "∞"],
                  ["4", "D", "0", "3", "2", "6", "7", "8"],
                  ["5", "F", "0", "3", "2", "6", "7", "8"],
                ].map((row, i) => (
                  <tr key={i} className={`hover:bg-slate-50 ${i === 5 ? "bg-emerald-50" : ""}`}>
                    {row.map((cell, j) => (
                      <td key={j} className={`px-3 py-2 font-mono ${j === 7 && i === 5 ? "font-bold text-emerald-700" : "text-slate-700"}`}>{cell}</td>
                    ))}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </Card>
      </div>

      <div className="w-80 flex-shrink-0 flex flex-col">
        <AIChatPanel module="Redes" />
      </div>
    </div>
  );
}

// ─── Screen: ILP ──────────────────────────────────────────────────────────────
function ILPModule() {
  return (
    <div className="flex-1 flex overflow-hidden">
      <div className="flex-[3] overflow-y-auto p-6 space-y-5 bg-[#f8f9fb]">
        {/* Variable Types */}
        <Card className="p-5">
          <h3 className="text-sm font-semibold text-slate-800 mb-4">Tipos de variables de decisión</h3>
          <div className="space-y-3">
            {[
              { var: "x₁", type: "Integer", desc: "Unidades producidas de A", justification: "No se pueden producir fracciones de unidades físicas" },
              { var: "x₂", type: "Integer", desc: "Unidades producidas de B", justification: "Restricción de integralidad física" },
              { var: "y₁", type: "Binary", desc: "¿Se activa la planta 1?", justification: "Decisión binaria: sí (1) o no (0) activa la planta" },
              { var: "y₂", type: "Binary", desc: "¿Se activa la planta 2?", justification: "Decisión binaria: sí (1) o no (0) activa la planta" },
            ].map((v) => (
              <div key={v.var} className="p-3 bg-slate-50 border border-slate-200 rounded-lg">
                <div className="flex items-center gap-3 mb-2">
                  <span className="font-mono text-blue-700 font-bold w-8">{v.var}</span>
                  <Badge color={v.type === "Binary" ? "purple" : "blue"}>{v.type}</Badge>
                  <span className="text-sm text-slate-700">{v.desc}</span>
                </div>
                <div className="text-xs text-slate-500 ml-11 italic">{v.justification}</div>
              </div>
            ))}
          </div>
        </Card>

        {/* B&B Tree */}
        <Card className="p-5">
          <h3 className="text-sm font-semibold text-slate-800 mb-4">Árbol Branch & Bound</h3>
          <div className="bg-slate-950 rounded-xl p-4" style={{ height: 280 }}>
            <svg width="100%" height="100%" viewBox="0 0 600 260">
              {/* Edges */}
              {[
                [300, 40, 160, 120], [300, 40, 440, 120],
                [160, 120, 80, 200], [160, 120, 240, 200],
                [440, 120, 360, 200], [440, 120, 520, 200],
              ].map(([x1, y1, x2, y2], i) => (
                <line key={i} x1={x1} y1={y1} x2={x2} y2={y2} stroke="#334155" strokeWidth="1.5" />
              ))}
              {/* Nodes */}
              {[
                { x: 300, y: 40, label: "Z=47.5", sub: "LP Relax.", color: "#3b82f6", status: "" },
                { x: 160, y: 120, label: "Z=45.2", sub: "x₁≤4", color: "#3b82f6", status: "" },
                { x: 440, y: 120, label: "Infact.", sub: "x₁≥5", color: "#ef4444", status: "×" },
                { x: 80, y: 200, label: "Z=44", sub: "x₂≤3", color: "#10b981", status: "★" },
                { x: 240, y: 200, label: "Z=43.8", sub: "x₂≥4", color: "#3b82f6", status: "" },
                { x: 360, y: 200, label: "Infact.", sub: "", color: "#ef4444", status: "×" },
                { x: 520, y: 200, label: "Infact.", sub: "", color: "#ef4444", status: "×" },
              ].map((n, i) => (
                <g key={i}>
                  <rect x={n.x - 48} y={n.y - 22} width={96} height={44} rx={6} fill={n.color} opacity={0.15} stroke={n.color} strokeWidth={1.5} />
                  <text x={n.x} y={n.y - 6} textAnchor="middle" fontSize="10" fill={n.color} fontWeight="700" fontFamily="JetBrains Mono, monospace">{n.label}</text>
                  <text x={n.x} y={n.y + 8} textAnchor="middle" fontSize="9" fill="#94a3b8" fontFamily="Inter, sans-serif">{n.sub}</text>
                  {n.status && <text x={n.x} y={n.y + 18} textAnchor="middle" fontSize="11" fill={n.color}>{n.status}</text>}
                </g>
              ))}
            </svg>
          </div>
          <div className="mt-3 flex items-center gap-4 text-xs">
            <span className="flex items-center gap-1.5"><span className="w-3 h-3 rounded bg-blue-100 border border-blue-400 inline-block" />Activo</span>
            <span className="flex items-center gap-1.5"><span className="w-3 h-3 rounded bg-emerald-100 border border-emerald-400 inline-block" />Óptimo entero ★</span>
            <span className="flex items-center gap-1.5"><span className="w-3 h-3 rounded bg-red-100 border border-red-400 inline-block" />Infactible ×</span>
          </div>
        </Card>

        {/* Comparison */}
        <Card className="p-5">
          <h3 className="text-sm font-semibold text-slate-800 mb-3">Comparación: ILP vs. Relajación LP</h3>
          <div className="grid grid-cols-2 gap-4">
            <div className="p-4 bg-blue-50 border border-blue-200 rounded-lg">
              <div className="text-xs font-semibold text-blue-600 mb-2">Relajación LP</div>
              <div className="text-2xl font-bold font-mono text-blue-700">Z = 47.5</div>
              <div className="text-xs text-blue-600 mt-1">x₁ = 4.5, x₂ = 3.75</div>
            </div>
            <div className="p-4 bg-emerald-50 border border-emerald-200 rounded-lg">
              <div className="text-xs font-semibold text-emerald-600 mb-2">Solución Entera Óptima</div>
              <div className="text-2xl font-bold font-mono text-emerald-700">Z = 44</div>
              <div className="text-xs text-emerald-600 mt-1">x₁ = 4, x₂ = 3 (enteros)</div>
            </div>
          </div>
          <div className="mt-3 px-3 py-2 bg-amber-50 border border-amber-200 rounded-lg text-xs text-amber-800">
            Brecha de optimalidad (Gap): <strong>7.37%</strong> — diferencia entre relajación LP y solución entera óptima
          </div>
        </Card>
      </div>

      <div className="w-80 flex-shrink-0 flex flex-col">
        <AIChatPanel module="PL Entera" />
      </div>
    </div>
  );
}

// ─── Screen: Dinámica ─────────────────────────────────────────────────────────
function DinamicaModule() {
  const [stages, setStages] = useState(4);

  const dpTable = [
    ["-", "0", "1", "2", "3", "4", "5"],
    ["E4", "0", "4", "4", "4", "4", "4"],
    ["E3", "0", "3", "6", "6", "7", "7"],
    ["E2", "0", "2", "5", "7", "8", "9"],
    ["E1", "0", "1", "4", "6", "8", "9"],
  ];

  const optimalCells = [
    [1, 1], [2, 2], [3, 3], [4, 4],
  ];

  const isOptimalCell = (r: number, c: number) =>
    optimalCells.some(([or, oc]) => or === r && oc === c);

  return (
    <div className="flex-1 flex overflow-hidden">
      <div className="flex-[3] overflow-y-auto p-6 space-y-5 bg-[#f8f9fb]">
        {/* Problem Structure */}
        <Card className="p-5">
          <h3 className="text-sm font-semibold text-slate-800 mb-4">Estructura del problema</h3>
          <div className="grid grid-cols-3 gap-4">
            <div>
              <label className="text-xs text-slate-500 mb-2 block">Número de etapas (N)</label>
              <div className="flex items-center gap-3">
                <input
                  type="range" min={2} max={10} value={stages}
                  onChange={(e) => setStages(Number(e.target.value))}
                  className="flex-1 accent-blue-600"
                />
                <span className="text-sm font-bold text-blue-700 w-6 text-center">{stages}</span>
              </div>
            </div>
            <div>
              <label className="text-xs text-slate-500 mb-2 block">Estados por etapa</label>
              <input defaultValue="6" className="w-full text-sm border border-slate-200 rounded-lg px-3 py-2 focus:outline-none focus:ring-2 focus:ring-blue-500/30" />
            </div>
            <div>
              <label className="text-xs text-slate-500 mb-2 block">Decisiones por estado</label>
              <input defaultValue="4" className="w-full text-sm border border-slate-200 rounded-lg px-3 py-2 focus:outline-none focus:ring-2 focus:ring-blue-500/30" />
            </div>
          </div>
        </Card>

        {/* Recursive Function */}
        <Card className="p-5">
          <h3 className="text-sm font-semibold text-slate-800 mb-3">Función de recursión</h3>
          <FormulaBlock>
            {`Etapa t, Estado s:\n\nf*ₜ(sₜ) = MAX { rₜ(sₜ, dₜ) + f*ₜ₊₁(sₜ₊₁) }\n            dₜ\n\nCondición de frontera:\n  f*ₙ₊₁(sₙ₊₁) = 0  para todo estado terminal\n\nTransición de estado:\n  sₜ₊₁ = T(sₜ, dₜ)  (función de transición)`}
          </FormulaBlock>
        </Card>

        {/* DP Table */}
        <Card className="p-5">
          <h3 className="text-sm font-semibold text-slate-800 mb-4">Tabla de programación dinámica (f*)</h3>
          <div className="overflow-x-auto">
            <table className="text-xs border-collapse">
              <thead>
                <tr>
                  {dpTable[0].map((h, j) => (
                    <th key={j} className={`px-4 py-2 border border-slate-200 font-semibold ${j === 0 ? "bg-slate-100 text-slate-600" : "bg-blue-50 text-blue-700"}`}>
                      {j === 0 ? "Etapa/Estado" : `s=${h}`}
                    </th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {dpTable.slice(1).map((row, i) => (
                  <tr key={i}>
                    {row.map((cell, j) => (
                      <td
                        key={j}
                        className={`px-4 py-2 border border-slate-200 font-mono text-center font-medium ${
                          j === 0 ? "bg-slate-100 font-semibold text-slate-700" :
                          isOptimalCell(i + 1, j) ? "bg-emerald-100 text-emerald-800 font-bold" :
                          "text-slate-700"
                        }`}
                      >
                        {cell}
                      </td>
                    ))}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <div className="mt-2 text-xs text-slate-500 flex items-center gap-2">
            <span className="w-3 h-3 rounded bg-emerald-100 border border-emerald-300 inline-block" />
            Celdas de la política óptima (camino óptimo retroactivo)
          </div>
        </Card>

        {/* Policy */}
        <Card className="p-5">
          <h3 className="text-sm font-semibold text-slate-800 mb-3">Política óptima</h3>
          <div className="flex items-center gap-3 mb-3">
            {["E1: d*=1", "E2: d*=2", "E3: d*=3", "E4: d*=4"].map((p, i) => (
              <div key={i} className="flex items-center gap-2">
                <div className="px-3 py-2 bg-emerald-100 border border-emerald-300 rounded-lg text-xs font-mono font-semibold text-emerald-800">{p}</div>
                {i < 3 && <ArrowRight size={14} className="text-slate-400" />}
              </div>
            ))}
          </div>
          <div className="px-3 py-2 bg-blue-50 border border-blue-200 rounded-lg text-xs text-blue-800">
            Valor óptimo total: <strong className="font-mono">f*₁(5) = 9</strong> — la política óptima asigna recursos de forma que se maximiza el retorno acumulado en las 4 etapas.
          </div>
        </Card>
      </div>

      <div className="w-80 flex-shrink-0 flex flex-col">
        <AIChatPanel module="Prog. Dinámica" />
      </div>
    </div>
  );
}

// ─── Screen: Inventarios ──────────────────────────────────────────────────────
function InventariosModule() {
  const [activeTab, setActiveTab] = useState("EOQ Básico");
  const tabs = ["EOQ Básico", "EOQ Descuentos", "EOQ Faltantes", "Producción Económica", "Punto Reorden"];

  const D = 1200, S = 150, H = 8, C = 25, L = 0.5;
  const Qstar = Math.sqrt((2 * D * S) / H);
  const TCstar = (D / Qstar) * S + (Qstar / 2) * H;
  const N = D / Qstar;
  const T = Qstar / D;
  const dDaily = D / 365;
  const R = dDaily * L * 365;

  return (
    <div className="flex-1 flex overflow-hidden">
      <div className="flex-[3] overflow-y-auto p-6 space-y-5 bg-[#f8f9fb]">
        {/* Sub-tabs */}
        <div className="flex gap-2 flex-wrap">
          {tabs.map((t) => (
            <button
              key={t}
              onClick={() => setActiveTab(t)}
              className={`px-3 py-1.5 text-xs rounded-lg border transition-colors cursor-pointer ${
                activeTab === t ? "bg-blue-600 text-white border-blue-600" : "bg-white text-slate-600 border-slate-200 hover:bg-slate-50"
              }`}
            >{t}</button>
          ))}
        </div>

        {/* Parameters */}
        <Card className="p-5">
          <h3 className="text-sm font-semibold text-slate-800 mb-4">Parámetros del modelo EOQ</h3>
          <div className="grid grid-cols-2 gap-4">
            {[
              { label: "Demanda anual (D)", value: `${D}`, unit: "unidades/año", icon: "D" },
              { label: "Costo de orden (S)", value: `$${S}`, unit: "por pedido", icon: "S" },
              { label: "Costo de mantenimiento (H)", value: `$${H}`, unit: "unidad/año", icon: "H" },
              { label: "Precio unitario (C)", value: `$${C}`, unit: "por unidad", icon: "C" },
              { label: "Tiempo de entrega (L)", value: `${L}`, unit: "meses", icon: "L" },
            ].map((p) => (
              <div key={p.label} className="flex items-center gap-3 p-3 bg-slate-50 rounded-lg border border-slate-200">
                <span className="w-8 h-8 rounded-lg bg-blue-100 text-blue-700 font-mono font-bold text-sm flex items-center justify-center flex-shrink-0">{p.icon}</span>
                <div className="flex-1">
                  <div className="text-xs text-slate-500">{p.label}</div>
                  <div className="text-sm font-bold font-mono text-slate-900">{p.value} <span className="text-xs font-normal text-slate-500">{p.unit}</span></div>
                </div>
              </div>
            ))}
          </div>
        </Card>

        {/* Checklist */}
        <Card className="p-5">
          <h3 className="text-sm font-semibold text-slate-800 mb-3">Verificación de supuestos EOQ</h3>
          <div className="space-y-2">
            {[
              ["Demanda constante y conocida", true],
              ["Tiempo de entrega constante", true],
              ["Costo de orden independiente del tamaño", true],
              ["No se permiten faltantes (backorders)", true],
              ["Precio unitario constante (sin descuentos)", false],
            ].map(([label, ok]) => (
              <div key={String(label)} className={`flex items-center gap-3 px-3 py-2 rounded-lg ${ok ? "bg-emerald-50 border border-emerald-200" : "bg-amber-50 border border-amber-200"}`}>
                {ok ? <CheckCircle size={14} className="text-emerald-600" /> : <AlertCircle size={14} className="text-amber-600" />}
                <span className="text-xs text-slate-700">{String(label)}</span>
                {!ok && <Badge color="amber">Revisar</Badge>}
              </div>
            ))}
          </div>
        </Card>

        {/* Results */}
        <Card className="p-5">
          <h3 className="text-sm font-semibold text-slate-800 mb-4">Resultados calculados</h3>
          <FormulaBlock>
            {`Q* = √(2DS/H) = √(2 × ${D} × ${S} / ${H}) = ${Qstar.toFixed(1)} unidades\n\nTC* = (D/Q*)·S + (Q*/2)·H = $${TCstar.toFixed(2)}/año\n\nN  = D/Q* = ${N.toFixed(1)} órdenes/año\n\nT  = Q*/D = ${(T * 12).toFixed(2)} meses entre órdenes\n\nR  = d × L = ${dDaily.toFixed(2)} u/día × ${(L * 30).toFixed(0)} días = ${R.toFixed(1)} unidades`}
          </FormulaBlock>
          <div className="grid grid-cols-3 gap-3 mt-4">
            {[
              { label: "Cantidad óptima Q*", value: `${Qstar.toFixed(0)} u` },
              { label: "Costo total anual", value: `$${TCstar.toFixed(0)}` },
              { label: "Punto de reorden R", value: `${R.toFixed(0)} u` },
            ].map((r) => (
              <div key={r.label} className="p-3 bg-blue-50 border border-blue-200 rounded-lg text-center">
                <div className="text-lg font-bold font-mono text-blue-700">{r.value}</div>
                <div className="text-[11px] text-blue-600 mt-0.5">{r.label}</div>
              </div>
            ))}
          </div>
        </Card>

        {/* Sawtooth diagram (simplified) */}
        <Card className="p-5">
          <h3 className="text-sm font-semibold text-slate-800 mb-4">Gráfico de nivel de inventario</h3>
          <div className="bg-slate-50 rounded-xl p-4">
            <svg width="100%" height="140" viewBox="0 0 560 140">
              <line x1="30" y1="10" x2="30" y2="120" stroke="#cbd5e1" strokeWidth="1" />
              <line x1="30" y1="120" x2="540" y2="120" stroke="#cbd5e1" strokeWidth="1" />
              {[0, 1, 2, 3].map((i) => {
                const x1 = 30 + i * 130;
                const x2 = x1 + 130;
                return (
                  <g key={i}>
                    <polygon
                      points={`${x1},10 ${x2},120 ${x1},120`}
                      fill={i % 2 === 0 ? "#dbeafe" : "#ede9fe"}
                      stroke={i % 2 === 0 ? "#3b82f6" : "#8b5cf6"}
                      strokeWidth="1.5"
                    />
                    <line x1={x2} y1="10" x2={x2} y2="120" stroke="#3b82f6" strokeWidth="1.5" strokeDasharray="4,2" />
                  </g>
                );
              })}
              <line x1="30" y1="65" x2="540" y2="65" stroke="#10b981" strokeWidth="1" strokeDasharray="6,3" />
              <text x="545" y="68" fontSize="9" fill="#10b981" fontFamily="JetBrains Mono, monospace">R={R.toFixed(0)}</text>
              <text x="8" y="14" fontSize="9" fill="#3b82f6" fontFamily="JetBrains Mono, monospace">Q*</text>
              <text x="8" y="124" fontSize="9" fill="#64748b" fontFamily="Inter, sans-serif">0</text>
            </svg>
          </div>
        </Card>
      </div>

      <div className="w-80 flex-shrink-0 flex flex-col">
        <AIChatPanel module="Inventarios" />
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

  function send(text: string) {
    if (!text.trim()) return;
    const aiReplies = [
      "Entiendo tu pregunta. Antes de orientarte, dime: ¿ya identificaste cuál es la variable que controla el decisor en este problema? Eso nos ayudará a definir el tipo de modelo.",
      "Interesante planteamiento. ¿Puedes contarme qué restricciones físicas o de recursos limitan tu problema? Eso determinará si es LP, transporte, o un problema de redes.",
      "Bien. Detecté palabras clave que sugieren un modelo de **Programación Lineal**. ¿Tienes una función objetivo lineal y restricciones lineales? ¿Cuáles son las unidades de tus variables?",
      "Parece un problema de inventario. ¿La demanda es constante y conocida? ¿El tiempo de entrega es determinístico? Si es así, el modelo EOQ podría aplicar.",
    ];
    const now = new Date();
    const time = `${now.getHours()}:${String(now.getMinutes()).padStart(2, "0")}`;
    setMessages((m) => [
      ...m,
      { role: "user", text, time },
      { role: "ai", text: aiReplies[Math.floor(Math.random() * aiReplies.length)], time },
    ]);
    setInput("");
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
                <div className={`px-4 py-3 rounded-2xl text-sm leading-relaxed ${
                  m.role === "ai"
                    ? "bg-white border border-slate-200 text-slate-800 shadow-sm rounded-tl-sm"
                    : "bg-blue-600 text-white rounded-tr-sm"
                }`}>
                  {m.text}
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
  const rows = [
    { id: 1, date: "2026-06-20", module: "Prog. Lineal", objective: "Validar modelo de mezcla", prompt: "¿Están bien definidas mis variables?", summary: "IA identificó que x₁ y x₂ estaban mal dimensionadas", analysis: "Grupal (4 estudiantes)", correction: "Redefinición de unidades a unidades/semana", validation: "Modelo correcto post-corrección", status: "Completo" },
    { id: 2, date: "2026-06-21", module: "Transporte", objective: "Verificar balance oferta-demanda", prompt: "¿Está balanceado mi problema?", summary: "Detectó desequilibrio: oferta 260 ≠ demanda 250", analysis: "Individual", correction: "Se agregó destino ficticio con demanda 10", validation: "Balance verificado, solución inicial válida", status: "Completo" },
    { id: 3, date: "2026-06-23", module: "Prog. Dinámica", objective: "Definir etapas y estados", prompt: "¿Cómo definir las etapas del problema?", summary: "IA cuestionó si las decisiones son secuenciales", analysis: "Grupal (3 estudiantes)", correction: "Redefinición de etapas como períodos semanales", validation: "Pendiente de completar tabla DP", status: "En progreso" },
    { id: 4, date: "2026-06-24", module: "Inventarios", objective: "Calcular EOQ con descuentos", prompt: "¿Cuándo aplica EOQ con descuentos?", summary: "IA explicó que con 3 rangos de precio se evalúan 3 Q*", analysis: "Individual", correction: "Se identificó el rango de precio correcto", validation: "Q* = 212 unidades validado", status: "Completo" },
    { id: 5, date: "2026-06-25", module: "PL Entera", objective: "Branch & Bound primer nodo", prompt: "¿Cómo ramificar en B&B?", summary: "IA orientó sobre criterio de selección de variable fraccional", analysis: "Grupal (4 estudiantes)", correction: "Pendiente", validation: "Pendiente", status: "Pendiente" },
  ];

  const stats = [
    { label: "Interacciones totales", value: "47" },
    { label: "Correcciones realizadas", value: "23" },
    { label: "Validaciones exitosas", value: "31" },
  ];

  return (
    <div className="flex-1 overflow-y-auto p-6 bg-[#f8f9fb] space-y-5">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h2 className="text-lg font-bold text-slate-900">Registro de Interacciones con IA</h2>
          <p className="text-sm text-slate-500">Historial de sesiones socráticas y validaciones</p>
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

      {/* Stats */}
      <div className="grid grid-cols-3 gap-4">
        {stats.map((s) => (
          <Card key={s.label} className="p-4 text-center">
            <div className="text-2xl font-bold text-blue-700 font-mono">{s.value}</div>
            <div className="text-xs text-slate-500 mt-1">{s.label}</div>
          </Card>
        ))}
      </div>

      {/* Table */}
      <Card className="overflow-hidden">
        <div className="overflow-x-auto">
          <table className="w-full text-xs">
            <thead>
              <tr className="bg-slate-50 border-b border-slate-200">
                {["#", "Fecha", "Módulo", "Objetivo", "Prompt usado", "Resumen IA", "Análisis grupal", "Corrección", "Validación", "Estado"].map((h) => (
                  <th key={h} className="px-3 py-3 text-left font-semibold text-slate-600 whitespace-nowrap">{h}</th>
                ))}
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {rows.map((r) => (
                <tr key={r.id} className="hover:bg-slate-50 transition-colors">
                  <td className="px-3 py-3 text-slate-500 font-mono">{r.id}</td>
                  <td className="px-3 py-3 text-slate-700 whitespace-nowrap">{r.date}</td>
                  <td className="px-3 py-3"><Badge color="blue">{r.module}</Badge></td>
                  <td className="px-3 py-3 text-slate-700 max-w-[140px] truncate" title={r.objective}>{r.objective}</td>
                  <td className="px-3 py-3 text-slate-600 italic max-w-[160px] truncate" title={r.prompt}>"{r.prompt}"</td>
                  <td className="px-3 py-3 text-slate-700 max-w-[180px] truncate" title={r.summary}>{r.summary}</td>
                  <td className="px-3 py-3 text-slate-600">{r.analysis}</td>
                  <td className="px-3 py-3 text-slate-700 max-w-[140px] truncate" title={r.correction}>{r.correction}</td>
                  <td className="px-3 py-3 text-slate-700 max-w-[140px] truncate" title={r.validation}>{r.validation}</td>
                  <td className="px-3 py-3">
                    <Badge color={r.status === "Completo" ? "green" : r.status === "En progreso" ? "blue" : "gray"}>
                      {r.status}
                    </Badge>
                  </td>
                </tr>
              ))}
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
              className={`px-3 py-2 text-xs rounded-lg border transition-colors cursor-pointer whitespace-nowrap ${
                filter === m ? "bg-blue-600 text-white border-blue-600" : "bg-white text-slate-600 border-slate-200 hover:bg-slate-50"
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
  const [step, setStep] = useState(1);
  const [text, setText] = useState("");
  const [selected, setSelected] = useState("");

  const models = [
    { id: "lp", name: "Programación Lineal", desc: "Variables continuas, función objetivo lineal, restricciones lineales", keywords: ["producir", "mezcla", "maximizar", "minimizar", "horas", "recursos"], color: "blue" },
    { id: "transporte", name: "Transporte", desc: "Distribución de bienes desde orígenes a destinos con costo mínimo", keywords: ["distribución", "origen", "destino", "costo unitario", "oferta", "demanda"], color: "purple" },
    { id: "redes", name: "Redes y Flujos", desc: "Problemas en grafos: ruta mínima, flujo máximo, árbol de expansión", keywords: ["nodos", "arcos", "ruta", "flujo", "red", "grafo"], color: "amber" },
    { id: "ilp", name: "PL Entera (ILP)", desc: "Variables enteras o binarias, decisiones sí/no, selección de proyectos", keywords: ["entero", "binario", "selección", "sí o no", "proyecto", "mochila"], color: "red" },
    { id: "dinamica", name: "Prog. Dinámica", desc: "Problemas secuenciales en etapas con recursión hacia adelante/atrás", keywords: ["etapas", "secuencial", "política", "recursivo", "periodo"], color: "green" },
    { id: "inventarios", name: "Inventarios", desc: "EOQ, punto de reorden, gestión de stock con demanda conocida", keywords: ["inventario", "stock", "pedido", "almacén", "reorden", "EOQ"], color: "blue" },
  ];

  const colorBg: Record<string, string> = {
    blue: "border-blue-300 bg-blue-50", purple: "border-purple-300 bg-purple-50",
    amber: "border-amber-300 bg-amber-50", red: "border-red-300 bg-red-50",
    green: "border-emerald-300 bg-emerald-50",
  };

  const steps = ["Enunciado", "Tipo de modelo", "Parámetros", "Confirmar"];

  return (
    <div className="flex-1 overflow-y-auto p-8 bg-[#f8f9fb]">
      {/* Stepper */}
      <div className="max-w-3xl mx-auto">
        <div className="flex items-center gap-0 mb-8">
          {steps.map((s, i) => (
            <div key={s} className="flex items-center flex-1">
              <div className={`flex items-center gap-2 ${i < step - 1 ? "opacity-50" : ""}`}>
                <div className={`w-7 h-7 rounded-full flex items-center justify-center text-xs font-bold flex-shrink-0 ${i + 1 === step ? "bg-blue-600 text-white" : i + 1 < step ? "bg-emerald-500 text-white" : "bg-slate-200 text-slate-500"}`}>
                  {i + 1 < step ? <CheckCircle size={14} /> : i + 1}
                </div>
                <span className={`text-xs font-medium whitespace-nowrap ${i + 1 === step ? "text-blue-700" : "text-slate-500"}`}>{s}</span>
              </div>
              {i < steps.length - 1 && <div className={`flex-1 h-px mx-3 ${i + 1 < step ? "bg-emerald-400" : "bg-slate-200"}`} />}
            </div>
          ))}
        </div>

        {/* Step 1 */}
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
            <div className="flex justify-end mt-4">
              <button
                onClick={() => setStep(2)}
                disabled={text.length < 20}
                className="px-5 py-2.5 bg-blue-600 hover:bg-blue-700 disabled:opacity-40 text-white text-sm font-medium rounded-lg transition-colors cursor-pointer flex items-center gap-2"
              >
                Analizar con IA <ArrowRight size={14} />
              </button>
            </div>
          </Card>
        )}

        {/* Step 2 */}
        {step === 2 && (
          <div className="space-y-4">
            <Card className="p-4 border-blue-200 bg-blue-50">
              <div className="flex items-center gap-2 mb-2">
                <Zap size={15} className="text-blue-600" />
                <span className="text-sm font-semibold text-blue-800">Análisis de IA</span>
                <Badge color="blue">Confianza: 92%</Badge>
              </div>
              <p className="text-xs text-blue-700">He detectado que tu problema involucra múltiples recursos (horas máquina y materia prima) y una función objetivo lineal para maximizar ganancia. Esto corresponde más probablemente a <strong>Programación Lineal</strong>. Confirma o elige otro modelo:</p>
            </Card>
            <div className="grid grid-cols-2 gap-3">
              {models.map((m) => (
                <button
                  key={m.id}
                  onClick={() => setSelected(m.id)}
                  className={`p-4 border-2 rounded-xl text-left transition-all cursor-pointer ${
                    selected === m.id ? colorBg[m.color] : "border-slate-200 bg-white hover:border-slate-300"
                  } ${m.id === "lp" ? `${colorBg[m.color]} border-2` : ""}`}
                >
                  <div className="flex items-center justify-between mb-1">
                    <span className="text-sm font-semibold text-slate-800">{m.name}</span>
                    {m.id === "lp" && <Badge color="blue">Sugerido</Badge>}
                    {selected === m.id && m.id !== "lp" && <CheckCircle size={15} className="text-emerald-600" />}
                  </div>
                  <p className="text-xs text-slate-500">{m.desc}</p>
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

        {/* Step 3 */}
        {step === 3 && (
          <Card className="p-6">
            <h2 className="text-base font-semibold text-slate-800 mb-2">Paso 3: Parámetros extraídos</h2>
            <p className="text-xs text-slate-500 mb-4">La IA ha identificado estos parámetros del enunciado. Verifica y ajusta si es necesario.</p>
            <div className="overflow-x-auto">
              <table className="w-full text-xs">
                <thead>
                  <tr className="bg-slate-50 border-b border-slate-200">
                    {["Parámetro", "Valor extraído", "Unidad", "¿Correcto?"].map((h) => (
                      <th key={h} className="px-3 py-2 text-left font-semibold text-slate-600">{h}</th>
                    ))}
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {[
                    ["Ganancia Producto A (c₁)", "5", "$/unidad", "✓"],
                    ["Ganancia Producto B (c₂)", "4", "$/unidad", "✓"],
                    ["Horas máquina disponibles", "240", "horas", "✓"],
                    ["MP disponible", "500", "kg", "✓"],
                    ["Req. máquina por A (a₁₁)", "6", "h/unidad", "✓"],
                    ["Req. MP por A (a₂₁)", "4", "kg/unidad", "✓"],
                  ].map((row, i) => (
                    <tr key={i} className="hover:bg-slate-50">
                      {row.map((cell, j) => (
                        <td key={j} className={`px-3 py-2 font-mono ${j === 3 ? "text-emerald-600 font-bold" : "text-slate-700"}`}>{cell}</td>
                      ))}
                    </tr>
                  ))}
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

        {/* Step 4 */}
        {step === 4 && (
          <Card className="p-6 text-center">
            <div className="w-16 h-16 bg-emerald-100 rounded-full flex items-center justify-center mx-auto mb-4">
              <CheckCircle size={32} className="text-emerald-600" />
            </div>
            <h2 className="text-lg font-bold text-slate-800 mb-2">¡Problema configurado!</h2>
            <p className="text-sm text-slate-500 mb-6">Tu problema ha sido analizado e importado. Serás redirigido al módulo de Programación Lineal con los datos pre-cargados.</p>
            <div className="flex gap-3 justify-center">
              <button
                onClick={() => setScreen("lp")}
                className="px-6 py-3 bg-blue-600 hover:bg-blue-700 text-white text-sm font-medium rounded-lg cursor-pointer flex items-center gap-2"
              >
                <Play size={15} /> Ir al módulo LP
              </button>
              <button onClick={() => setStep(1)} className="px-6 py-3 border border-slate-200 text-slate-600 text-sm rounded-lg hover:bg-slate-50 cursor-pointer bg-white">
                Nuevo problema
              </button>
            </div>
          </Card>
        )}
      </div>
    </div>
  );
}

// ─── Sidebar ──────────────────────────────────────────────────────────────────
const navItems: { id: Screen; icon: React.ElementType; label: string }[] = [
  { id: "dashboard", icon: LayoutDashboard, label: "Dashboard" },
  { id: "lp", icon: TrendingUp, label: "Prog. Lineal" },
  { id: "transporte", icon: Truck, label: "Transporte" },
  { id: "redes", icon: Network, label: "Redes" },
  { id: "ilp", icon: Binary, label: "PL Entera" },
  { id: "dinamica", icon: GitBranch, label: "Prog. Dinámica" },
  { id: "inventarios", icon: Package, label: "Inventarios" },
  { id: "chat", icon: MessageSquare, label: "Chat IA" },
  { id: "registro", icon: FileText, label: "Registro IA" },
  { id: "biblioteca", icon: BookOpen, label: "Biblioteca" },
  { id: "configuracion", icon: Settings, label: "Configuración" },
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
        <div className="px-2 py-1.5 text-[10px] font-semibold text-slate-500 uppercase tracking-wider">Principal</div>
        {navItems.slice(0, 1).map((item) => (
          <NavItem key={item.id} item={item} active={screen === item.id} onClick={() => setScreen(item.id)} />
        ))}
        <div className="px-2 py-1.5 mt-2 text-[10px] font-semibold text-slate-500 uppercase tracking-wider">Módulos</div>
        {navItems.slice(1, 7).map((item) => (
          <NavItem key={item.id} item={item} active={screen === item.id} onClick={() => setScreen(item.id)} />
        ))}
        <div className="px-2 py-1.5 mt-2 text-[10px] font-semibold text-slate-500 uppercase tracking-wider">Herramientas</div>
        {navItems.slice(7).map((item) => (
          <NavItem key={item.id} item={item} active={screen === item.id} onClick={() => setScreen(item.id)} />
        ))}
      </nav>

      {/* User */}
      <div className="p-3 border-t border-[#1e2d4a]">
        <div className="flex items-center gap-2 px-2 py-2 rounded-lg hover:bg-[#1e2d4a] transition-colors cursor-pointer">
          <div className="w-7 h-7 rounded-full bg-blue-600 flex items-center justify-center flex-shrink-0">
            <span className="text-xs font-bold text-white">AT</span>
          </div>
          <div className="flex-1 min-w-0">
            <div className="text-xs font-medium text-slate-300 truncate">Ana Torres</div>
            <div className="text-[10px] text-slate-500 truncate">Grupo IO-07</div>
          </div>
        </div>
      </div>
    </div>
  );
}

function NavItem({ item, active, onClick }: { item: { icon: React.ElementType; label: string }; active: boolean; onClick: () => void }) {
  return (
    <button
      onClick={onClick}
      className={`w-full flex items-center gap-2.5 px-3 py-2 rounded-lg text-left text-xs font-medium transition-colors cursor-pointer ${
        active ? "bg-blue-600 text-white" : "text-slate-400 hover:bg-[#1e2d4a] hover:text-slate-200"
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
          onClick={() => setScreen("wizard")}
          className="flex items-center gap-1.5 px-3 py-1.5 bg-blue-600 hover:bg-blue-700 text-white text-xs font-medium rounded-lg transition-colors cursor-pointer"
        >
          <Plus size={13} /> Nuevo problema
        </button>
        <button className="w-8 h-8 rounded-lg hover:bg-slate-100 flex items-center justify-center text-slate-500 cursor-pointer relative">
          <Bell size={16} />
          <span className="absolute top-1.5 right-1.5 w-1.5 h-1.5 rounded-full bg-blue-500" />
        </button>
        <div className="w-8 h-8 rounded-full bg-blue-600 flex items-center justify-center cursor-pointer">
          <span className="text-xs font-bold text-white">AT</span>
        </div>
      </div>
    </div>
  );
}

// ─── App Root ─────────────────────────────────────────────────────────────────
export default function App() {
  const [screen, setScreen] = useState<Screen>("dashboard");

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
    <div className="w-full h-screen flex overflow-hidden bg-white font-sans" style={{ fontFamily: "'Inter', 'DM Sans', sans-serif" }}>
      <Sidebar screen={screen} setScreen={setScreen} />
      <div className="flex-1 flex flex-col overflow-hidden">
        <Topbar screen={screen} setScreen={setScreen} />
        {renderScreen()}
      </div>
    </div>
  );
}
