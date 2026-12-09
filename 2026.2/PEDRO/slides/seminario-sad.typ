#set page(paper: "presentation-16-9", margin: 1.0cm)
#set text(font: "Liberation Sans", size: 15pt, lang: "pt")
#set par(leading: 0.45em)

#let capa(titulo, subtitulo, rodape) = {
  align(center + horizon)[
    #text(size: 34pt, weight: "bold")[#titulo]
    #v(0.5cm)
    #text(size: 22pt)[#subtitulo]
    #v(1.0cm)
    #text(size: 14pt, fill: rgb("#4a4a4f"))[#rodape]
  ]
}

#let slide(titulo, corpo) = {
  pagebreak()
  text(size: 23pt, weight: "bold")[#titulo]
  v(0.3cm)
  corpo
}

#capa(
  [Sistemas de Apoio à Decisão],
  [TOPSIS e VIKOR na prática],
  [CIN0192 · Sistemas de Apoio à Decisão · 2026.2],
)

#slide([1. O problema])[
  - Decidir com vários critérios que conflitam entre si: custo contra qualidade, tempo contra risco.
  - Somar notas com pesos resolve só o caso em que os critérios são independentes e comparáveis.
  - Os métodos multicritério mostram o trade-off e deixam a decisão auditável.
  - Neste seminário: dois métodos, o mesmo exemplo numérico e um sistema que roda os dois.
]

#slide([2. TOPSIS: a ideia])[
  - *Technique for Order Preference by Similarity to Ideal Solution*, de Hwang e Yoon (1981).
  - A melhor alternativa é a que está ao mesmo tempo mais perto da solução ideal positiva e mais longe da anti-ideal.
  - As soluções ideal e anti-ideal são construções matemáticas: não precisam existir de verdade.
  - Critérios de benefício usam o maior valor como ideal; critérios de custo usam o menor.
]

#slide([3. TOPSIS: passos])[
  1. Normalização vetorial de cada coluna:
     $ r_(i j) = x_(i j) / sqrt(sum_i x_(i j)^2) $
  2. Ponderação pelos pesos:
     $ v_(i j) = w_j r_(i j) $
  3. Ideal e anti-ideal por coluna, respeitando custo ou benefício.
  4. Distâncias euclidianas:
     $ D_i^+ = sqrt(sum_j (v_(i j) - v_j^+)^2) quad D_i^- = sqrt(sum_j (v_(i j) - v_j^-)^2) $
  5. Coeficiente de proximidade, quanto maior melhor:
     $ C C_i = D_i^- / (D_i^+ + D_i^-) $
]

#slide([4. TOPSIS: exemplo numérico])[
  #table(
    columns: 5,
    inset: 6pt,
    align: (left, right, right, right, right),
    [*Alternativa*], [*Custo*], [*Disponib.*], [*Tempo*], [*Suporte*],
    [Nuvem A], [12,0], [99,5], [180], [8],
    [Nuvem B], [10,5], [99,0], [220], [7],
    [Nuvem C], [14,0], [99,9], [150], [9],
    [Nuvem D], [11,0], [99,2], [200], [6],
  )
  #v(0.3cm)
  Pesos 0,30 · 0,30 · 0,20 · 0,20, com custo e tempo minimizados.
  #v(0.2cm)
  Coeficiente de proximidade: Nuvem A 0,6012 · Nuvem C 0,5522 · Nuvem B 0,5023 · Nuvem D 0,4490.
  #v(0.2cm)
  *Ranking: Nuvem A > Nuvem C > Nuvem B > Nuvem D.*
]

#slide([5. VIKOR: a ideia])[
  - *VlseKriterijumska Optimizacija I Kompromisno Resenje*, de Opricovic e Tzeng (1998, 2004).
  - Busca uma solução de compromisso: a mais próxima do ideal, aceitando um pouco de perda em cada critério.
  - Em vez de uma única distância, usa duas medidas: a soma ponderada das distâncias (S) e a pior distância (R).
  - O parâmetro v equilibra decisão por consenso (v próximo de 1) e decisão por veto (v próximo de 0).
]

#slide([6. VIKOR: passos])[
  #set text(size: 13.5pt)
  1. Melhor e pior valor de cada critério, $ f_j^* $ e $ f_j^- $, e normalização por distância ao melhor:
     $ r_(i j) = (f_j^* - f_(i j)) / (f_j^* - f_j^-) $
  2. Soma e pior caso:
     $ S_i = sum_j w_j r_(i j) quad R_i = max_j (w_j r_(i j)) $
  3. Índice de compromisso, quanto menor melhor:
     $ Q_i = v (S_i - S^*)/(S^- - S^*) + (1 - v)(R_i - R^*)/(R^- - R^*) $
  4. Aceitabilidade: a vantagem de Q da primeira sobre a segunda precisa superar o limiar 1/(m-1), e a primeira precisa ser a melhor em S ou em R.
]

#slide([7. VIKOR: exemplo numérico])[
  Com v = 0,5 e a mesma matriz do TOPSIS:
  #v(0.2cm)
  #table(
    columns: 5,
    inset: 6pt,
    align: (left, right, right, right, right),
    [*Alternativa*], [*S*], [*R*], [*Q*], [*Posição*],
    [Nuvem A], [0,4143], [0,1333], [0,1714], [1],
    [Nuvem C], [0,3000], [0,3000], [0,5000], [2],
    [Nuvem D], [0,6190], [0,2333], [0,7786], [3],
    [Nuvem B], [0,6333], [0,3000], [1,0000], [4],
  )
  #v(0.3cm)
  C1 não atendida: a diferença de Q entre as duas primeiras é 0,3286, abaixo do limiar 0,3333.
  C2 atendida: Nuvem A é a melhor em R.
  #v(0.2cm)
  *Solução de compromisso: Nuvem A e Nuvem C.*
]

#slide([8. TOPSIS ou VIKOR])[
  - TOPSIS responde "qual alternativa está mais perto do ideal" e devolve uma única escolha.
  - VIKOR responde "qual compromisso é aceitável" e pode devolver um conjunto de alternativas.
  - Quando os critérios são fortemente conflitantes, o conjunto de compromisso do VIKOR é mais informativo.
  - Limitações dos dois: dependem dos pesos e da escala; não capturam dependência entre critérios; a escolha de v é uma decisão do analista.
]

#slide([9. Onde esses métodos são usados])[
  - Seleção de fornecedores e de materiais, com custo, prazo, qualidade e risco.
  - Planejamento de recursos, como energia e água, com múltiplos objetivos conflitantes.
  - Priorização de projetos e de carteiras, quando o orçamento não cobre tudo.
  - Escolha de tecnologia e de arquitetura de sistemas, com desempenho, custo e manutenção.
  - As aplicações clássicas estão descritas em Hwang e Yoon (1981) e em Opricovic e Tzeng (2004, 2007).
]

#slide([10. O sistema entregue])[
  - Núcleo em Python e em JavaScript com o mesmo algoritmo, testado nos dois lados.
  - Aplicação web em produção: #link("https://phsb5321.github.io/SAD/")[phsb5321.github.io/SAD]
  - Na aplicação dá para editar critérios, pesos, matriz e o parâmetro v, e ver todos os passos.
  - Código no fork do repositório da disciplina, pasta #raw("2026.2/PEDRO/").
  - *Obrigado. Perguntas?*
]
