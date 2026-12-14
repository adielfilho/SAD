"use client";

import { useMemo, useState } from "react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";

import type { PathSeriesItem } from "@/lib/types";

import { GlossaryTooltip } from "./GlossaryTooltip";

interface ResultsChartsProps {
  factors: string[];
  prominence: number[];
  relation: number[];
  weights: number[];
  pathsSeries?: PathSeriesItem[];
}

export function ResultsCharts({
  factors,
  prominence,
  relation,
  weights,
  pathsSeries,
}: ResultsChartsProps) {
  const prominenceData = useMemo(
    () =>
      factors
        .map((name, idx) => ({
          name: name.length > 20 ? `${name.slice(0, 18)}…` : name,
          fullName: name,
          prominence: Number(prominence[idx].toFixed(4)),
          relation: Number(relation[idx].toFixed(4)),
          role: relation[idx] > 1e-12 ? "Causa" : "Efeito",
        }))
        .sort((a, b) => b.prominence - a.prominence)
        .slice(0, 15),
    [factors, prominence, relation]
  );

  const weightsData = useMemo(
    () =>
      factors
        .map((name, idx) => ({
          name: name.length > 20 ? `${name.slice(0, 18)}…` : name,
          fullName: name,
          weightPct: Number((weights[idx] * 100).toFixed(2)),
        }))
        .sort((a, b) => b.weightPct - a.weightPct)
        .slice(0, 15),
    [factors, weights]
  );

  const defaultPairIdx = useMemo(() => {
    if (!pathsSeries || pathsSeries.length === 0) return 0;
    const f1f4 = pathsSeries.findIndex((p) => p.i === 0 && p.j === 3);
    if (f1f4 >= 0) return f1f4;
    let best = 0;
    pathsSeries.forEach((item, idx) => {
      if (item.total > pathsSeries[best].total) best = idx;
    });
    return best;
  }, [pathsSeries]);

  const [selectedPairIdx, setSelectedPairIdx] = useState<number>(defaultPairIdx);
  const activePair =
    pathsSeries && pathsSeries.length > 0
      ? pathsSeries[Math.min(selectedPairIdx, pathsSeries.length - 1)]
      : null;

  const pathBarData = activePair
    ? [
        { etapa: "Direto (X)", valor: Number(activePair.direct.toFixed(4)) },
        { etapa: "2 passos (+X²)", valor: Number((activePair.direct + activePair.x2).toFixed(4)) },
        {
          etapa: "3 passos (+X³)",
          valor: Number((activePair.direct + activePair.x2 + activePair.x3).toFixed(4)),
        },
        { etapa: "4 passos (Σ⁴)", valor: Number(activePair.cumulative_4.toFixed(4)) },
        { etapa: "Total (T)", valor: Number(activePair.total.toFixed(4)) },
      ]
    : [];

  return (
    <div className="grid gap-5 lg:grid-cols-2">
      <section className="rounded-xl border border-slate-200 bg-white p-4">
        <div className="mb-2 flex items-center justify-between">
          <h3 className="flex items-center text-sm font-bold text-slate-900">
            Proeminência (R + C) por Papel
            <GlossaryTooltip term="proeminencia" />
          </h3>
          <span className="text-xs text-slate-500">Azul: Causa · Laranja: Efeito</span>
        </div>
        <div className="h-72 w-full">
          <ResponsiveContainer width="100%" height="100%">
            <BarChart data={prominenceData} layout="vertical" margin={{ left: 16, right: 18 }}>
              <CartesianGrid strokeDasharray="3 3" />
              <XAxis type="number" tick={{ fontSize: 11 }} />
              <YAxis type="category" dataKey="name" width={125} tick={{ fontSize: 11 }} />
              <Tooltip
                formatter={(value) => [Number(value).toFixed(3), "Proeminência (R+C)"]}
                labelFormatter={(_, payload) => payload?.[0]?.payload?.fullName ?? ""}
              />
              <Bar dataKey="prominence" radius={[0, 4, 4, 0]}>
                {prominenceData.map((entry, idx) => (
                  <Cell
                    key={`cell-${idx}`}
                    fill={entry.role === "Causa" ? "#0072B2" : "#D55E00"}
                  />
                ))}
              </Bar>
            </BarChart>
          </ResponsiveContainer>
        </div>
      </section>

      <section className="rounded-xl border border-slate-200 bg-white p-4">
        <div className="mb-2 flex items-center justify-between">
          <h3 className="text-sm font-bold text-slate-900">
            Ranking de Pesos dos Fatores (Eq. 9 de Si et al.)
          </h3>
          <span className="text-xs text-slate-500">w_i = (R_i+C_i) / Σ(R+C)</span>
        </div>
        <div className="h-72 w-full">
          <ResponsiveContainer width="100%" height="100%">
            <BarChart data={weightsData} layout="vertical" margin={{ left: 16, right: 18 }}>
              <CartesianGrid strokeDasharray="3 3" />
              <XAxis type="number" unit="%" tick={{ fontSize: 11 }} />
              <YAxis type="category" dataKey="name" width={125} tick={{ fontSize: 11 }} />
              <Tooltip
                formatter={(value) => [`${Number(value).toFixed(2)}%`, "Peso"]}
                labelFormatter={(_, payload) => payload?.[0]?.payload?.fullName ?? ""}
              />
              <Bar dataKey="weightPct" fill="#0f766e" radius={[0, 4, 4, 0]} />
            </BarChart>
          </ResponsiveContainer>
        </div>
      </section>

      {activePair && (
        <section className="rounded-xl border border-slate-200 bg-white p-4 lg:col-span-2">
          <div className="mb-3 flex flex-wrap items-center justify-between gap-3">
            <div>
              <h3 className="flex items-center text-sm font-bold text-slate-900">
                Efeito Direto × Indireto Acumulado (X → T)
                <GlossaryTooltip term="influencia" />
              </h3>
              <p className="text-xs text-slate-600">
                {activePair.ratio !== null ? (
                  <>
                    Para{" "}
                    <strong>
                      {factors[activePair.i]} → {factors[activePair.j]}
                    </strong>
                    , o efeito total ({activePair.total.toFixed(3)}) é{" "}
                    <strong>{activePair.ratio.toFixed(2)}×</strong> o efeito direto (
                    {activePair.direct.toFixed(3)}).
                  </>
                ) : (
                  <>
                    Para{" "}
                    <strong>
                      {factors[activePair.i]} → {factors[activePair.j]}
                    </strong>
                    , não há influência direta (X = 0), mas a cadeia indireta gera T ={" "}
                    {activePair.total.toFixed(3)}.
                  </>
                )}
              </p>
            </div>

            <label className="flex items-center gap-2 text-xs font-medium text-slate-700">
              Par analisado:
              <select
                value={selectedPairIdx}
                onChange={(e) => setSelectedPairIdx(Number(e.target.value))}
                className="rounded-md border border-slate-300 bg-white px-2.5 py-1 text-xs text-slate-900"
              >
                {pathsSeries?.map((p, idx) => (
                  <option key={`${p.i}-${p.j}`} value={idx}>
                    {factors[p.i]} → {factors[p.j]} (T = {p.total.toFixed(3)})
                  </option>
                ))}
              </select>
            </label>
          </div>

          <div className="h-60 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={pathBarData} margin={{ left: 8, right: 16 }}>
                <CartesianGrid strokeDasharray="3 3" />
                <XAxis dataKey="etapa" tick={{ fontSize: 12 }} />
                <YAxis tick={{ fontSize: 11 }} />
                <Tooltip formatter={(v) => [Number(v).toFixed(4), "Influência acumulada"]} />
                <Bar dataKey="valor" fill="#0369a1" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </section>
      )}
    </div>
  );
}
