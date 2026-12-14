"use client";

import { FolderTree, Layers, Plus, Trash2 } from "lucide-react";

import type { RuleInput, SubsystemNode } from "@/lib/types";

import { GlossaryTooltip } from "./GlossaryTooltip";
import { MatrixEditor } from "./MatrixEditor";

interface HierarchicalEditorProps {
  rules: RuleInput[];
  onChangeRules: (next: RuleInput[]) => void;
  scaleMax: number;
}

function resizeMatrix(mat: number[][], newSize: number): number[][] {
  return Array.from({ length: newSize }, (_, i) =>
    Array.from({ length: newSize }, (_, j) => mat[i]?.[j] ?? 0)
  );
}

export function countTreeStats(
  subsystems: SubsystemNode[]
): { factors: number; judgments: number; maxDepth: number } {
  let factors = 0;
  let judgments = subsystems.length * subsystems.length;
  let maxDepth = 2;

  for (const sub of subsystems) {
    if (sub.subsystems && sub.subsystems.length > 0) {
      const childStats = countTreeStats(sub.subsystems);
      factors += childStats.factors;
      judgments += childStats.judgments;
      maxDepth = Math.max(maxDepth, 1 + childStats.maxDepth);
    } else {
      const nq = sub.factors?.length ?? 0;
      factors += nq;
      judgments += nq * Math.max(0, nq - 1);
    }
  }
  return { factors, judgments, maxDepth };
}

