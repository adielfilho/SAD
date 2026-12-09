/* Interface do sistema de apoio à decisão.
 * O estado fica em `estado`; o cálculo usa o núcleo de web/sad.js. */
"use strict";

/* O exemplo vem de web/exemplo.js, carregado antes deste arquivo. */
var EXEMPLO = EXEMPLO_SAD;

var estado = JSON.parse(JSON.stringify(EXEMPLO));

function el(id) { return document.getElementById(id); }
function cria(tag, texto) {
  var no = document.createElement(tag);
  if (texto !== undefined && texto !== null) no.textContent = texto;
  return no;
}
function numero(valor) {
  var convertido = Number(String(valor).replace(",", "."));
  return Number.isFinite(convertido) ? convertido : NaN;
}
function formatar(valor, casas) { return Number(valor).toFixed(casas).replace(".", ","); }

function desenharEntradas() {
  var corpo = el("tabela-criterios").tBodies[0];
  corpo.textContent = "";
  estado.criterios.forEach(function (criterio, j) {
    var linha = cria("tr");
    var celulaNome = cria("td");
    var campoNome = cria("input");
    campoNome.type = "text";
    campoNome.value = criterio.nome;
    campoNome.setAttribute("aria-label", "Nome do critério " + (j + 1));
    campoNome.addEventListener("input", function () {
      estado.criterios[j].nome = campoNome.value;
      desenharMatrizCabecalho();
    });
    celulaNome.appendChild(campoNome);

    var celulaPeso = cria("td");
    var campoPeso = cria("input");
    campoPeso.type = "number";
    campoPeso.step = "0.05";
    campoPeso.value = criterio.peso;
    campoPeso.setAttribute("aria-label", "Peso do critério " + (j + 1));
    campoPeso.addEventListener("input", function () {
      estado.criterios[j].peso = numero(campoPeso.value);
      atualizaSomaPesos();
    });
    celulaPeso.appendChild(campoPeso);

    var celulaCusto = cria("td");
    var campoCusto = cria("input");
    campoCusto.type = "checkbox";
    campoCusto.checked = criterio.custo;
    campoCusto.setAttribute("aria-label", "Minimizar o critério " + (j + 1));
    campoCusto.addEventListener("change", function () { estado.criterios[j].custo = campoCusto.checked; });
    celulaCusto.appendChild(campoCusto);

    var celulaRemover = cria("td");
    var remover = cria("button", "Remover");
    remover.type = "button";
    remover.setAttribute("aria-label", "Remover o critério " + criterio.nome);
    remover.addEventListener("click", function () {
      estado.criterios.splice(j, 1);
      estado.matriz.forEach(function (l) { l.splice(j, 1); });
      desenharEntradas();
    });
    celulaRemover.appendChild(remover);

    [celulaNome, celulaPeso, celulaCusto, celulaRemover].forEach(function (c) { linha.appendChild(c); });
    corpo.appendChild(linha);
  });
  desenharMatrizCabecalho();
  desenharMatrizCorpo();
  atualizaSomaPesos();
}

function desenharMatrizCabecalho() {
  var cabecalho = el("tabela-matriz").tHead.rows[0];
  cabecalho.textContent = "";
  cabecalho.appendChild(cria("th", "Alternativa"));
  estado.criterios.forEach(function (criterio) {
    var th = cria("th", criterio.nome || "Critério");
    th.scope = "col";
    cabecalho.appendChild(th);
  });
  cabecalho.appendChild(cria("th", ""));
}

function desenharMatrizCorpo() {
  var corpo = el("tabela-matriz").tBodies[0];
  corpo.textContent = "";
  estado.alternativas.forEach(function (nome, i) {
    var linha = cria("tr");
    var celulaNome = cria("td");
    var campoNome = cria("input");
    campoNome.type = "text";
    campoNome.value = nome;
    campoNome.setAttribute("aria-label", "Nome da alternativa " + (i + 1));
    campoNome.addEventListener("input", function () { estado.alternativas[i] = campoNome.value; });
    celulaNome.appendChild(campoNome);
    linha.appendChild(celulaNome);

    estado.criterios.forEach(function (criterio, j) {
      var celula = cria("td");
      var campo = cria("input");
      campo.type = "number";
      campo.step = "any";
      campo.value = estado.matriz[i][j];
      campo.setAttribute("aria-label", nome + " em " + criterio.nome);
      campo.addEventListener("input", function () { estado.matriz[i][j] = numero(campo.value); });
      celula.appendChild(campo);
      linha.appendChild(celula);
    });

    var celulaRemover = cria("td");
    var remover = cria("button", "Remover");
    remover.type = "button";
    remover.setAttribute("aria-label", "Remover a alternativa " + nome);
    remover.addEventListener("click", function () {
      estado.alternativas.splice(i, 1);
      estado.matriz.splice(i, 1);
      desenharEntradas();
    });
    celulaRemover.appendChild(remover);
    linha.appendChild(celulaRemover);
    corpo.appendChild(linha);
  });
}

