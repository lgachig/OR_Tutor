import React from "react";
import { TransportAllocationItem } from "../../lib/api";

interface TransportGraphProps {
  allocation: TransportAllocationItem[];
  origins: string[];
  destinations: string[];
}

export function TransportGraph({ allocation, origins, destinations }: TransportGraphProps) {
  if (!allocation || allocation.length === 0) return null;

  const width = 600;
  const height = Math.max(400, Math.max(origins.length, destinations.length) * 80);
  
  const originX = 100;
  const destX = width - 100;

  const getOriginY = (index: number) => (height / (origins.length + 1)) * (index + 1);
  const getDestY = (index: number) => (height / (destinations.length + 1)) * (index + 1);

  // Solo dibujar aristas con unidades > 0
  const activeAllocations = allocation.filter(a => a.units > 0);
  const maxUnits = Math.max(...activeAllocations.map(a => a.units));

  return (
    <div className="w-full flex flex-col items-center overflow-x-auto py-4">
      <svg width={width} height={height} className="border border-slate-200 bg-white rounded-lg shadow-sm">
        
        {/* Enlaces (Aristas) */}
        {activeAllocations.map((alloc, i) => {
          const oIndex = origins.indexOf(alloc.origin);
          const dIndex = destinations.indexOf(alloc.destination);
          if (oIndex === -1 || dIndex === -1) return null;

          const y1 = getOriginY(oIndex);
          const y2 = getDestY(dIndex);
          
          // Grosor basado en unidades relativas
          const strokeWidth = Math.max(1, (alloc.units / maxUnits) * 6);

          return (
            <g key={i}>
              <line 
                x1={originX} y1={y1} 
                x2={destX} y2={y2} 
                stroke="#93c5fd" 
                strokeWidth={strokeWidth} 
                opacity={0.7}
              />
              <circle cx={(originX + destX) / 2} cy={(y1 + y2) / 2} r="12" fill="#eff6ff" stroke="#3b82f6" />
              <text 
                x={(originX + destX) / 2} 
                y={(y1 + y2) / 2 + 4} 
                fontSize="10" 
                fill="#1d4ed8" 
                textAnchor="middle" 
                fontWeight="bold"
              >
                {alloc.units}
              </text>
            </g>
          );
        })}

        {/* Nodos de Origen */}
        {origins.map((o, i) => {
          const y = getOriginY(i);
          return (
            <g key={`o-${i}`}>
              <circle cx={originX} cy={y} r="20" fill="#3b82f6" />
              <text x={originX} y={y + 4} fontSize="12" fill="white" textAnchor="middle" fontWeight="bold">{o}</text>
            </g>
          );
        })}

        {/* Nodos de Destino */}
        {destinations.map((d, i) => {
          const y = getDestY(i);
          return (
            <g key={`d-${i}`}>
              <circle cx={destX} cy={y} r="20" fill="#10b981" />
              <text x={destX} y={y + 4} fontSize="12" fill="white" textAnchor="middle" fontWeight="bold">{d}</text>
            </g>
          );
        })}
      </svg>
      <div className="mt-3 text-xs text-slate-500 bg-slate-50 px-3 py-1.5 rounded-md border border-slate-200">
        Grafo de red de la asignación óptima. El grosor de las líneas representa la cantidad transportada.
      </div>
    </div>
  );
}
