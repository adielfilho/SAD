"use client";

import { useRef } from "react";

interface MatrixEditorProps {
  labels: string[];
  matrix: number[][];
  onChange: (next: number[][]) => void;
  lockDiagonal?: boolean;
  scaleMax?: number;
  caption?: string;
  compact?: boolean;
}

export function MatrixEditor({
  labels,
  matrix,
  onChange,
  lockDiagonal = true,
  scaleMax = 4,
  caption,
  compact = false,
}: MatrixEditorProps) {
  const inputsRef = useRef<Record<string, HTMLInputElement | null>>({});
  const n = labels.length;

  const updateCell = (row: number, col: number, raw: string) => {
    const parsed = raw === "" ? 0 : Number(raw.replace(",", "."));
    const safe = Number.isFinite(parsed)
      ? Math.max(0, Math.min(scaleMax, parsed))
      : 0;
    const next = matrix.map((r, rIdx) =>
      rIdx === row ? r.map((v, cIdx) => (cIdx === col ? safe : v)) : r
    );
    onChange(next);
  };

  const handleKeyDown = (
    e: React.KeyboardEvent<HTMLInputElement>,
    row: number,
    col: number
  ) => {
    let targetRow = row;
    let targetCol = col;
    if (e.key === "ArrowUp") targetRow = Math.max(0, row - 1);
    else if (e.key === "ArrowDown") targetRow = Math.min(n - 1, row + 1);
    else if (e.key === "ArrowLeft") targetCol = Math.max(0, col - 1);
    else if (e.key === "ArrowRight") targetCol = Math.min(n - 1, col + 1);
    else return;

    e.preventDefault();
    const target = inputsRef.current[`${targetRow}-${targetCol}`];
    target?.focus();
    target?.select();
  };

  return (
    <div className="overflow-x-auto rounded-lg border border-slate-200 bg-white">
      <table className="min-w-full border-collapse text-sm">
        {caption && (
          <caption className="bg-slate-50 px-3 py-2 text-left text-xs font-medium text-slate-600">
            {caption}
          </caption>
        )}
        <thead>
          <tr className="border-b border-slate-200 bg-slate-100 text-xs font-semibold text-slate-700">
            <th scope="col" className="px-3 py-2 text-left">
              De \ Para
            </th>
            {labels.map((lbl, cIdx) => (
              <th
                key={`${lbl}-${cIdx}`}
                scope="col"
                className="min-w-[76px] px-2 py-2 text-center"
                title={lbl}
              >
                <span className="inline-block max-w-[110px] truncate">{lbl}</span>
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {labels.map((rowLbl, rIdx) => (
            <tr key={`${rowLbl}-${rIdx}`} className="border-b border-slate-100 last:border-none">
              <th
                scope="row"
                className="bg-slate-50 px-3 py-1.5 text-left text-xs font-semibold text-slate-800"
                title={rowLbl}
              >
                <span className="inline-block max-w-[140px] truncate">{rowLbl}</span>
              </th>
              {labels.map((colLbl, cIdx) => {
                const isDiag = rIdx === cIdx;
                const val = matrix[rIdx]?.[cIdx] ?? 0;
                const disabled = lockDiagonal && isDiag;
                const tint =
                  disabled
                    ? "bg-slate-100 text-slate-400"
                    : val >= 3
                      ? "bg-sky-50 font-semibold text-sky-950"
                      : val > 0
                        ? "bg-white text-slate-900"
                        : "bg-white text-slate-500";

                return (
                  <td key={`${rIdx}-${cIdx}`} className="p-1 text-center">
                    <input
                      ref={(el) => {
                        inputsRef.current[`${rIdx}-${cIdx}`] = el;
                      }}
                      type="number"
                      min={0}
                      max={scaleMax}
                      step="any"
                      disabled={disabled}
                      value={disabled ? 0 : val}
                      onChange={(e) => updateCell(rIdx, cIdx, e.target.value)}
                      onKeyDown={(e) => handleKeyDown(e, rIdx, cIdx)}
                      aria-label={`Influência de ${rowLbl} sobre ${colLbl}`}
                      className={`w-full rounded border border-slate-200 text-center transition focus:border-sky-600 focus:outline-none focus:ring-2 focus:ring-sky-200 ${
                        compact ? "px-1 py-1 text-xs" : "px-2 py-1.5 text-sm"
                      } ${tint}`}
                    />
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
