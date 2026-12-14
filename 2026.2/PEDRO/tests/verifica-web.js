/* Confere que web/sad.js devolve os mesmos resultados de sad.py.
 * Execução na raiz do projeto: node tests/verifica-web.js */
"use strict";
const assert = require("assert");
const path = require("path");
const SAD = require(path.join(__dirname, "..", "web", "sad.js"));

const EXEMPLO = require(path.join(__dirname, "..", "web", "exemplo.js"));
const ALTERNATIVAS = EXEMPLO.alternativas;
const CRITERIOS = EXEMPLO.criterios;
const MATRIZ = {};
EXEMPLO.alternativas.forEach(function (nome, i) { MATRIZ[nome] = EXEMPLO.matriz[i]; });
const ESPERADO = {
  cc: { "Nuvem A": 0.6012285650216341, "Nuvem B": 0.5023167399947299,
        "Nuvem C": 0.5522013486685025, "Nuvem D": 0.4490040975950405 },
  S: { "Nuvem A": 0.4142857142857153, "Nuvem B": 0.6333333333333333,
       "Nuvem C": 0.3, "Nuvem D": 0.6190476190476185 },
  R: { "Nuvem A": 0.1333333333333344, "Nuvem B": 0.3, "Nuvem C": 0.3,
       "Nuvem D": 0.23333333333333278 },
  Q: { "Nuvem A": 0.17142857142857298, "Nuvem B": 1.0, "Nuvem C": 0.5,
       "Nuvem D": 0.7785714285714249 }
};

const quase = function (a, b) { return Math.abs(a - b) < 1e-9; };
const t = SAD.topsis(ALTERNATIVAS, CRITERIOS, MATRIZ);
const k = SAD.vikor(ALTERNATIVAS, CRITERIOS, MATRIZ, 0.5);

ALTERNATIVAS.forEach(function (a, i) {
  assert.ok(quase(t.coeficiente[i], ESPERADO.cc[a]), "CC de " + a);
  assert.ok(quase(k.S[i], ESPERADO.S[a]), "S de " + a);
  assert.ok(quase(k.R[i], ESPERADO.R[a]), "R de " + a);
  assert.ok(quase(k.Q[i], ESPERADO.Q[a]), "Q de " + a);
});
assert.deepStrictEqual(t.ranking, ["Nuvem A", "Nuvem C", "Nuvem B", "Nuvem D"]);
assert.deepStrictEqual(k.ranking, ["Nuvem A", "Nuvem C", "Nuvem D", "Nuvem B"]);
assert.deepStrictEqual(k.solucaoCompromisso, ["Nuvem A", "Nuvem C"]);
assert.strictEqual(k.condicaoVantagem, false);
assert.strictEqual(k.condicaoEstabilidade, true);

for (var j = 0; j < CRITERIOS.length; j++) {
  var soma = t.normalizada.reduce(function (acc, linha) { return acc + linha[j] * linha[j]; }, 0);
  assert.ok(quase(soma, 1), "normalização da coluna " + j);
}
assert.throws(function () {
  SAD.topsis(["x"], [{ nome: "a", peso: 0.5, custo: false }, { nome: "b", peso: 0.4, custo: false }],
    { x: [1, 2] });
}, /devem somar 1/);
assert.throws(function () { SAD.vikor(ALTERNATIVAS, CRITERIOS, MATRIZ, 1.5); }, /entre 0 e 1/);

