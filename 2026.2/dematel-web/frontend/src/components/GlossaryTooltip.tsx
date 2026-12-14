"use client";

import { HelpCircle } from "lucide-react";
import { useState } from "react";

const GLOSSARY: Record<string, { title: string; body: string }> = {
  fator: {
    title: "Fator (critério ou variável)",
    body: "Elemento do problema analisado (ex.: qualidade, prazo, custo). Cada par (i, j) mede o quanto o fator i influencia diretamente o fator j na escala 0 a 4.",
  },
  influencia: {
    title: "Influência direta × indireta",
    body: "A influência direta (X) vem da nota dada pelos especialistas. A influência total (T = X + X² + X³ + …) soma também os caminhos indiretos que passam por outros fatores.",
  },
  proeminencia: {
    title: "Proeminência (R + C)",
    body: "Soma do que o fator emite (R) com o que recebe (C). Indica a importância total e o grau de centralidade do fator no sistema.",
  },
  relacao: {
    title: "Relação (R − C)",
    body: "Diferença entre influência emitida e recebida. Valores positivos (> 0) classificam o fator como Causa; negativos (< 0) classificam como Efeito.",
  },
  theta: {
    title: "Limiar θ do mapa IRM",
    body: "Filtro aplicado sobre a matriz T para desenhar apenas setas com t_ij > θ. A escolha de θ é subjetiva (Etapa 4-1 posterior a Si et al.) e NÃO altera quem é Causa ou Efeito.",
  },
  mu: {
    title: "Limiar μ de fatores críticos (Du & Li)",
    body: "Diferente de θ: enquanto θ filtra setas (t_ij), μ filtra fatores cuja proeminência (R + C) atinge o corte definido, destacando os fatores críticos do sistema.",
  },
  epsilon: {
    title: "Parâmetro ε de convergência (Du & Li, Def. 2)",
    body: "Infinitesimal não-arquimediano (10⁻⁵ no método hierárquico, via Lee et al., 2013) aplicado em max(máx. linha, ε + máx. coluna) para garantir que o raio espectral de X fique menor que 1.",
  },
  idr: {
    title: "Super matriz IDR (Du & Li, 2021)",
    body: "No DEMATEL hierárquico, especialistas avaliam apenas dentro de cada subsistema e entre subsistemas (X_sup). A influência cruzada entre fatores é estimada proporcionalmente à proeminência interna.",
  },
};

export function GlossaryTooltip({ term }: { term: keyof typeof GLOSSARY }) {
  const [open, setOpen] = useState(false);
  const item = GLOSSARY[term];
  if (!item) return null;

  return (
    <span className="relative inline-flex items-center align-middle">
      <button
        type="button"
        onClick={() => setOpen((prev) => !prev)}
        onBlur={() => setOpen(false)}
        aria-label={`Explicação: ${item.title}`}
        aria-expanded={open}
        className="ml-1 inline-flex h-5 w-5 items-center justify-center rounded-full text-slate-500 transition hover:bg-slate-200 hover:text-slate-900 focus:outline-2 focus:outline-offset-2 focus:outline-sky-700"
      >
        <HelpCircle className="h-3.5 w-3.5" aria-hidden="true" />
      </button>
      {open && (
        <span
          role="tooltip"
          className="absolute bottom-full left-1/2 z-40 mb-2 w-72 -translate-x-1/2 rounded-lg border border-slate-300 bg-slate-900 p-3 text-left text-xs font-normal leading-relaxed text-slate-100 shadow-lg"
        >
          <span className="mb-1 block font-semibold text-sky-300">{item.title}</span>
          <span>{item.body}</span>
        </span>
      )}
    </span>
  );
}
