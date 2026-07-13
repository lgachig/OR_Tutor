import React from "react";

interface Point {
  x: number;
  y: number;
  z: number | string;
}

interface LPGraphProps {
  vertices: Point[];
  xName: string;
  yName: string;
  objectiveSense: string;
}

export function LPGraph({ vertices, xName, yName, objectiveSense }: LPGraphProps) {
  if (!vertices || vertices.length === 0) return null;

  // Encontrar límites
  const padding = 0.2; // 20% extra
  const maxX = Math.max(...vertices.map(v => v.x));
  const maxY = Math.max(...vertices.map(v => v.y));
  
  const graphMaxX = maxX === 0 ? 10 : maxX * (1 + padding);
  const graphMaxY = maxY === 0 ? 10 : maxY * (1 + padding);

  // Ordenar vértices en sentido horario para dibujar el polígono correctamente
  const center = {
    x: vertices.reduce((sum, v) => sum + v.x, 0) / vertices.length,
    y: vertices.reduce((sum, v) => sum + v.y, 0) / vertices.length,
  };

  const sortedVertices = [...vertices].sort((a, b) => {
    const angleA = Math.atan2(a.y - center.y, a.x - center.x);
    const angleB = Math.atan2(b.y - center.y, b.x - center.x);
    return angleA - angleB;
  });

  const width = 500;
  const height = 400;
  const graphPadding = 40;

  const getX = (val: number) => graphPadding + (val / graphMaxX) * (width - 2 * graphPadding);
  const getY = (val: number) => height - graphPadding - (val / graphMaxY) * (height - 2 * graphPadding);

  // Construir el path del polígono
  const polygonPath = sortedVertices.map((v, i) => `${i === 0 ? "M" : "L"} ${getX(v.x)} ${getY(v.y)}`).join(" ") + " Z";

  const numZ = vertices.map(v => typeof v.z === 'string' ? parseFloat(v.z) : v.z).filter(n => !isNaN(n));
  const bestZ = objectiveSense.toLowerCase() === "min" 
    ? Math.min(...numZ) 
    : Math.max(...numZ);

  return (
    <div className="w-full flex flex-col items-center">
      <svg width={width} height={height} className="border border-slate-200 bg-white rounded-lg shadow-sm">
        {/* Grid lines opcionales */}
        
        {/* Ejes */}
        <line x1={graphPadding} y1={graphPadding} x2={graphPadding} y2={height - graphPadding} stroke="#cbd5e1" strokeWidth="2" />
        <line x1={graphPadding} y1={height - graphPadding} x2={width - graphPadding} y2={height - graphPadding} stroke="#cbd5e1" strokeWidth="2" />
        
        {/* Etiquetas de ejes */}
        <text x={width - graphPadding + 10} y={height - graphPadding + 4} fontSize="12" fill="#64748b" fontFamily="monospace">{xName}</text>
        <text x={graphPadding - 10} y={graphPadding - 10} fontSize="12" fill="#64748b" textAnchor="end" fontFamily="monospace">{yName}</text>

        {/* Región Factible */}
        <path d={polygonPath} fill="rgba(59, 130, 246, 0.2)" stroke="#3b82f6" strokeWidth="2" />

        {/* Vértices */}
        {vertices.map((v, i) => {
          const zVal = typeof v.z === 'string' ? parseFloat(v.z) : v.z;
          const isOptimal = zVal === bestZ;
          return (
            <g key={i}>
              <circle cx={getX(v.x)} cy={getY(v.y)} r={isOptimal ? 6 : 4} fill={isOptimal ? "#10b981" : "#3b82f6"} />
              <text 
                x={getX(v.x) + 8} 
                y={getY(v.y) - 8} 
                fontSize="11" 
                fill={isOptimal ? "#047857" : "#475569"} 
                fontFamily="monospace"
                fontWeight={isOptimal ? "bold" : "normal"}
              >
                ({v.x.toFixed(1)}, {v.y.toFixed(1)}) Z={v.z}
              </text>
            </g>
          );
        })}
      </svg>
      <div className="mt-3 text-xs text-slate-500 bg-slate-50 px-3 py-1.5 rounded-md border border-slate-200">
        La región sombreada es el área factible. El vértice verde es el óptimo.
      </div>
    </div>
  );
}
