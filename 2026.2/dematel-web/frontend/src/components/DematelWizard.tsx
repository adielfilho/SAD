"use client";

import {
  AlertTriangle,
  ArrowLeft,
  ArrowRight,
  CheckCircle2,
  Copy,
  Download,
  FileText,
  Loader2,
  Plus,
  Play,
  RefreshCw,
  Sparkles,
  Trash2,
} from "lucide-react";
import { useEffect, useState } from "react";

import {
  ApiError,
  checkHealth,
  downloadCsvExport,
  downloadPdfExport,
  fetchExamples,
  solveClassic,
  solveHierarchical,
} from "@/lib/api";
import type {
  ClassicSolveResponse,
  HierarchicalSolveResponse,
  ImportCsvResponse,
  RuleInput,
  ThetaMode,
} from "@/lib/types";

import { CsvDropzone } from "./CsvDropzone";
import { GlossaryTooltip } from "./GlossaryTooltip";
import { HierarchicalEditor } from "./HierarchicalEditor";
import { IrmChart } from "./IrmChart";
import { MatrixEditor } from "./MatrixEditor";
import { MatrixHeatmap } from "./MatrixHeatmap";
import { ResultsCharts } from "./ResultsCharts";

type WizardStep = 1 | 2 | 3 | 4;
type AnalysisMode = "classic" | "hierarchical";

const DEFAULT_CLASSIC_FACTORS = [
  "Requisitos claros",
  "Experiência da equipe",
  "Qualidade do código",
  "Satisfação do cliente",
];

const DEFAULT_CLASSIC_MATRIX = [
  [0, 3, 2, 3],
  [1, 0, 4, 2],
  [0, 1, 0, 4],
  [2, 0, 1, 0],
];

const DEFAULT_HIER_RULES: RuleInput[] = [
  {
    weight: 1.0,
    X_sup: [
      [3, 4],
      [1, 2],
    ],
    subsystems: [
      {
        name: "Subsistema F1",
        factors: ["f1", "f2"],
        X: [
          [0, 0],
          [2, 0],
        ],
      },
      {
        name: "Subsistema F2",
        factors: ["f3", "f4", "f5"],
        X: [
          [0, 2, 0],
          [0, 0, 1],
          [3, 0, 0],
        ],
      },
    ],
  },
];

function resizeSquare(mat: number[][], newSize: number): number[][] {
  return Array.from({ length: newSize }, (_, i) =>
    Array.from({ length: newSize }, (_, j) => (i === j ? 0 : (mat[i]?.[j] ?? 0)))
  );
}