function atualizaSomaPesos() {
  var soma = estado.criterios.reduce(function (acc, c) { return acc + (c.peso || 0); }, 0);
  var valido = Math.abs(soma - 1) < 1e-9;
  var aviso = el("soma-pesos");
  aviso.textContent = "Soma dos pesos: " + formatar(soma, 2) +
    (valido ? " (válida)" : " (precisa ser 1,00)");
  aviso.className = valido ? "aviso ok" : "aviso alerta";
}

function montaMatriz() {
  var matriz = {};
  estado.alternativas.forEach(function (nome, i) { matriz[nome] = estado.matriz[i].slice(); });
  return matriz;
}

function tabela(titulo, cabecalho, linhas) {
  var bloco = cria("div");
  if (titulo) bloco.appendChild(cria("h3", titulo));
  var t = cria("table");
  t.className = "resultado";
  var thead = cria("thead");
  var trCabecalho = cria("tr");
  cabecalho.forEach(function (texto) {
    var th = cria("th", texto);
    th.scope = "col";
    trCabecalho.appendChild(th);
  });
  thead.appendChild(trCabecalho);
  t.appendChild(thead);
  var tbody = cria("tbody");
  linhas.forEach(function (valores) {
    var tr = cria("tr");
    valores.forEach(function (valor) { tr.appendChild(cria("td", valor)); });
    tbody.appendChild(tr);
  });
  t.appendChild(tbody);
  bloco.appendChild(t);
  return bloco;
}

function desenhaTopsis(resultado) {
  var destino = el("resultado-topsis");
  destino.textContent = "";
  var nomes = estado.criterios.map(function (c) { return c.nome; });
  destino.appendChild(tabela("1. Matriz normalizada (soma dos quadrados de cada coluna = 1)",
    ["Alternativa"].concat(nomes),
    estado.alternativas.map(function (a, i) {
      return [a].concat(resultado.normalizada[i].map(function (v) { return formatar(v, 4); }));
    })));
  destino.appendChild(tabela("2. Matriz ponderada (normalizada x peso)",
    ["Alternativa"].concat(nomes),
    estado.alternativas.map(function (a, i) {
      return [a].concat(resultado.ponderada[i].map(function (v) { return formatar(v, 4); }));
    })));
  destino.appendChild(tabela("3. Solução ideal e anti-ideal",
    ["Referência"].concat(nomes),
    [["Ideal positivo"].concat(resultado.ideal.map(function (v) { return formatar(v, 4); })),
     ["Anti-ideal"].concat(resultado.antiIdeal.map(function (v) { return formatar(v, 4); }))]));
  destino.appendChild(tabela("4. Distâncias, coeficiente de proximidade e posição",
    ["Alternativa", "D+", "D-", "CC", "Posição"],
    estado.alternativas.map(function (a, i) {
      return [a, formatar(resultado.distanciaPositiva[i], 4), formatar(resultado.distanciaNegativa[i], 4),
        formatar(resultado.coeficiente[i], 4), String(resultado.ranking.indexOf(a) + 1)];
    })));
  var p = cria("p", "Ranking TOPSIS: " + resultado.ranking.join(" > "));
  p.className = "destaque";
  destino.appendChild(p);
}