function SubsystemBranchEditor({
  node,
  onChange,
  onRemove,
  canRemove,
  scaleMax,
  depth,
}: {
  node: SubsystemNode;
  onChange: (next: SubsystemNode) => void;
  onRemove: () => void;
  canRemove: boolean;
  scaleMax: number;
  depth: number;
}) {
  const isComposite = Boolean(node.subsystems && node.subsystems.length > 0);
  const factors = node.factors ?? ["f1", "f2"];
  const matrix = node.X ?? [
    [0, 1],
    [1, 0],
  ];

  const convertToComposite = () => {
    onChange({
      name: node.name,
      X_sup: [
        [2, 1],
        [1, 2],
      ],
      subsystems: [
        {
          name: `${node.name} — Grupo 1`,
          factors: [`${node.name}_a1`, `${node.name}_a2`],
          X: [
            [0, 2],
            [1, 0],
          ],
        },
        {
          name: `${node.name} — Grupo 2`,
          factors: [`${node.name}_b1`, `${node.name}_b2`],
          X: [
            [0, 1],
            [2, 0],
          ],
        },
      ],
    });
  };

  const convertToLeaf = () => {
    onChange({
      name: node.name,
      factors: [`${node.name}_f1`, `${node.name}_f2`],
      X: [
        [0, 2],
        [1, 0],
      ],
    });
  };

  return (
    <div className="rounded-lg border border-slate-200 bg-white p-3.5 shadow-xs">
      <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
        <div className="flex items-center gap-2">
          <span className="rounded bg-slate-100 px-2 py-0.5 text-xs font-semibold text-slate-700">
            Nível {depth}
          </span>
          <input
            type="text"
            value={node.name}
            onChange={(e) => onChange({ ...node, name: e.target.value })}
            aria-label="Nome do subsistema"
            className="rounded-md border border-slate-300 px-2.5 py-1 text-sm font-semibold text-slate-900 focus:border-sky-600 focus:outline-none"
          />
        </div>

        <div className="flex flex-wrap items-center gap-2">
          {depth === 2 && !isComposite && (
            <button
              type="button"
              onClick={convertToComposite}
              className="inline-flex items-center gap-1 rounded-md border border-amber-300 bg-amber-50 px-2.5 py-1 text-xs font-medium text-amber-900 hover:bg-amber-100"
            >
              <FolderTree className="h-3.5 w-3.5" aria-hidden="true" />
              Subdividir (multi-nível L≥3)
            </button>
          )}
          {isComposite && (
            <button
              type="button"
              onClick={convertToLeaf}
              className="inline-flex items-center gap-1 rounded-md border border-slate-300 bg-slate-50 px-2.5 py-1 text-xs font-medium text-slate-700 hover:bg-slate-100"
            >
              Voltar a subsistema simples
            </button>
          )}
          {canRemove && (
            <button
              type="button"
              onClick={onRemove}
              aria-label={`Remover subsistema ${node.name}`}
              className="inline-flex items-center gap-1 rounded-md border border-rose-200 bg-rose-50 px-2 py-1 text-xs font-medium text-rose-700 hover:bg-rose-100"
            >
              <Trash2 className="h-3.5 w-3.5" aria-hidden="true" />
              Remover
            </button>
          )}
        </div>
      </div>

      {isComposite && node.subsystems && node.X_sup ? (
        <div className="space-y-3 border-l-2 border-sky-300 pl-3">
          <div className="rounded-md bg-sky-50 px-3 py-2 text-xs text-sky-900">
            <strong>Estrutura multinível (L ≥ 3):</strong> agregada de baixo para cima segundo o
            Algoritmo 2 de Du &amp; Li (2021, Seção 4.4).
          </div>
          <MatrixEditor
            labels={node.subsystems.map((s) => s.name || "Sub")}
            matrix={node.X_sup}
            onChange={(nextSup) => onChange({ ...node, X_sup: nextSup })}
            lockDiagonal={false}
            scaleMax={scaleMax}
            compact
            caption={`Matriz superior interna de "${node.name}" (diagonal = influência interna x_qq)`}
          />
          <div className="space-y-2">
            {node.subsystems.map((child, idx) => (
              <SubsystemBranchEditor
                key={idx}
                node={child}
                depth={depth + 1}
                scaleMax={scaleMax}
                canRemove={(node.subsystems?.length ?? 0) > 2}
                onChange={(nextChild) => {
                  const nextChildren = node.subsystems!.map((c, cIdx) =>
                    cIdx === idx ? nextChild : c
                  );
                  onChange({ ...node, subsystems: nextChildren });
                }}
                onRemove={() => {
                  if ((node.subsystems?.length ?? 0) <= 2) return;
                  const nextChildren = node.subsystems!.filter((_, cIdx) => cIdx !== idx);
                  const nextSup = node.X_sup!
                    .filter((_, r) => r !== idx)
                    .map((row) => row.filter((_, c) => c !== idx));
                  onChange({ ...node, subsystems: nextChildren, X_sup: nextSup });
                }}
              />
            ))}
          </div>
        </div>
      ) : (
        <div className="space-y-3">
          <div className="flex flex-wrap items-center gap-2">
            {factors.map((f, fIdx) => (
              <div key={fIdx} className="flex items-center gap-1 rounded-md border border-slate-200 bg-slate-50 px-2 py-1">
                <input
                  type="text"
                  value={f}
                  onChange={(e) => {
                    const nextF = factors.map((item, i) => (i === fIdx ? e.target.value : item));
                    onChange({ ...node, factors: nextF });
                  }}
                  aria-label={`Nome do fator ${fIdx + 1} em ${node.name}`}
                  className="w-28 bg-transparent text-xs font-medium text-slate-800 focus:outline-none"
                />
                {factors.length > 2 && (
                  <button
                    type="button"
                    onClick={() => {
                      const nextF = factors.filter((_, i) => i !== fIdx);
                      const nextX = matrix
                        .filter((_, r) => r !== fIdx)
                        .map((row) => row.filter((_, c) => c !== fIdx));
                      onChange({ ...node, factors: nextF, X: nextX });
                    }}
                    aria-label={`Remover fator ${f}`}
                    className="text-slate-400 hover:text-rose-600"
                  >
                    ×
                  </button>
                )}
              </div>
            ))}
            <button
              type="button"
              onClick={() => {
                const nextF = [...factors, `${node.name}_f${factors.length + 1}`];
                onChange({ ...node, factors: nextF, X: resizeMatrix(matrix, nextF.length) });
              }}
              className="inline-flex items-center gap-1 rounded-md border border-slate-300 bg-white px-2 py-1 text-xs font-medium text-slate-700 hover:bg-slate-100"
            >
              <Plus className="h-3 w-3" aria-hidden="true" />
              Fator
            </button>
          </div>

          <MatrixEditor
            labels={factors}
            matrix={matrix}
            onChange={(nextX) => onChange({ ...node, X: nextX })}
            lockDiagonal
            scaleMax={scaleMax}
            compact
            caption={`Influência interna em "${node.name}" (diagonal bloqueada em 0)`}
          />
        </div>
      )}
    </div>
  );
}

