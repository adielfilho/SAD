"use client";

import { Download, FileSpreadsheet, UploadCloud } from "lucide-react";
import { useRef, useState } from "react";

import { ApiError, importCsvFile } from "@/lib/api";
import type { ImportCsvResponse } from "@/lib/types";

interface CsvDropzoneProps {
  kind: "classic" | "hierarchical";
  onImported: (data: ImportCsvResponse) => void;
}

function downloadTemplate(filename: string, content: string) {
  const blob = new Blob(["\ufeff" + content], { type: "text/csv;charset=utf-8;" });
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = filename;
  document.body.appendChild(a);
  a.click();
  a.remove();
  URL.revokeObjectURL(url);
}

const TEMPLATE_CLASSIC_MATRIX = [
  "fator;F1;F2;F3;F4",
  "F1;0;3;2;3",
  "F2;1;0;4;2",
  "F3;0;1;0;4",
  "F4;2;0;1;0",
].join("\n");

const TEMPLATE_CLASSIC_LONG = [
  "especialista;de;para;nota",
  "Especialista_1;Requisitos;Equipe;3",
  "Especialista_1;Equipe;Qualidade;4",
  "Especialista_2;Requisitos;Equipe;2",
  "Especialista_2;Equipe;Qualidade;3",
].join("\n");

const TEMPLATE_HIER_LONG = [
  "nivel;subsistema;de;para;nota",
  "superior;;F1;F1;3",
  "superior;;F1;F2;4",
  "superior;;F2;F1;1",
  "superior;;F2;F2;2",
  "interno;F1;f1;f2;0",
  "interno;F1;f2;f1;2",
  "interno;F2;f3;f4;2",
  "interno;F2;f4;f5;1",
  "interno;F2;f5;f3;3",
].join("\n");

export function CsvDropzone({ kind, onImported }: CsvDropzoneProps) {
  const inputRef = useRef<HTMLInputElement | null>(null);
  const [dragging, setDragging] = useState(false);
  const [loading, setLoading] = useState(false);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  const processFile = async (file: File) => {
    setErrorMsg(null);
    setLoading(true);
    try {
      const parsed = await importCsvFile(file, kind);
      onImported(parsed);
    } catch (err) {
      if (err instanceof ApiError) {
        setErrorMsg(err.message);
      } else {
        setErrorMsg("Não foi possível importar o arquivo selecionado.");
      }
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="rounded-xl border border-slate-200 bg-slate-50 p-4">
      <div className="flex flex-wrap items-center justify-between gap-2 pb-3">
        <div className="flex items-center gap-2 text-sm font-semibold text-slate-800">
          <FileSpreadsheet className="h-4 w-4 text-sky-700" aria-hidden="true" />
          <span>Importar dados via CSV ou ZIP (máx. 1 MB)</span>
        </div>
        <div className="flex flex-wrap gap-2">
          {kind === "classic" ? (
            <>
              <button
                type="button"
                onClick={() => downloadTemplate("modelo_dematel_classico.csv", TEMPLATE_CLASSIC_MATRIX)}
                className="inline-flex items-center gap-1 rounded-md border border-slate-300 bg-white px-2.5 py-1 text-xs font-medium text-slate-700 hover:bg-slate-100"
              >
                <Download className="h-3.5 w-3.5" aria-hidden="true" />
                Modelo matriz
              </button>
              <button
                type="button"
                onClick={() =>
                  downloadTemplate("modelo_dematel_especialistas.csv", TEMPLATE_CLASSIC_LONG)
                }
                className="inline-flex items-center gap-1 rounded-md border border-slate-300 bg-white px-2.5 py-1 text-xs font-medium text-slate-700 hover:bg-slate-100"
              >
                <Download className="h-3.5 w-3.5" aria-hidden="true" />
                Modelo longo (especialistas)
              </button>
            </>
          ) : (
            <button
              type="button"
              onClick={() => downloadTemplate("modelo_dematel_hierarquico.csv", TEMPLATE_HIER_LONG)}
              className="inline-flex items-center gap-1 rounded-md border border-slate-300 bg-white px-2.5 py-1 text-xs font-medium text-slate-700 hover:bg-slate-100"
            >
              <Download className="h-3.5 w-3.5" aria-hidden="true" />
              Modelo hierárquico
            </button>
          )}
        </div>
      </div>

      <div
        role="button"
        tabIndex={0}
        onClick={() => inputRef.current?.click()}
        onKeyDown={(e) => {
          if (e.key === "Enter" || e.key === " ") {
            e.preventDefault();
            inputRef.current?.click();
          }
        }}
        onDragOver={(e) => {
          e.preventDefault();
          setDragging(true);
        }}
        onDragLeave={() => setDragging(false)}
        onDrop={(e) => {
          e.preventDefault();
          setDragging(false);
          const file = e.dataTransfer.files?.[0];
          if (file) void processFile(file);
        }}
        aria-label="Área para arrastar ou selecionar arquivo CSV ou ZIP"
        className={`flex cursor-pointer flex-col items-center justify-center rounded-lg border-2 border-dashed px-4 py-5 text-center transition ${
          dragging
            ? "border-sky-600 bg-sky-50"
            : "border-slate-300 bg-white hover:border-sky-500"
        }`}
      >
        <UploadCloud className="mb-2 h-6 w-6 text-sky-700" aria-hidden="true" />
        <p className="text-sm font-medium text-slate-700">
          {loading
            ? "Processando arquivo…"
            : "Arraste seu arquivo CSV/ZIP aqui ou clique para escolher"}
        </p>
        <p className="mt-1 text-xs text-slate-500">
          {kind === "classic"
            ? "Aceita matriz quadrada (separador , ou ;), formato longo (especialista;de;para;nota) ou ZIP."
            : "Aceita formato longo (nivel;subsistema;de;para;nota) ou ZIP com X_sup.csv e subsistemas."}
        </p>
        <input
          ref={inputRef}
          type="file"
          accept=".csv,.zip"
          className="sr-only"
          onChange={(e) => {
            const file = e.target.files?.[0];
            if (file) void processFile(file);
            e.target.value = "";
          }}
        />
      </div>

      {errorMsg && (
        <p role="alert" className="mt-2 rounded-md bg-rose-50 px-3 py-2 text-xs text-rose-800">
          {errorMsg}
        </p>
      )}
    </div>
  );
}
