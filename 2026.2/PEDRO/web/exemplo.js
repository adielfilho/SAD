/* Exemplo numérico compartilhado pela aplicação web e pelos testes.
 * Evita repetir a mesma matriz em dois arquivos. */
(function (root, factory) {
  if (typeof module === "object" && module.exports) { module.exports = factory(); }
  else { root.EXEMPLO_SAD = factory(); }
})(typeof self !== "undefined" ? self : this, function () {
  "use strict";
  return {
    criterios: [
      { nome: "Custo mensal (R$ mil)", peso: 0.30, custo: true },
      { nome: "Disponibilidade (%)", peso: 0.30, custo: false },
      { nome: "Tempo de resposta (ms)", peso: 0.20, custo: true },
      { nome: "Qualidade do suporte (0-10)", peso: 0.20, custo: false }
    ],
    alternativas: ["Nuvem A", "Nuvem B", "Nuvem C", "Nuvem D"],
    matriz: [
      [12.0, 99.5, 180.0, 8.0],
      [10.5, 99.0, 220.0, 7.0],
      [14.0, 99.9, 150.0, 9.0],
      [11.0, 99.2, 200.0, 6.0]
    ],
    v: 0.5
  };
});
