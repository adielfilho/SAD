"use client";

import { useMemo, useState } from "react";

import type { ThetaMode } from "@/lib/types";

import { GlossaryTooltip } from "./GlossaryTooltip";

interface IrmChartProps {
  factors: string[];
  T: number[][];
  prominence: number[];
  relation: number[];
  meanProminence: number;
  initialTheta: number;
  initialThetaMode: ThetaMode;
  criticalIndices?: Set<number>;
}

export function IrmChart({
  factors,
  T,
  prominence,
  relation,
  meanProminence,
  initialTheta,
  initialThetaMode,
  criticalIndices,
}: IrmChartProps) {
  const [thetaMode, setThetaMode] = useState<ThetaMode>(initialThetaMode);
  const [manualTheta, setManualTheta] = useState<number>(initialTheta);
  const [hoveredIdx, setHoveredIdx] = useState<number | null>(null);

  const stats = useMemo(() => {
    const flat = T.flat();
    const min = Math.min(...flat);
    const max = Math.max(...flat);
    const mean = flat.reduce((a, b) => a + b, 0) / Math.max(1, flat.length);
    const variance =
      flat.reduce((acc, v) => acc + (v - mean) ** 2, 0) / Math.max(1, flat.length);
    const std = Math.sqrt(variance);
    return { min, max, mean, meanPlusStd: mean + std };
  }, [T]);

  const activeTheta =
    thetaMode === "mean"
      ? stats.mean
      : thetaMode === "mean_std"
        ? stats.meanPlusStd
        : manualTheta;

  const arrows = useMemo(() => {
    const list: Array<{ i: number; j: number; t: number }> = [];
    for (let i = 0; i < factors.length; i += 1) {
      for (let j = 0; j < factors.length; j += 1) {
        const val = T[i]?.[j] ?? 0;
        if (val > activeTheta) {
          list.push({ i, j, t: val });
        }
      }
    }
    return list.sort((a, b) => b.t - a.t);
  }, [T, activeTheta, factors.length]);

  // Geometria SVG
  const width = 740;
  const height = 430;
  const padL = 62;
  const padR = 36;
  const padT = 34;
  const padB = 48;

  const minX = Math.min(...prominence, meanProminence);
  const maxX = Math.max(...prominence, meanProminence);
  const spanX = Math.max(0.2, maxX - minX);
  const xLo = minX - spanX * 0.14;
  const xHi = maxX + spanX * 0.14;

  const minY = Math.min(...relation, 0);
  const maxY = Math.max(...relation, 0);
  const spanY = Math.max(0.2, maxY - minY);
  const yLo = minY - spanY * 0.16;
  const yHi = maxY + spanY * 0.16;

  const toX = (val: number) =>
    padL + ((val - xLo) / (xHi - xLo)) * (width - padL - padR);
  const toY = (val: number) =>
    height - padB - ((val - yLo) / (yHi - yLo)) * (height - padT - padB);

  const zeroY = toY(0);
  const meanX = toX(meanProminence);
  const maxArrowT = Math.max(...arrows.map((a) => a.t), 1);

  return (
    <div className="space-y-3 rounded-xl border border-slate-200 bg-white p-4">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div>
          <h3 className="flex items-center text-base font-bold text-slate-900">
            Mapa de Relações de Influência (IRM)
            <GlossaryTooltip term="theta" />
          </h3>
          <p className="text-xs text-slate-600">
            Círculo azul = <strong>Causa</strong> (R−C &gt; 0) · Triângulo laranja ={" "}
            <strong>Efeito</strong> (R−C &lt; 0). θ é opcional (Etapa 4-1 posterior a Si et al.) e
            filtra apenas as setas, nunca a classificação Causa/Efeito.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2 rounded-lg border border-slate-200 bg-slate-50 px-3 py-2 text-xs">
          <label className="font-semibold text-slate-700" htmlFor="theta-mode-select">
            Critério θ:
          </label>
          <select
            id="theta-mode-select"
            value={thetaMode}
            onChange={(e) => {
              const next = e.target.value as ThetaMode;
              setThetaMode(next);
              if (next === "manual") setManualTheta(activeTheta);
            }}
            className="rounded border border-slate-300 bg-white px-2 py-1 text-xs text-slate-900"
          >
            <option value="mean">Média de T ({stats.mean.toFixed(3)})</option>
            <option value="mean_std">Média + 1 DP ({stats.meanPlusStd.toFixed(3)})</option>
            <option value="manual">Manual</option>
          </select>

          <input
            type="range"
            aria-label="Ajustar limiar θ manualmente"
            min={stats.min}
            max={stats.max}
            step={Math.max(0.001, (stats.max - stats.min) / 100)}
            value={activeTheta}
            onChange={(e) => {
              setThetaMode("manual");
              setManualTheta(Number(e.target.value));
            }}
            className="w-28 accent-sky-700"
          />
          <span className="font-mono font-semibold text-slate-800">
            θ = {activeTheta.toFixed(3)} ({arrows.length} setas)
          </span>
        </div>
      </div>

      <div className="overflow-x-auto">
        <svg
          viewBox={`0 0 ${width} ${height}`}
          role="img"
          aria-label="Gráfico IRM de Proeminência versus Relação com setas de influência acima do limiar teta"
          className="h-auto w-full min-w-[560px]"
        >
          <defs>
            <marker
              id="irm-arrow"
              viewBox="0 0 10 10"
              refX="8"
              refY="5"
              markerWidth="6"
              markerHeight="6"
              orient="auto-start-reverse"
            >
              <path d="M 0 1.5 L 10 5 L 0 8.5 z" fill="#475569" />
            </marker>
            <marker
              id="irm-arrow-active"
              viewBox="0 0 10 10"
              refX="8"
              refY="5"
              markerWidth="7"
              markerHeight="7"
              orient="auto-start-reverse"
            >
              <path d="M 0 1.5 L 10 5 L 0 8.5 z" fill="#0369a1" />
            </marker>
          </defs>

          {/* Fundo e quadrantes */}
          <rect
            x={padL}
            y={padT}
            width={width - padL - padR}
            height={height - padT - padB}
            fill="#f8fafc"
            stroke="#cbd5e1"
          />

          <line
            x1={padL}
            y1={zeroY}
            x2={width - padR}
            y2={zeroY}
            stroke="#64748b"
            strokeDasharray="5 4"
            strokeWidth={1.2}
          />
          <line
            x1={meanX}
            y1={padT}
            x2={meanX}
            y2={height - padB}
            stroke="#94a3b8"
            strokeDasharray="3 4"
            strokeWidth={1.2}
          />

          {/* Rótulos dos 4 quadrantes (Si et al.) */}
          <text x={width - padR - 8} y={padT + 16} textAnchor="end" fontSize="11" fill="#475569">
            I. Centrais (causa, alta proeminência)
          </text>
          <text x={padL + 8} y={padT + 16} textAnchor="start" fontSize="11" fill="#475569">
            II. Motrizes (causa, baixa proeminência)
          </text>
          <text x={padL + 8} y={height - padB - 8} textAnchor="start" fontSize="11" fill="#475569">
            III. Independentes (efeito, baixa proeminência)
          </text>
          <text
            x={width - padR - 8}
            y={height - padB - 8}
            textAnchor="end"
            fontSize="11"
            fill="#475569"
          >
            IV. De impacto (efeito, alta proeminência)
          </text>

          {/* Setas t_ij > theta */}
          {arrows.slice(0, 60).map((arrow, idx) => {
            if (arrow.i === arrow.j) return null;
            const x1 = toX(prominence[arrow.i]);
            const y1 = toY(relation[arrow.i]);
            const x2 = toX(prominence[arrow.j]);
            const y2 = toY(relation[arrow.j]);
            const dx = x2 - x1;
            const dy = y2 - y1;
            const dist = Math.hypot(dx, dy) || 1;
            const sx = x1 + (dx / dist) * 11;
            const sy = y1 + (dy / dist) * 11;
            const ex = x2 - (dx / dist) * 13;
            const ey = y2 - (dy / dist) * 13;
            // Curva leve para evitar sobreposição em setas bidirecionais
            const mx = (sx + ex) / 2 - (dy / dist) * 14;
            const my = (sy + ey) / 2 + (dx / dist) * 14;

            const isHighlighted =
              hoveredIdx !== null && (arrow.i === hoveredIdx || arrow.j === hoveredIdx);
            const dimmed = hoveredIdx !== null && !isHighlighted;
            const strokeW = 1 + 2.1 * (arrow.t / maxArrowT);

            return (
              <path
                key={`${arrow.i}-${arrow.j}-${idx}`}
                d={`M ${sx} ${sy} Q ${mx} ${my} ${ex} ${ey}`}
                fill="none"
                stroke={isHighlighted ? "#0369a1" : "#64748b"}
                strokeWidth={strokeW}
                strokeOpacity={dimmed ? 0.14 : isHighlighted ? 0.95 : 0.45}
                markerEnd={isHighlighted ? "url(#irm-arrow-active)" : "url(#irm-arrow)"}
              >
                <title>
                  {factors[arrow.i]} → {factors[arrow.j]}: t = {arrow.t.toFixed(4)}
                </title>
              </path>
            );
          })}

          {/* Pontos dos fatores */}
          {factors.map((name, idx) => {
            const cx = toX(prominence[idx]);
            const cy = toY(relation[idx]);
            const isCause = relation[idx] > 1e-12;
            const isCritical = criticalIndices?.has(idx) ?? false;
            const short = name.length > 18 ? `${name.slice(0, 16)}…` : name;

            return (
              <g
                key={`${name}-${idx}`}
                tabIndex={0}
                onMouseEnter={() => setHoveredIdx(idx)}
                onMouseLeave={() => setHoveredIdx(null)}
                onFocus={() => setHoveredIdx(idx)}
                onBlur={() => setHoveredIdx(null)}
                className="cursor-pointer outline-none"
                aria-label={`${name}: R+C=${prominence[idx].toFixed(3)}, R-C=${relation[idx].toFixed(3)}`}
              >
                {isCritical && (
                  <circle cx={cx} cy={cy} r={12} fill="none" stroke="#ca8a04" strokeWidth={2.2} />
                )}
                {isCause ? (
                  <circle
                    cx={cx}
                    cy={cy}
                    r={7}
                    fill="#0072B2"
                    stroke="#0f172a"
                    strokeWidth={1.3}
                  />
                ) : (
                  <polygon
                    points={`${cx},${cy - 8} ${cx - 7.5},${cy + 6.5} ${cx + 7.5},${cy + 6.5}`}
                    fill="#D55E00"
                    stroke="#0f172a"
                    strokeWidth={1.3}
                  />
                )}
                <text
                  x={cx + 10}
                  y={cy - 8}
                  fontSize="11.5"
                  fontWeight="600"
                  fill="#0f172a"
                >
                  {short}
                </text>
                <title>
                  {name} | R+C = {prominence[idx].toFixed(3)} | R−C = {relation[idx].toFixed(3)}
                </title>
              </g>
            );
          })}

          {/* Rótulos dos eixos */}
          <text
            x={(padL + width - padR) / 2}
            y={height - 10}
            textAnchor="middle"
            fontSize="12"
            fontWeight="600"
            fill="#1e293b"
          >
            Proeminência (R + C)
          </text>
          <text
            x={18}
            y={(padT + height - padB) / 2}
            textAnchor="middle"
            fontSize="12"
            fontWeight="600"
            fill="#1e293b"
            transform={`rotate(-90 18 ${(padT + height - padB) / 2})`}
          >
            Relação (R − C)
          </text>
        </svg>
      </div>
    </div>
  );
}