export function HierarchicalEditor({
  rules,
  onChangeRules,
  scaleMax,
}: HierarchicalEditorProps) {
  const totalFactors = countTreeStats(rules[0]?.subsystems ?? []).factors;
  const totalNeeded = rules.reduce(
    (acc, r) => acc + countTreeStats(r.subsystems).judgments,
    0
  );
  const classicEquiv = totalFactors * Math.max(0, totalFactors - 1);
  const maxDepth = Math.max(...rules.map((r) => countTreeStats(r.subsystems).maxDepth));
  const weightsSum = rules.reduce((acc, r) => acc + r.weight, 0);

  const addRule = () => {
    const template = rules[0];
    const nextWeight = Number((1 / (rules.length + 1)).toFixed(4));
    const updated = rules.map((r) => ({ ...r, weight: nextWeight }));
    updated.push({
      weight: Number((1 - nextWeight * rules.length).toFixed(4)),
      X_sup: template.X_sup.map((row) => [...row]),
      subsystems: JSON.parse(JSON.stringify(template.subsystems)) as SubsystemNode[],
    });
    onChangeRules(updated);
  };

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-sky-200 bg-sky-50 px-4 py-3 text-sm text-sky-950">
        <div>
          <span className="font-semibold">Calculadora de julgamentos:</span>{" "}
          <strong>{totalNeeded}</strong> preenchimentos contra{" "}
          <strong>{classicEquiv}</strong> no DEMATEL clássico (
          {classicEquiv > 0 ? `${((totalNeeded / classicEquiv) * 100).toFixed(1)}%` : "—"} do esforço).
        </div>
        <div className="flex items-center gap-2 text-xs">
          <Layers className="h-4 w-4 text-sky-700" aria-hidden="true" />
          <span>Profundidade atual: {maxDepth} níveis</span>
        </div>
      </div>

      {rules.length > 1 && Math.abs(weightsSum - 1) > 1e-3 && (
        <p role="alert" className="rounded-lg bg-rose-50 px-3 py-2 text-xs font-medium text-rose-800">
          Os pesos das regras de influência devem somar 1,0 (soma atual: {weightsSum.toFixed(3)}).
        </p>
      )}

      {rules.map((rule, rIdx) => (
        <div key={rIdx} className="space-y-4 rounded-xl border border-slate-200 bg-slate-50 p-4">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <div className="flex items-center gap-3">
              <h3 className="text-sm font-bold text-slate-900">
                {rules.length > 1 ? `Regra de influência #${rIdx + 1}` : "Estrutura hierárquica (IDR)"}
              </h3>
              {rules.length > 1 && (
                <label className="flex items-center gap-1.5 text-xs font-medium text-slate-700">
                  Peso w_{rIdx + 1}:
                  <input
                    type="number"
                    min={0}
                    max={1}
                    step="0.05"
                    value={rule.weight}
                    onChange={(e) => {
                      const val = Number(e.target.value) || 0;
                      onChangeRules(
                        rules.map((item, i) => (i === rIdx ? { ...item, weight: val } : item))
                      );
                    }}
                    className="w-20 rounded border border-slate-300 bg-white px-2 py-1 text-center text-xs"
                  />
                </label>
              )}
            </div>

            <div className="flex items-center gap-2">
              <button
                type="button"
                onClick={() => {
                  const nextSubs: SubsystemNode[] = [
                    ...rule.subsystems,
                    {
                      name: `Subsistema ${rule.subsystems.length + 1}`,
                      factors: [
                        `s${rule.subsystems.length + 1}_1`,
                        `s${rule.subsystems.length + 1}_2`,
                      ],
                      X: [
                        [0, 1],
                        [1, 0],
                      ],
                    },
                  ];
                  const nextSup = resizeMatrix(rule.X_sup, nextSubs.length);
                  onChangeRules(
                    rules.map((item, i) =>
                      i === rIdx ? { ...item, subsystems: nextSubs, X_sup: nextSup } : item
                    )
                  );
                }}
                className="inline-flex items-center gap-1 rounded-md border border-slate-300 bg-white px-2.5 py-1.5 text-xs font-medium text-slate-700 hover:bg-slate-100"
              >
                <Plus className="h-3.5 w-3.5" aria-hidden="true" />
                Subsistema
              </button>
              {rIdx === 0 && (
                <button
                  type="button"
                  onClick={addRule}
                  className="inline-flex items-center gap-1 rounded-md border border-sky-300 bg-sky-50 px-2.5 py-1.5 text-xs font-medium text-sky-900 hover:bg-sky-100"
                >
                  <Plus className="h-3.5 w-3.5" aria-hidden="true" />
                  Adicionar regra (Def. 7)
                </button>
              )}
              {rules.length > 1 && (
                <button
                  type="button"
                  onClick={() => onChangeRules(rules.filter((_, i) => i !== rIdx))}
                  className="rounded-md border border-rose-200 bg-rose-50 px-2.5 py-1.5 text-xs font-medium text-rose-700 hover:bg-rose-100"
                >
                  Remover regra
                </button>
              )}
            </div>
          </div>

          <div>
            <div className="mb-1.5 flex items-center text-xs font-semibold text-slate-700">
              <span>Nível superior (X_sup): influência entre subsistemas e interna na diagonal</span>
              <GlossaryTooltip term="idr" />
            </div>
            <MatrixEditor
              labels={rule.subsystems.map((s) => s.name || "Subsistema")}
              matrix={rule.X_sup}
              onChange={(nextSup) =>
                onChangeRules(
                  rules.map((item, i) => (i === rIdx ? { ...item, X_sup: nextSup } : item))
                )
              }
              lockDiagonal={false}
              scaleMax={scaleMax}
              caption="Atenção: diferentemente das matrizes de fatores, na matriz X_sup a diagonal x_qq representa a influência interna do subsistema (pode ser > 0)."
            />
          </div>

          <div className="space-y-3">
            {rule.subsystems.map((sub, sIdx) => (
              <SubsystemBranchEditor
                key={sIdx}
                node={sub}
                depth={2}
                scaleMax={scaleMax}
                canRemove={rule.subsystems.length > 2}
                onChange={(nextSub) => {
                  const nextSubs = rule.subsystems.map((s, i) => (i === sIdx ? nextSub : s));
                  onChangeRules(
                    rules.map((item, i) => (i === rIdx ? { ...item, subsystems: nextSubs } : item))
                  );
                }}
                onRemove={() => {
                  if (rule.subsystems.length <= 2) return;
                  const nextSubs = rule.subsystems.filter((_, i) => i !== sIdx);
                  const nextSup = rule.X_sup
                    .filter((_, r) => r !== sIdx)
                    .map((row) => row.filter((_, c) => c !== sIdx));
                  onChangeRules(
                    rules.map((item, i) =>
                      i === rIdx ? { ...item, subsystems: nextSubs, X_sup: nextSup } : item
                    )
                  );
                }}
              />
            ))}
          </div>
        </div>
      ))}
    </div>
  );
}
