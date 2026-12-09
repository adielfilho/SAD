/* Verificação funcional da interface sem navegador.
 * Carrega web/sad.js e web/app.js num contexto com um DOM mínimo, dispara o
 * DOMContentLoaded e confere que a página calculou e desenhou os resultados.
 * Execução na raiz do projeto: node tests/verifica-ui.js */
"use strict";
const assert = require("assert");
const fs = require("fs");
const path = require("path");
const vm = require("vm");
const RAIZ = path.join(__dirname, "..");

class No {
  constructor(tag) {
    this.tagName = String(tag || "").toUpperCase();
    this.children = [];
    this._texto = "";
    this.hidden = false;
    this.className = "";
    this.type = "";
    this.value = "";
    this.checked = false;
    this.scope = "";
    this.href = "";
    this.download = "";
    this.atributos = {};
    this.ouvintes = {};
    this.tBodies = [];
    this.tHead = { rows: [] };
  }
  get textContent() { return this._texto; }
  set textContent(valor) { this._texto = String(valor); this.children = []; }
  appendChild(no) { this.children.push(no); return no; }
  removeChild(no) { this.children = this.children.filter(function (f) { return f !== no; }); return no; }
  setAttribute(chave, valor) { this.atributos[chave] = valor; }
  getAttribute(chave) { return this.atributos[chave]; }
  addEventListener(evento, funcao) {
    if (!this.ouvintes[evento]) this.ouvintes[evento] = [];
    this.ouvintes[evento].push(funcao);
  }
  disparar(evento) { (this.ouvintes[evento] || []).forEach(function (f) { f(); }); }
  click() { this.disparar("click"); }
  textoCompleto() {
    return this._texto + this.children.map(function (f) { return f.textoCompleto(); }).join(" ");
  }
}

const porId = {};
["tabela-criterios", "tabela-matriz"].forEach(function (id) {
  const tabela = new No("table");
  const tbody = new No("tbody");
  const thead = new No("thead");
  const linha = new No("tr");
  thead.rows = [];
  thead.rows.push(linha);
  tabela.tBodies.push(tbody);
  tabela.tHead = thead;
  porId[id] = tabela;
});
const parametroV = new No("input");
parametroV.value = "0.5";
porId["parametro-v"] = parametroV;

const documento = {
  body: new No("body"),
  ouvintes: {},
  getElementById: function (id) { if (!porId[id]) porId[id] = new No("div"); return porId[id]; },
  createElement: function (tag) { return new No(tag); },
  addEventListener: function (evento, funcao) {
    if (!this.ouvintes[evento]) this.ouvintes[evento] = [];
    this.ouvintes[evento].push(funcao);
  }
};
const janela = { print: function () { janela.imprimiu = true; } };
const contexto = vm.createContext({
  document: documento, window: janela, console: console,
  Blob: function () {},
  URL: { createObjectURL: function () { return "blob:stub"; }, revokeObjectURL: function () {} }
});
contexto.window.document = documento;
vm.runInContext(fs.readFileSync(path.join(RAIZ, "web", "exemplo.js"), "utf8"), contexto, { filename: "exemplo.js" });
vm.runInContext(fs.readFileSync(path.join(RAIZ, "web", "sad.js"), "utf8"), contexto, { filename: "sad.js" });
vm.runInContext(fs.readFileSync(path.join(RAIZ, "web", "app.js"), "utf8"), contexto, { filename: "app.js" });
(documento.ouvintes["DOMContentLoaded"] || []).forEach(function (f) { f(); });

const tTopsis = documento.getElementById("resultado-topsis").textoCompleto();
const tVikor = documento.getElementById("resultado-vikor").textoCompleto();
const tConclusao = documento.getElementById("resultado-conclusao").textoCompleto();

assert.strictEqual(documento.getElementById("erro").textContent, "", "sem erro na carga");
assert.strictEqual(documento.getElementById("secao-topsis").hidden, false);
assert.strictEqual(documento.getElementById("secao-vikor").hidden, false);
assert.strictEqual(documento.getElementById("secao-conclusao").hidden, false);
assert.ok(tTopsis.indexOf("Ranking TOPSIS: Nuvem A > Nuvem C > Nuvem B > Nuvem D") !== -1);
assert.ok(tVikor.indexOf("Ranking VIKOR: Nuvem A < Nuvem C < Nuvem D < Nuvem B") !== -1);
assert.ok(tVikor.indexOf("Solução de compromisso: Nuvem A, Nuvem C") !== -1);
assert.ok(tTopsis.indexOf("0,6012") !== -1);
assert.ok(tVikor.indexOf("0,1714") !== -1);
assert.ok(tConclusao.indexOf("Nuvem A") !== -1);
assert.ok(documento.getElementById("soma-pesos").textContent.indexOf("válida") !== -1);

const campoPeso = documento.getElementById("tabela-criterios").tBodies[0].children[0].children[1].children[0];
campoPeso.value = "0.4";
campoPeso.disparar("input");
documento.getElementById("calcular").disparar("click");
assert.ok(documento.getElementById("erro").textContent.indexOf("devem somar 1") !== -1);

documento.getElementById("restaurar-exemplo").disparar("click");
assert.strictEqual(documento.getElementById("erro").textContent, "");
assert.ok(documento.getElementById("resultado-topsis").textoCompleto()
  .indexOf("Ranking TOPSIS: Nuvem A > Nuvem C > Nuvem B > Nuvem D") !== -1);

