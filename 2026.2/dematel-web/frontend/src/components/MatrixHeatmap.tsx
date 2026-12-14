"use client";

import { useState } from "react";

import type { ClassicSolveResponse, HierarchicalSolveResponse } from "@/lib/types";

interface MatrixHeatmapProps {
  mode: "classic" | "hierarchical";
  result: ClassicSolveResponse | HierarchicalSolveResponse;
}

function MatrixTable({
  labels,
  matrix,
  highlightThreshold,
}: {
  labels: string[];
  matrix: number[][];
  highlightThreshold?: number;
}) {
  const flatMax = Math.max(...matrix.flat(), 1e-6);

  return (
    <div className="overflow-x-auto rounded-lg border border-slate-200">
      <table className="min-w-full border-collapse text-xs">
        <thead>
          <tr className="border-b border-slate-200 bg-slate-100 text-slate-700">
            <th scope="col" className="px-2.5 py-2 text-left font-semibold">
              Fator
            </th>
            {labels.map((lbl, idx) => (
              <th key={`${lbl}-${idx}`} scope="col" className="px-2 py-2 text-right font-semibold">
                <span className="inline-block max-w-[90px] truncate" title={lbl}>
                  {lbl}
                </span>
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {labels.map((rowLbl, i) => (
            <tr key={`${rowLbl}-${i}`} className="border-b border-slate-100 last:border-none">
              <th
                scope="row"
                className="bg-slate-50 px-2.5 py-1.5 text-left font-semibold text-slate-800"
              >
                <span className="inline-block max-w-[120px] truncate" title={rowLbl}>
                  {rowLbl}
                </span>
              </th>
              {labels.map((_, j) => {
                const val = matrix[i]?.[j] ?? 0;
                const intensity = Math.min(1, Math.max(0, val / flatMax));
                const aboveTheta =
                  highlightThreshold !== undefined && val > highlightThreshold;
                const bgOpacity = (0.04 + intensity * 0.28).toFixed(2);
                return (
                  <td
                    key={`${i}-${j}`}
                    style={{
                      backgroundColor: aboveTheta
                        ? `rgba(2, 132, 199, ${Math.max(0.18, Number(bgOpacity))})`
                        : `rgba(15, 23, 42, ${bgOpacity})`,
                    }}
                    className={`px-2 py-1.5 text-right font-mono ${
                      aboveTheta ? "font-bold text-sky-950" : "text-slate-800"
                    }`}
                  >
                    {val.toFixed(3)}
                  </td>
                );
              })}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

export function MatrixHeatmap({ mode, result }: MatrixHeatmapProps) {
  const [tab, setTab] = useState<"summary" | "T" | "X" | "Z">("summary");

  const isHier = mode === "hierarchical";
  const hierResult = isHier ? (result as HierarchicalSolveResponse) : null;
  const classicResult = !isHier ? (result as ClassicSolveResponse) : null;

  const causes = result.factors.filter((_, idx) => result.roles[idx] === "Causa");
  const effects = result.factors.filter((_, idx) => result.roles[idx] === "Efeito");
  const topIdx = result.prominence.reduce(
    (best, val, idx, arr) => (val > arr[best] ? idx : best),
    0
  );

  return (
    <div className="space-y-4">
      <div className="rounded-xl border border-emerald-200 bg-emerald-50 p-4 text-sm text-emerald-950">
        <p className="font-bold">Leitura em linguagem natural</p>
        <p className="mt-1 leading-relaxed">
          {causes.length > 0 ? (
            <>
              <strong>{causes.join(", ")}</strong> {causes.length === 1 ? "atua" : "atuam"} como{" "}
              <strong>{causes.length === 1 ? "causa líquida" : "causas líquidas"}</strong> (R − C
              &gt; 0): agir sobre {causes.length === 1 ? "ele" : "eles"} tende a impulsionar{" "}
              {effects.length > 0 ? <strong>{effects.join(", ")}</strong> : "todo o sistema"}.
            </>
          ) : (
            "Nenhum fator apresentou saldo causal positivo (R − C > 0)."
          )}{" "}
          O fator mais central (maior proeminência R + C) é{" "}
          <strong>{result.factors[topIdx]}</strong> ({result.prominence[topIdx].toFixed(3)}, peso{" "}
          {(result.weights[topIdx] * 100).toFixed(1)}%).
        </p>
      </div>

      {hierResult && (
        <div className="grid gap-3 md:grid-cols-2">
          <div className="rounded-xl border border-slate-200 bg-white p-4 text-xs">
            <h4 className="mb-2 font-bold text-slate-900">
              Parâmetros internos do método hierárquico (IDR)
            </h4>
            <p className="text-slate-600">
              Economia de esforço: <strong>{hierResult.judgments.needed}</strong> julgamentos contra{" "}
              <strong>{hierResult.judgments.classic_equivalent}</strong> no clássico (
              {(hierResult.judgments.ratio * 100).toFixed(1)}%).
            </p>
            <div className="mt-2 flex flex-wrap gap-2">
              {Object.entries(hierResult.deltas).map(([subName, deltaVal]) => (
                <span
                  key={subName}
                  className="rounded-md bg-slate-100 px-2.5 py-1 font-mono text-slate-800"
                >
                  δ({subName}) = {deltaVal.toFixed(4)}
                </span>
              ))}
            </div>
          </div>

          <div className="rounded-xl border border-slate-200 bg-white p-4 text-xs">
            <h4 className="mb-2 font-bold text-slate-900">
              Fatores críticos (corte μ sobre R + C)
            </h4>
            {hierResult.critical_factors && hierResult.mu !== null ? (
              hierResult.critical_factors.length > 0 ? (
                <ul className="space-y-1 text-slate-700">
                  {hierResult.critical_factors.map((cf) => (
                    <li key={cf.index}>
                      <strong>{cf.factor}</strong> ({cf.subsystem}) — R+C ={" "}
                      {cf.prominence.toFixed(3)} ≥ μ ({hierResult.mu?.toFixed(2)})
                    </li>
                  ))}
                </ul>
              ) : (
                <p className="text-slate-500">
                  Nenhum fator atingiu o corte μ = {hierResult.mu.toFixed(2)}.
                </p>
              )
            ) : (
              <p className="text-slate-500">
                Limiar μ não informado na Etapa 2 (opcional, distinto de θ).
              </p>
            )}
          </div>
        </div>
      )}

      <div className="rounded-xl border border-slate-200 bg-white p-4">
        <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
          <div className="flex flex-wrap gap-1.5" role="tablist" aria-label="Tabelas de resultado">
            {(
              [
                ["summary", "Síntese (R, C, R+C, R−C, Pesos)"],
                ["T", "Matriz Total (T)"],
                ["X", "Matriz Normalizada (X)"],
                ["Z", isHier ? "Super Matriz IDR" : "Matriz Direta (Z)"],
              ] as const
            ).map(([id, label]) => (
              <button
                key={id}
                type="button"
                role="tab"
                aria-selected={tab === id}
                onClick={() => setTab(id)}
                className={`rounded-md px-3 py-1.5 text-xs font-semibold transition ${
                  tab === id
                    ? "bg-slate-900 text-white"
                    : "bg-slate-100 text-slate-700 hover:bg-slate-200"
                }`}
              >
                {label}
              </button>
            ))}
          </div>
          <span className="font-mono text-xs text-slate-500">
            s = {result.s.toFixed(4)} · ρ(X) = {result.spectral_radius.toFixed(4)} · ε ={" "}
            {result.epsilon}
          </span>
        </div>

        {tab === "summary" && (
          <div className="overflow-x-auto rounded-lg border border-slate-200">
            <table className="min-w-full border-collapse text-xs">
              <thead>
                <tr className="border-b border-slate-200 bg-slate-100 text-slate-700">
                  <th scope="col" className="px-3 py-2 text-left">
                    Fator
                  </th>
                  {hierResult && (
                    <th scope="col" className="px-3 py-2 text-left">
                      Subsistema
                    </th>
                  )}
                  <th scope="col" className="px-3 py-2 text-right">
                    R (emite)
                  </th>
                  <th scope="col" className="px-3 py-2 text-right">
                    C (recebe)
                  </th>
                  <th scope="col" className="px-3 py-2 text-right">
                    Proeminência (R+C)
                  </th>
                  <th scope="col" className="px-3 py-2 text-right">
                    Relação (R−C)
                  </th>
                  <th scope="col" className="px-3 py-2 text-left">
                    Papel
                  </th>
                  <th scope="col" className="px-3 py-2 text-left">
                    Quadrante
                  </th>
                  <th scope="col" className="px-3 py-2 text-right">
                    Peso (Eq. 9)
                  </th>
                </tr>
              </thead>
              <tbody>
                {result.factors.map((factor, idx) => (
                  <tr
                    key={`${factor}-${idx}`}
                    className="border-b border-slate-100 last:border-none hover:bg-slate-50"
                  >
                    <td className="px-3 py-2 font-semibold text-slate-900">{factor}</td>
                    {hierResult && (
                      <td className="px-3 py-2 text-slate-600">
                        {hierResult.subsystem_by_factor[idx]}
                      </td>
                    )}
                    <td className="px-3 py-2 text-right font-mono">{result.R[idx].toFixed(3)}</td>
                    <td className="px-3 py-2 text-right font-mono">{result.C[idx].toFixed(3)}</td>
                    <td className="px-3 py-2 text-right font-mono font-semibold">
                      {result.prominence[idx].toFixed(3)}
                    </td>
                    <td className="px-3 py-2 text-right font-mono">
                      {result.relation[idx] >= 0 ? "+" : ""}
                      {result.relation[idx].toFixed(3)}
                    </td>
                    <td className="px-3 py-2">
                      <span
                        className={`inline-block rounded-full px-2 py-0.5 text-[11px] font-semibold ${
                          result.roles[idx] === "Causa"
                            ? "bg-sky-100 text-sky-900"
                            : "bg-orange-100 text-orange-900"
                        }`}
                      >
                        {result.roles[idx]}
                      </span>
                    </td>
                    <td className="px-3 py-2 text-slate-700">{result.quadrants[idx]}</td>
                    <td className="px-3 py-2 text-right font-mono">
                      {(result.weights[idx] * 100).toFixed(2)}%
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}

        {tab === "T" && (
          <MatrixTable
            labels={result.factors}
            matrix={result.T}
            highlightThreshold={result.theta}
          />
        )}
        {tab === "X" && <MatrixTable labels={result.factors} matrix={result.X} />}
        {tab === "Z" && (
          <MatrixTable
            labels={result.factors}
            matrix={
              hierResult
                ? hierResult.super_matrix
                : classicResult
                  ? classicResult.Z
                  : []
            }
          />
        )}
      </div>
    </div>
  );
}