export function DematelWizard() {
  const [step, setStep] = useState<WizardStep>(1);
  const [mode, setMode] = useState<AnalysisMode>("classic");

  // Saúde / cold start do backend
  const [serverState, setServerState] = useState<"checking" | "ready" | "sleeping">("checking");

  // Estado clássico
  const [classicFactors, setClassicFactors] = useState<string[]>(DEFAULT_CLASSIC_FACTORS);
  const [classicMatrices, setClassicMatrices] = useState<number[][][]>([DEFAULT_CLASSIC_MATRIX]);
  const [useExpertWeights, setUseExpertWeights] = useState(false);
  const [expertWeights, setExpertWeights] = useState<number[]>([1.0]);
  const [classicEpsilon, setClassicEpsilon] = useState<number>(0);

  // Estado hierárquico
  const [hierRules, setHierRules] = useState<RuleInput[]>(DEFAULT_HIER_RULES);
  const [hierEpsilon, setHierEpsilon] = useState<number>(1e-5);
  const [hierMu, setHierMu] = useState<string>("1.0");

  // Comuns
  const [scaleMax, setScaleMax] = useState<number>(4);
  const [thetaMode, setThetaMode] = useState<ThetaMode>("mean");
  const [thetaManual, setThetaManual] = useState<number>(0.3);

  // Resultados e feedback
  const [loading, setLoading] = useState(false);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);
  const [importNotices, setImportNotices] = useState<string[]>([]);
  const [classicResult, setClassicResult] = useState<ClassicSolveResponse | null>(null);
  const [hierResult, setHierResult] = useState<HierarchicalSolveResponse | null>(null);

  // Exportação
  const [decimalComma, setDecimalComma] = useState(true);
  const [exporting, setExporting] = useState<"csv" | "pdf" | null>(null);
  const [copiedJson, setCopiedJson] = useState(false);

  const pingServer = async () => {
    setServerState("checking");
    const slowTimer = setTimeout(() => {
      setServerState((prev) => (prev === "checking" ? "sleeping" : prev));
    }, 1200);
    try {
      await checkHealth(20000);
      setServerState("ready");
    } catch {
      setServerState("sleeping");
    } finally {
      clearTimeout(slowTimer);
    }
  };

  useEffect(() => {
    void pingServer();
  }, []);

  const activeResult = mode === "classic" ? classicResult : hierResult;

  const runSolve = async (
    targetMode: AnalysisMode = mode,
    overrideClassic?: { factors: string[]; matrices: number[][][]; epsilon: number },
    overrideHier?: { rules: RuleInput[]; epsilon: number; mu: number | null }
  ) => {
    setErrorMsg(null);
    setLoading(true);
    try {
      if (targetMode === "classic") {
        const factors = overrideClassic?.factors ?? classicFactors;
        const matrices = overrideClassic?.matrices ?? classicMatrices;
        const eps = overrideClassic?.epsilon ?? classicEpsilon;
        const res = await solveClassic({
          factors,
          matrices,
          expert_weights: !overrideClassic && useExpertWeights ? expertWeights : null,
          scale_max: scaleMax,
          epsilon: eps,
          theta: {
            mode: thetaMode,
            value: thetaMode === "manual" ? thetaManual : null,
          },
        });
        setClassicResult(res);
      } else {
        const rulesToUse = overrideHier?.rules ?? hierRules;
        const eps = overrideHier?.epsilon ?? hierEpsilon;
        const muParsed =
          overrideHier !== undefined
            ? overrideHier.mu
            : hierMu.trim() === ""
              ? null
              : Number(hierMu.replace(",", "."));
        const payload =
          rulesToUse.length === 1
            ? {
                subsystems: rulesToUse[0].subsystems,
                X_sup: rulesToUse[0].X_sup,
                scale_max: scaleMax,
                epsilon: eps,
                mu: muParsed,
                theta: {
                  mode: thetaMode,
                  value: thetaMode === "manual" ? thetaManual : null,
                },
              }
            : {
                rules: rulesToUse,
                scale_max: scaleMax,
                epsilon: eps,
                mu: muParsed,
                theta: {
                  mode: thetaMode,
                  value: thetaMode === "manual" ? thetaManual : null,
                },
              };
        const res = await solveHierarchical(payload);
        setHierResult(res);
      }
      setStep(3);
    } catch (err) {
      if (err instanceof ApiError) {
        setErrorMsg(err.message);
      } else {
        setErrorMsg("Erro inesperado ao calcular. Verifique se o servidor está ativo.");
      }
    } finally {
      setLoading(false);
    }
  };

  const handleLoadExample = async (exampleKey: "classic_4x4" | "hierarchical_5x5", autoSolve: boolean) => {
    setErrorMsg(null);
    setImportNotices([]);
    try {
      const examples = await fetchExamples();
      if (exampleKey === "classic_4x4") {
        const ex = examples.classic_4x4;
        setMode("classic");
        setClassicFactors(ex.factors);
        setClassicMatrices(ex.matrices);
        setUseExpertWeights(false);
        setExpertWeights([1.0]);
        setClassicEpsilon(ex.epsilon ?? 0);
        setThetaMode("mean");
        if (autoSolve) {
          await runSolve("classic", {
            factors: ex.factors,
            matrices: ex.matrices,
            epsilon: ex.epsilon ?? 0,
          });
        } else {
          setStep(2);
        }
      } else {
        const ex = examples.hierarchical_5x5;
        const loadedRule: RuleInput = {
          weight: 1.0,
          X_sup: ex.X_sup ?? [[3, 4], [1, 2]],
          subsystems: ex.subsystems ?? DEFAULT_HIER_RULES[0].subsystems,
        };
        setMode("hierarchical");
        setHierRules([loadedRule]);
        setHierEpsilon(ex.epsilon ?? 1e-5);
        setHierMu(ex.mu !== null && ex.mu !== undefined ? String(ex.mu) : "1.0");
        setThetaMode("mean");
        if (autoSolve) {
          await runSolve("hierarchical", undefined, {
            rules: [loadedRule],
            epsilon: ex.epsilon ?? 1e-5,
            mu: ex.mu ?? 1.0,
          });
        } else {
          setStep(2);
        }
      }
    } catch (err) {
      if (err instanceof ApiError) setErrorMsg(err.message);
      else setErrorMsg("Não foi possível carregar o exemplo do servidor.");
    }
  };

  const handleCsvImported = (data: ImportCsvResponse) => {
    setErrorMsg(null);
    setImportNotices(data.warnings ?? []);
    if (data.kind === "classic") {
      setMode("classic");
      setClassicFactors(data.factors);
      setClassicMatrices(data.matrices);
      const count = data.matrices.length;
      const uniform = Array.from({ length: count }, () => Number((1 / count).toFixed(4)));
      setExpertWeights(uniform);
      setUseExpertWeights(false);
    } else {
      setMode("hierarchical");
      if (data.rules && data.rules.length > 0) {
        setHierRules(data.rules);
      } else if (data.subsystems && data.X_sup) {
        setHierRules([{ weight: 1.0, subsystems: data.subsystems, X_sup: data.X_sup }]);
      }
      if (data.epsilon !== undefined) setHierEpsilon(data.epsilon);
    }
  };

  const addClassicFactor = () => {
    if (classicFactors.length >= 100) return;
    const nextFactors = [...classicFactors, `Fator ${classicFactors.length + 1}`];
    setClassicFactors(nextFactors);
    setClassicMatrices(classicMatrices.map((m) => resizeSquare(m, nextFactors.length)));
  };

  const removeClassicFactor = (idx: number) => {
    if (classicFactors.length <= 2) return;
    setClassicFactors(classicFactors.filter((_, i) => i !== idx));
    setClassicMatrices(
      classicMatrices.map((m) =>
        m.filter((_, r) => r !== idx).map((row) => row.filter((_, c) => c !== idx))
      )
    );
  };

  const addExpertMatrix = () => {
    const n = classicFactors.length;
    const zero = Array.from({ length: n }, () => Array.from({ length: n }, () => 0));
    const nextMats = [...classicMatrices, zero];
    setClassicMatrices(nextMats);
    const count = nextMats.length;
    setExpertWeights(Array.from({ length: count }, () => Number((1 / count).toFixed(4))));
  };

  const removeExpertMatrix = (idx: number) => {
    if (classicMatrices.length <= 1) return;
    const nextMats = classicMatrices.filter((_, i) => i !== idx);
    setClassicMatrices(nextMats);
    const count = nextMats.length;
    setExpertWeights(Array.from({ length: count }, () => Number((1 / count).toFixed(4))));
  };

  const criticalSet = new Set<number>(
    hierResult?.critical_factors?.map((c) => c.index) ?? []
  );

  return (
    <div className="mx-auto max-w-6xl px-4 py-8">
      {/* Cabeçalho */}
      <header className="mb-6 flex flex-wrap items-center justify-between gap-4 border-b border-slate-200 pb-5">
        <div>
          <span className="inline-block rounded-full bg-sky-100 px-3 py-0.5 text-xs font-semibold text-sky-900">
            CIN0192 · Sistemas de Informação (SAD) — CIn-UFPE
          </span>
          <h1 className="mt-2 text-2xl font-bold tracking-tight text-slate-900 sm:text-3xl">
            DEMATEL Web — Análise de Causa e Efeito
          </h1>
          <p className="mt-1 text-sm text-slate-600">
            Descubra quais fatores impulsionam o seu sistema (causas) e quais dependem dos demais
            (efeitos), com DEMATEL clássico e hierárquico (IDR).
          </p>
        </div>

        <div className="flex items-center gap-2 text-xs">
          {serverState === "checking" && (
            <span className="inline-flex items-center gap-1.5 rounded-full bg-slate-100 px-3 py-1 font-medium text-slate-700">
              <Loader2 className="h-3.5 w-3.5 animate-spin" aria-hidden="true" />
              Conectando ao servidor…
            </span>
          )}
          {serverState === "sleeping" && (
            <button
              type="button"
              onClick={() => void pingServer()}
              className="inline-flex items-center gap-1.5 rounded-full bg-amber-100 px-3 py-1 font-medium text-amber-900 hover:bg-amber-200"
            >
              <RefreshCw className="h-3.5 w-3.5" aria-hidden="true" />
              Acordando o servidor… (tentar novamente)
            </button>
          )}
          {serverState === "ready" && (
            <span className="inline-flex items-center gap-1.5 rounded-full bg-emerald-100 px-3 py-1 font-medium text-emerald-900">
              <CheckCircle2 className="h-3.5 w-3.5" aria-hidden="true" />
              Servidor pronto (sem armazenamento de dados)
            </span>
          )}
        </div>
      </header>

      {/* Barra de progresso do assistente */}
      <nav aria-label="Etapas da análise" className="mb-6 grid grid-cols-2 gap-2 sm:grid-cols-4">
        {(
          [
            [1, "1. Escolha o modo"],
            [2, "2. Fatores e notas"],
            [3, "3. Resultados"],
            [4, "4. Exportar"],
          ] as const
        ).map(([num, label]) => {
          const disabled = (num === 3 || num === 4) && !activeResult;
          const active = step === num;
          return (
            <button
              key={num}
              type="button"
              disabled={disabled}
              onClick={() => setStep(num)}
              className={`rounded-lg border px-3 py-2.5 text-left text-xs font-semibold transition sm:text-sm ${
                active
                  ? "border-slate-900 bg-slate-900 text-white"
                  : disabled
                    ? "cursor-not-allowed border-slate-200 bg-slate-100 text-slate-400"
                    : "border-slate-200 bg-white text-slate-700 hover:border-slate-400"
              }`}
            >
              {label}
            </button>
          );
        })}
      </nav>

      {errorMsg && (
        <div
          role="alert"
          className="mb-5 flex items-start gap-2 rounded-xl border border-rose-200 bg-rose-50 px-4 py-3 text-sm text-rose-900"
        >
          <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0" aria-hidden="true" />
          <span>{errorMsg}</span>
        </div>
      )}

      {/* ETAPA 1: ESCOLHA O MODO */}
      {step === 1 && (
        <section className="space-y-6">
          <div className="grid gap-4 md:grid-cols-2">
            <div
              className={`rounded-xl border-2 p-5 transition ${
                mode === "classic"
                  ? "border-sky-700 bg-white shadow-sm"
                  : "border-slate-200 bg-white hover:border-slate-300"
              }`}
            >
              <div className="flex items-center justify-between">
                <h2 className="text-lg font-bold text-slate-900">DEMATEL Clássico</h2>
                <span className="rounded-full bg-slate-100 px-2.5 py-0.5 text-xs font-medium text-slate-700">
                  Si et al. (2018)
                </span>
              </div>
              <p className="mt-2 text-sm text-slate-600">
                Recomendado quando você possui até cerca de 10 fatores e consegue avaliar a
                influência direta entre todos os pares (<strong>N(N−1)</strong> julgamentos).
              </p>
              <ul className="mt-3 list-disc space-y-1 pl-5 text-xs text-slate-600">
                <li>Suporta múltiplos especialistas com média simples ou pesos</li>
                <li>Decomposição direta × indireta (X → X² → X³ → X⁴ → T)</li>
                <li>Cálculo automático de pesos (Eq. 9) e quadrantes</li>
              </ul>
              <div className="mt-4 flex flex-wrap gap-2">
                <button
                  type="button"
                  onClick={() => {
                    setMode("classic");
                    setStep(2);
                  }}
                  className="inline-flex items-center gap-1.5 rounded-lg bg-slate-900 px-4 py-2 text-xs font-semibold text-white hover:bg-slate-800"
                >
                  Usar modo Clássico
                  <ArrowRight className="h-3.5 w-3.5" aria-hidden="true" />
                </button>
                <button
                  type="button"
                  onClick={() => void handleLoadExample("classic_4x4", true)}
                  className="inline-flex items-center gap-1.5 rounded-lg border border-sky-300 bg-sky-50 px-3 py-2 text-xs font-semibold text-sky-900 hover:bg-sky-100"
                >
                  <Sparkles className="h-3.5 w-3.5" aria-hidden="true" />
                  Carregar e calcular exemplo 4×4
                </button>
              </div>
            </div>

            <div
              className={`rounded-xl border-2 p-5 transition ${
                mode === "hierarchical"
                  ? "border-sky-700 bg-white shadow-sm"
                  : "border-slate-200 bg-white hover:border-slate-300"
              }`}
            >
              <div className="flex items-center justify-between">
                <h2 className="text-lg font-bold text-slate-900">
                  DEMATEL Hierárquico (IDR)
                </h2>
                <span className="rounded-full bg-sky-100 px-2.5 py-0.5 text-xs font-medium text-sky-900">
                  Du &amp; Li (2021)
                </span>
              </div>
              <p className="mt-2 text-sm text-slate-600">
                Recomendado para problemas complexos agrupados em subsistemas. Reduz a fadiga dos
                especialistas ao estimar influências cruzadas pela super matriz IDR.
              </p>
              <ul className="mt-3 list-disc space-y-1 pl-5 text-xs text-slate-600">
                <li>Avalia apenas dentro dos subsistemas e no nível superior (X_sup)</li>
                <li>Suporta múltiplas regras de influência (Def. 7) e corte μ</li>
                <li>Suporta múltiplos níveis hierárquicos (Algoritmo 2 de Du &amp; Li, 2021)</li>
              </ul>
              <div className="mt-4 flex flex-wrap gap-2">
                <button
                  type="button"
                  onClick={() => {
                    setMode("hierarchical");
                    setStep(2);
                  }}
                  className="inline-flex items-center gap-1.5 rounded-lg bg-slate-900 px-4 py-2 text-xs font-semibold text-white hover:bg-slate-800"
                >
                  Usar modo Hierárquico
                  <ArrowRight className="h-3.5 w-3.5" aria-hidden="true" />
                </button>
                <button
                  type="button"
                  onClick={() => void handleLoadExample("hierarchical_5x5", true)}
                  className="inline-flex items-center gap-1.5 rounded-lg border border-sky-300 bg-sky-50 px-3 py-2 text-xs font-semibold text-sky-900 hover:bg-sky-100"
                >
                  <Sparkles className="h-3.5 w-3.5" aria-hidden="true" />
                  Carregar e calcular exemplo 5×5
                </button>
              </div>
            </div>
          </div>

          <div className="rounded-xl border border-slate-200 bg-white p-4 text-xs text-slate-600">
            <p className="font-semibold text-slate-800">
              Sobre os dados e premissas científicas
            </p>
            <p className="mt-1 leading-relaxed">
              Escala padrão de influência direta: <strong>0</strong> nenhuma ·{" "}
              <strong>1</strong> baixa · <strong>2</strong> média · <strong>3</strong> alta ·{" "}
              <strong>4</strong> muito alta. O cálculo é totalmente sem estado (seus dados não são
              gravados em banco de dados). No modo hierárquico, a distribuição proporcional à
              proeminência interna é uma premissa de Du &amp; Li (2021) para reduzir julgamentos
              (ex.: de 870 para 153 no caso ASPI).
            </p>
          </div>
        </section>
      )}

      {/* ETAPA 2: FATORES E NOTAS */}
      {step === 2 && (
        <section className="space-y-5">
          <div className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-slate-200 bg-white p-4">
            <div className="flex flex-wrap items-center gap-2">
              <span className="text-sm font-bold text-slate-900">
                Modo ativo:{" "}
                {mode === "classic" ? "DEMATEL Clássico" : "DEMATEL Hierárquico (IDR)"}
              </span>
              <button
                type="button"
                onClick={() => setMode(mode === "classic" ? "hierarchical" : "classic")}
                className="rounded-md border border-slate-300 px-2.5 py-1 text-xs font-medium text-slate-700 hover:bg-slate-100"
              >
                Alternar modo
              </button>
            </div>
            <div className="flex flex-wrap gap-2">
              <button
                type="button"
                onClick={() =>
                  void handleLoadExample(
                    mode === "classic" ? "classic_4x4" : "hierarchical_5x5",
                    false
                  )
                }
                className="rounded-md border border-sky-300 bg-sky-50 px-3 py-1.5 text-xs font-semibold text-sky-900 hover:bg-sky-100"
              >
                Preencher com exemplo {mode === "classic" ? "4×4" : "5×5"}
              </button>
            </div>
          </div>

          <CsvDropzone kind={mode} onImported={handleCsvImported} />

          {importNotices.length > 0 && (
            <div className="rounded-lg border border-sky-200 bg-sky-50 px-4 py-2.5 text-xs text-sky-900">
              {importNotices.map((msg, i) => (
                <p key={i}>{msg}</p>
              ))}
            </div>
          )}

          {mode === "classic" ? (
            <div className="space-y-4">
              <div className="rounded-xl border border-slate-200 bg-white p-4">
                <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
                  <div>
                    <h2 className="flex items-center text-sm font-bold text-slate-900">
                      Fatores analisados ({classicFactors.length})
                      <GlossaryTooltip term="fator" />
                    </h2>
                    <p className="text-xs text-slate-500">
                      Julgamentos por especialista:{" "}
                      <strong>{classicFactors.length * (classicFactors.length - 1)}</strong>{" "}
                      pares.
                      {classicFactors.length >= 10 &&
                        " Atenção: com 10+ fatores o preenchimento completo pode gerar fadiga — considere o modo Hierárquico."}
                    </p>
                  </div>
                  <button
                    type="button"
                    onClick={addClassicFactor}
                    className="inline-flex items-center gap-1 rounded-md bg-slate-900 px-3 py-1.5 text-xs font-semibold text-white hover:bg-slate-800"
                  >
                    <Plus className="h-3.5 w-3.5" aria-hidden="true" />
                    Adicionar fator
                  </button>
                </div>

                <div className="flex flex-wrap gap-2">
                  {classicFactors.map((factor, idx) => (
                    <div
                      key={idx}
                      className="flex items-center gap-1.5 rounded-lg border border-slate-200 bg-slate-50 px-2.5 py-1.5"
                    >
                      <span className="text-xs font-mono text-slate-400">F{idx + 1}</span>
                      <input
                        type="text"
                        value={factor}
                        onChange={(e) =>
                          setClassicFactors(
                            classicFactors.map((item, i) => (i === idx ? e.target.value : item))
                          )
                        }
                        aria-label={`Nome do fator ${idx + 1}`}
                        className="w-36 bg-transparent text-xs font-medium text-slate-900 focus:outline-none"
                      />
                      {classicFactors.length > 2 && (
                        <button
                          type="button"
                          onClick={() => removeClassicFactor(idx)}
                          aria-label={`Remover fator ${factor}`}
                          className="text-slate-400 hover:text-rose-600"
                        >
                          <Trash2 className="h-3.5 w-3.5" aria-hidden="true" />
                        </button>
                      )}
                    </div>
                  ))}
                </div>
              </div>

              <div className="space-y-3 rounded-xl border border-slate-200 bg-white p-4">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div>
                    <h2 className="text-sm font-bold text-slate-900">
                      Matrizes de influência direta ({classicMatrices.length}{" "}
                      {classicMatrices.length === 1 ? "especialista" : "especialistas"})
                    </h2>
                    <p className="text-xs text-slate-500">
                      Escala: 0 nenhuma · 1 baixa · 2 média · 3 alta · 4 muito alta. Use as setas
                      do teclado para navegar.
                    </p>
                  </div>
                  <div className="flex flex-wrap items-center gap-2">
                    {classicMatrices.length > 1 && (
                      <label className="flex items-center gap-1.5 text-xs font-medium text-slate-700">
                        <input
                          type="checkbox"
                          checked={useExpertWeights}
                          onChange={(e) => setUseExpertWeights(e.target.checked)}
                        />
                        Usar pesos por especialista
                      </label>
                    )}
                    <button
                      type="button"
                      onClick={addExpertMatrix}
                      className="inline-flex items-center gap-1 rounded-md border border-slate-300 bg-white px-2.5 py-1.5 text-xs font-medium text-slate-700 hover:bg-slate-100"
                    >
                      <Plus className="h-3.5 w-3.5" aria-hidden="true" />
                      Adicionar especialista
                    </button>
                  </div>
                </div>

                {classicMatrices.map((mat, mIdx) => (
                  <div key={mIdx} className="space-y-2">
                    <div className="flex flex-wrap items-center justify-between gap-2">
                      <span className="text-xs font-semibold text-slate-700">
                        Especialista #{mIdx + 1}
                      </span>
                      <div className="flex items-center gap-3">
                        {useExpertWeights && classicMatrices.length > 1 && (
                          <label className="flex items-center gap-1 text-xs text-slate-700">
                            Peso:
                            <input
                              type="number"
                              min={0}
                              max={1}
                              step="0.05"
                              value={expertWeights[mIdx] ?? 0}
                              onChange={(e) =>
                                setExpertWeights(
                                  expertWeights.map((w, i) =>
                                    i === mIdx ? Number(e.target.value) || 0 : w
                                  )
                                )
                              }
                              className="w-20 rounded border border-slate-300 px-2 py-0.5 text-center text-xs"
                            />
                          </label>
                        )}
                        {classicMatrices.length > 1 && (
                          <button
                            type="button"
                            onClick={() => removeExpertMatrix(mIdx)}
                            className="text-xs font-medium text-rose-700 hover:underline"
                          >
                            Remover matriz
                          </button>
                        )}
                      </div>
                    </div>
                    <MatrixEditor
                      labels={classicFactors}
                      matrix={mat}
                      onChange={(nextMat) =>
                        setClassicMatrices(
                          classicMatrices.map((item, i) => (i === mIdx ? nextMat : item))
                        )
                      }
                      lockDiagonal
                      scaleMax={scaleMax}
                    />
                  </div>
                ))}
              </div>
            </div>
          ) : (
            <HierarchicalEditor
              rules={hierRules}
              onChangeRules={setHierRules}
              scaleMax={scaleMax}
            />
          )}

          {/* Parâmetros técnicos opcionais */}
          <details className="rounded-xl border border-slate-200 bg-white p-4">
            <summary className="cursor-pointer text-xs font-bold text-slate-800">
              Parâmetros avançados (escala, ε de convergência, θ e corte μ)
            </summary>
            <div className="mt-3 grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
              <label className="block text-xs font-medium text-slate-700">
                Nota máxima da escala
                <input
                  type="number"
                  min={1}
                  step={1}
                  value={scaleMax}
                  onChange={(e) => setScaleMax(Math.max(1, Number(e.target.value) || 4))}
                  className="mt-1 w-full rounded-md border border-slate-300 px-2.5 py-1.5 text-sm"
                />
              </label>

              <label className="block text-xs font-medium text-slate-700">
                <span className="inline-flex items-center">
                  Parâmetro ε
                  <GlossaryTooltip term="epsilon" />
                </span>
                <input
                  type="number"
                  min={0}
                  step="0.00001"
                  value={mode === "classic" ? classicEpsilon : hierEpsilon}
                  onChange={(e) => {
                    const val = Math.max(0, Number(e.target.value) || 0);
                    if (mode === "classic") setClassicEpsilon(val);
                    else setHierEpsilon(val);
                  }}
                  className="mt-1 w-full rounded-md border border-slate-300 px-2.5 py-1.5 text-sm"
                />
              </label>

              <label className="block text-xs font-medium text-slate-700">
                <span className="inline-flex items-center">
                  Critério θ inicial
                  <GlossaryTooltip term="theta" />
                </span>
                <select
                  value={thetaMode}
                  onChange={(e) => setThetaMode(e.target.value as ThetaMode)}
                  className="mt-1 w-full rounded-md border border-slate-300 bg-white px-2.5 py-1.5 text-sm"
                >
                  <option value="mean">Média de T</option>
                  <option value="mean_std">Média + 1 desvio-padrão</option>
                  <option value="manual">Manual</option>
                </select>
              </label>

              {thetaMode === "manual" && (
                <label className="block text-xs font-medium text-slate-700">
                  Valor manual de θ
                  <input
                    type="number"
                    step="0.01"
                    value={thetaManual}
                    onChange={(e) => setThetaManual(Number(e.target.value) || 0)}
                    className="mt-1 w-full rounded-md border border-slate-300 px-2.5 py-1.5 text-sm"
                  />
                </label>
              )}

              {mode === "hierarchical" && (
                <label className="block text-xs font-medium text-slate-700">
                  <span className="inline-flex items-center">
                    Limiar μ (fatores críticos)
                    <GlossaryTooltip term="mu" />
                  </span>
                  <input
                    type="text"
                    placeholder="Opcional (ex.: 1.0)"
                    value={hierMu}
                    onChange={(e) => setHierMu(e.target.value)}
                    className="mt-1 w-full rounded-md border border-slate-300 px-2.5 py-1.5 text-sm"
                  />
                </label>
              )}
            </div>
          </details>

          <div className="flex flex-wrap items-center justify-between gap-3 pt-2">
            <button
              type="button"
              onClick={() => setStep(1)}
              className="inline-flex items-center gap-1.5 rounded-lg border border-slate-300 bg-white px-4 py-2.5 text-sm font-semibold text-slate-700 hover:bg-slate-100"
            >
              <ArrowLeft className="h-4 w-4" aria-hidden="true" />
              Voltar
            </button>

            <button
              type="button"
              disabled={loading}
              onClick={() => void runSolve(mode)}
              className="inline-flex items-center gap-2 rounded-lg bg-sky-700 px-6 py-2.5 text-sm font-semibold text-white shadow-sm transition hover:bg-sky-800 disabled:opacity-60"
            >
              {loading ? (
                <>
                  <Loader2 className="h-4 w-4 animate-spin" aria-hidden="true" />
                  Calculando…
                </>
              ) : (
                <>
                  <Play className="h-4 w-4" aria-hidden="true" />
                  Calcular resultados
                </>
              )}
            </button>
          </div>
        </section>
      )}

      {/* ETAPA 3: RESULTADOS */}
      {step === 3 && activeResult && (
        <section className="space-y-6">
          {hierResult?.warnings && hierResult.warnings.length > 0 && (
            <div
              role="note"
              className="flex items-start gap-2 rounded-xl border border-amber-300 bg-amber-50 px-4 py-3 text-sm text-amber-950"
            >
              <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0" aria-hidden="true" />
              <div className="space-y-1">
                {hierResult.warnings.map((w, i) => (
                  <p key={i}>{w}</p>
                ))}
              </div>
            </div>
          )}

          <IrmChart
            factors={activeResult.factors}
            T={activeResult.T}
            prominence={activeResult.prominence}
            relation={activeResult.relation}
            meanProminence={activeResult.mean_prominence}
            initialTheta={activeResult.theta}
            initialThetaMode={activeResult.theta_mode}
            criticalIndices={mode === "hierarchical" ? criticalSet : undefined}
          />

          <ResultsCharts
            factors={activeResult.factors}
            prominence={activeResult.prominence}
            relation={activeResult.relation}
            weights={activeResult.weights}
            pathsSeries={mode === "classic" ? classicResult?.paths_series : undefined}
          />

          <MatrixHeatmap mode={mode} result={activeResult} />

          <div className="flex flex-wrap items-center justify-between gap-3">
            <button
              type="button"
              onClick={() => setStep(2)}
              className="inline-flex items-center gap-1.5 rounded-lg border border-slate-300 bg-white px-4 py-2.5 text-sm font-semibold text-slate-700 hover:bg-slate-100"
            >
              <ArrowLeft className="h-4 w-4" aria-hidden="true" />
              Ajustar notas
            </button>
            <button
              type="button"
              onClick={() => setStep(4)}
              className="inline-flex items-center gap-1.5 rounded-lg bg-slate-900 px-5 py-2.5 text-sm font-semibold text-white hover:bg-slate-800"
            >
              Ir para Exportação
              <ArrowRight className="h-4 w-4" aria-hidden="true" />
            </button>
          </div>
        </section>
      )}

      {/* ETAPA 4: EXPORTAR */}
      {step === 4 && activeResult && (
        <section className="space-y-5">
          <div className="grid gap-4 md:grid-cols-3">
            <div className="rounded-xl border border-slate-200 bg-white p-5">
              <div className="flex items-center gap-2 text-base font-bold text-slate-900">
                <FileText className="h-5 w-5 text-rose-700" aria-hidden="true" />
                Relatório PDF
              </div>
              <p className="mt-2 text-xs leading-relaxed text-slate-600">
                Inclui parâmetros, tabela completa R/C/Proeminência/Relação/Pesos, gráfico IRM,
                ranking de proeminência e matriz T.
              </p>
              <button
                type="button"
                disabled={exporting !== null}
                onClick={async () => {
                  setExporting("pdf");
                  setErrorMsg(null);
                  try {
                    await downloadPdfExport(activeResult, mode);
                  } catch (err) {
                    setErrorMsg(
                      err instanceof ApiError ? err.message : "Falha ao exportar PDF."
                    );
                  } finally {
                    setExporting(null);
                  }
                }}
                className="mt-4 inline-flex w-full items-center justify-center gap-2 rounded-lg bg-slate-900 px-4 py-2.5 text-xs font-semibold text-white hover:bg-slate-800 disabled:opacity-60"
              >
                <Download className="h-4 w-4" aria-hidden="true" />
                {exporting === "pdf" ? "Gerando PDF…" : "Baixar relatório PDF"}
              </button>
            </div>

            <div className="rounded-xl border border-slate-200 bg-white p-5">
              <div className="flex items-center gap-2 text-base font-bold text-slate-900">
                <Download className="h-5 w-5 text-emerald-700" aria-hidden="true" />
                Planilha CSV
              </div>
              <p className="mt-2 text-xs leading-relaxed text-slate-600">
                Arquivo UTF-8 com BOM e separador <code>;</code> contendo indicadores, pesos Eq. 9 e
                matrizes completas.
              </p>
              <label className="mt-3 flex items-center gap-2 text-xs text-slate-700">
                <input
                  type="checkbox"
                  checked={decimalComma}
                  onChange={(e) => setDecimalComma(e.target.checked)}
                />
                Usar vírgula decimal (Excel em português)
              </label>
              <button
                type="button"
                disabled={exporting !== null}
                onClick={async () => {
                  setExporting("csv");
                  setErrorMsg(null);
                  try {
                    await downloadCsvExport(activeResult, mode, decimalComma);
                  } catch (err) {
                    setErrorMsg(
                      err instanceof ApiError ? err.message : "Falha ao exportar CSV."
                    );
                  } finally {
                    setExporting(null);
                  }
                }}
                className="mt-3 inline-flex w-full items-center justify-center gap-2 rounded-lg bg-emerald-700 px-4 py-2.5 text-xs font-semibold text-white hover:bg-emerald-800 disabled:opacity-60"
              >
                <Download className="h-4 w-4" aria-hidden="true" />
                {exporting === "csv" ? "Gerando CSV…" : "Baixar CSV"}
              </button>
            </div>

            <div className="rounded-xl border border-slate-200 bg-white p-5">
              <div className="flex items-center gap-2 text-base font-bold text-slate-900">
                <Copy className="h-5 w-5 text-sky-700" aria-hidden="true" />
                Copiar JSON / Pesos
              </div>
              <p className="mt-2 text-xs leading-relaxed text-slate-600">
                Copie o JSON completo dos resultados (útil para reutilizar os pesos{" "}
                <code>weights</code> em TOPSIS ou AHP).
              </p>
              <button
                type="button"
                onClick={async () => {
                  await navigator.clipboard.writeText(JSON.stringify(activeResult, null, 2));
                  setCopiedJson(true);
                  setTimeout(() => setCopiedJson(false), 2500);
                }}
                className="mt-4 inline-flex w-full items-center justify-center gap-2 rounded-lg border border-slate-300 bg-white px-4 py-2.5 text-xs font-semibold text-slate-800 hover:bg-slate-100"
              >
                <Copy className="h-4 w-4" aria-hidden="true" />
                {copiedJson ? "JSON copiado!" : "Copiar JSON completo"}
              </button>
            </div>
          </div>

          <div className="flex items-center justify-between">
            <button
              type="button"
              onClick={() => setStep(3)}
              className="inline-flex items-center gap-1.5 rounded-lg border border-slate-300 bg-white px-4 py-2.5 text-sm font-semibold text-slate-700 hover:bg-slate-100"
            >
              <ArrowLeft className="h-4 w-4" aria-hidden="true" />
              Voltar aos gráficos
            </button>
          </div>
        </section>
      )}
    </div>
  );
}
