export type ThetaMode = "mean" | "mean_std" | "manual";

export interface ThetaConfig {
  mode: ThetaMode;
  value?: number | null;
}

export interface ClassicSolvePayload {
  factors: string[];
  matrices: number[][][];
  expert_weights?: number[] | null;
  scale_max?: number;
  epsilon?: number;
  theta: ThetaConfig;
}

export interface SubsystemNode {
  name: string;
  factors?: string[] | null;
  X?: number[][] | null;
  subsystems?: SubsystemNode[] | null;
  X_sup?: number[][] | null;
}

export interface RuleInput {
  weight: number;
  X_sup: number[][];
  subsystems: SubsystemNode[];
}

export interface HierarchicalSolvePayload {
  subsystems?: SubsystemNode[] | null;
  X_sup?: number[][] | null;
  rules?: RuleInput[] | null;
  scale_max?: number;
  epsilon?: number;
  mu?: number | null;
  theta: ThetaConfig;
}

export interface ArrowItem {
  i: number;
  j: number;
  t: number;
}

export interface PathSeriesItem {
  i: number;
  j: number;
  direct: number;
  x2: number;
  x3: number;
  x4: number;
  cumulative_4: number;
  total: number;
  ratio: number | null;
}

export interface JudgmentsInfo {
  needed: number;
  classic_equivalent: number;
  ratio: number;
}

export interface ClassicSolveResponse {
  factors: string[];
  Z: number[][];
  X: number[][];
  s: number;
  spectral_radius: number;
  epsilon: number;
  T: number[][];
  R: number[];
  C: number[];
  prominence: number[];
  relation: number[];
  roles: string[];
  mean_prominence: number;
  quadrants: string[];
  weights: number[];
  theta: number;
  theta_mode: ThetaMode;
  arrows: ArrowItem[];
  judgments: JudgmentsInfo;
  paths_series?: PathSeriesItem[];
}

export interface CriticalFactorItem {
  index: number;
  factor: string;
  subsystem: string;
  prominence: number;
}

export interface HierarchicalSolveResponse {
  factors: string[];
  subsystem_by_factor: string[];
  deltas: Record<string, number>;
  z_by_subsystem: Record<string, number[]>;
  super_matrix: number[][];
  X: number[][];
  s: number;
  spectral_radius: number;
  epsilon: number;
  T: number[][];
  R: number[];
  C: number[];
  prominence: number[];
  relation: number[];
  roles: string[];
  mean_prominence: number;
  quadrants: string[];
  weights: number[];
  theta: number;
  theta_mode: ThetaMode;
  arrows: ArrowItem[];
  mu: number | null;
  critical_factors: CriticalFactorItem[] | null;
  depth: number;
  warnings: string[];
  judgments: JudgmentsInfo;
  rules_summary?: Array<{
    rule_index: number;
    weight: number;
    deltas: Record<string, number>;
    super_matrix: number[][];
    T: number[][];
  }>;
}

export interface ExamplesResponse {
  classic_4x4: ClassicSolvePayload & { title: string; source: string };
  hierarchical_5x5: HierarchicalSolvePayload & { title: string; source: string };
}

export interface ImportCsvClassicResponse {
  kind: "classic";
  factors: string[];
  matrices: number[][][];
  expert_names?: string[];
  warnings: string[];
}

export interface ImportCsvHierarchicalResponse {
  kind: "hierarchical";
  subsystems?: SubsystemNode[];
  X_sup?: number[][];
  rules?: RuleInput[];
  epsilon?: number;
  warnings: string[];
}

export type ImportCsvResponse = ImportCsvClassicResponse | ImportCsvHierarchicalResponse;