function desenhaVikor(resultado, v) {
  var destino = el("resultado-vikor");
  destino.textContent = "";
  var nomes = estado.criterios.map(function (c) { return c.nome; });
  destino.appendChild(tabela("1. Melhor e pior valor de cada critério",
    ["Referência"].concat(nomes),
    [["Melhor"].concat(resultado.melhor.map(function (x) { return formatar(x, 2); })),
     ["Pior"].concat(resultado.pior.map(function (x) { return formatar(x, 2); }))]));
  destino.appendChild(tabela("2. Matriz normalizada (distância ao melhor; 0 = melhor, 1 = pior)",
    ["Alternativa"].concat(nomes),
    estado.alternativas.map(function (a, i) {
      return [a].concat(resultado.normalizada[i].map(function (x) { return formatar(x, 4); }));
    })));
  destino.appendChild(tabela("3. S, R, Q e posição (v = " + formatar(v, 2) + ")",
    ["Alternativa", "S", "R", "Q", "Posição"],
    estado.alternativas.map(function (a, i) {
      return [a, formatar(resultado.S[i], 4), formatar(resultado.R[i], 4),
        formatar(resultado.Q[i], 4), String(resultado.ranking.indexOf(a) + 1)];
    })));
  var p = cria("p", "Ranking VIKOR: " + resultado.ranking.join(" < "));
  p.className = "destaque";
  destino.appendChild(p);
  var lista = cria("ul");
  lista.appendChild(cria("li", "Condição de vantagem (C1): atendida: " +
    (resultado.condicaoVantagem ? "sim" : "não") + "; limiar " + formatar(resultado.limiar, 4) + "."));
  lista.appendChild(cria("li", "Condição de estabilidade (C2): atendida: " +
    (resultado.condicaoEstabilidade ? "sim" : "não") + "."));
  destino.appendChild(lista);
  var compromisso = cria("p", "Solução de compromisso: " + resultado.solucaoCompromisso.join(", "));
  compromisso.className = "destaque";
  destino.appendChild(compromisso);
}

function desenhaConclusao(topsis, vikor) {
  var destino = el("resultado-conclusao");
  destino.textContent = "";
  var melhorTopsis = topsis.ranking[0], melhorVikor = vikor.ranking[0];
  var texto = melhorTopsis === melhorVikor
    ? "Os dois métodos apontam a mesma alternativa: " + melhorTopsis +
      ". O VIKOR acrescenta o conjunto de compromisso (" + vikor.solucaoCompromisso.join(", ") + ")."
    : "Os métodos divergem: o TOPSIS prefere " + melhorTopsis + " e o VIKOR prefere " + melhorVikor +
      ". O conjunto de compromisso do VIKOR é " + vikor.solucaoCompromisso.join(", ") + ".";
  destino.appendChild(cria("p", texto));
}

function calcular() {
  el("erro").textContent = "";
  try {
    var v = numero(el("parametro-v").value);
    var rTopsis = SAD.topsis(estado.alternativas, estado.criterios, montaMatriz());
    var rVikor = SAD.vikor(estado.alternativas, estado.criterios, montaMatriz(), v);
    desenhaTopsis(rTopsis);
    desenhaVikor(rVikor, v);
    desenhaConclusao(rTopsis, rVikor);
    el("secao-topsis").hidden = false;
    el("secao-vikor").hidden = false;
    el("secao-conclusao").hidden = false;
    window.ultimoResultado = { topsis: rTopsis, vikor: rVikor, v: v };
  } catch (excecao) {
    el("secao-topsis").hidden = true;
    el("secao-vikor").hidden = true;
    el("secao-conclusao").hidden = true;
    el("erro").textContent = excecao.message;
  }
}

function exportar() {
  if (!window.ultimoResultado) calcular();
  if (!window.ultimoResultado) return;
  var pacote = {
    criterios: estado.criterios, alternativas: estado.alternativas, matriz: montaMatriz(),
    v: window.ultimoResultado.v, topsis: window.ultimoResultado.topsis,
    vikor: window.ultimoResultado.vikor
  };
  var blob = new Blob([JSON.stringify(pacote, null, 2)], { type: "application/json" });
  var url = URL.createObjectURL(blob);
  var link = cria("a");
  link.href = url;
  link.download = "resultado-sad.json";
  document.body.appendChild(link);
  link.click();
  document.body.removeChild(link);
  URL.revokeObjectURL(url);
}

function iniciar() {
  el("adicionar-criterio").addEventListener("click", function () {
    estado.criterios.push({ nome: "Novo critério", peso: 0, custo: false });
    estado.matriz.forEach(function (l) { l.push(0); });
    desenharEntradas();
  });
  el("adicionar-alternativa").addEventListener("click", function () {
    estado.alternativas.push("Nova alternativa");
    estado.matriz.push(estado.criterios.map(function () { return 0; }));
    desenharEntradas();
  });
  el("restaurar-exemplo").addEventListener("click", function () {
    estado = JSON.parse(JSON.stringify(EXEMPLO));
    el("parametro-v").value = estado.v;
    el("valor-v").textContent = formatar(estado.v, 2);
    desenharEntradas();
    calcular();
  });
  el("calcular").addEventListener("click", calcular);
  el("exportar").addEventListener("click", exportar);
  el("imprimir").addEventListener("click", function () { window.print(); });
  el("parametro-v").addEventListener("input", function () {
    el("valor-v").textContent = formatar(numero(el("parametro-v").value), 2);
  });
  desenharEntradas();
  calcular();
}

document.addEventListener("DOMContentLoaded", iniciar);
