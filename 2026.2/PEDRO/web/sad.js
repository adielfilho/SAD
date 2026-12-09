/* Núcleo TOPSIS e VIKOR em JavaScript puro.
 * Mesmo algoritmo de sad.py. Funciona no navegador (window.SAD) e no Node. */
(function (root, factory) {
  if (typeof module === "object" && module.exports) { module.exports = factory(); }
  else { root.SAD = factory(); }
})(typeof self !== "undefined" ? self : this, function () {
  "use strict";
  var TOL = 1e-9;

  function validar(alternativas, criterios, matriz) {
    if (!alternativas.length) return "Informe ao menos uma alternativa.";
    if (!criterios.length) return "Informe ao menos um critério.";
    var soma = 0;
    for (var j = 0; j < criterios.length; j++) soma += criterios[j].peso;
    if (Math.abs(soma - 1) > TOL) return "Os pesos somam " + soma.toFixed(4) + " e devem somar 1.";
    for (var i = 0; i < alternativas.length; i++) {
      var linha = matriz[alternativas[i]];
      if (!linha || linha.length !== criterios.length) {
        return "A alternativa " + alternativas[i] + " não tem um valor por critério.";
      }
      for (var k = 0; k < linha.length; k++) {
        if (!isFinite(linha[k])) return "Valor inválido em " + alternativas[i] + ", critério " + (k + 1) + ".";
      }
    }
    return null;
  }

  function ordena(valores, crescente) {
    return valores.map(function (_, i) { return i; }).sort(function (a, b) {
      return crescente ? valores[a] - valores[b] : valores[b] - valores[a];
    });
  }

  function topsis(alternativas, criterios, matriz) {
    var erro = validar(alternativas, criterios, matriz);
    if (erro) throw new Error(erro);
    var n = criterios.length, m = alternativas.length, i, j, a, b;
    var normalizada = [];
    for (i = 0; i < m; i++) normalizada.push(new Array(n).fill(0));

    for (j = 0; j < n; j++) {
      var somaQuadrados = 0;
      for (a = 0; a < m; a++) somaQuadrados += Math.pow(matriz[alternativas[a]][j], 2);
      var norma = Math.sqrt(somaQuadrados);
      if (norma === 0) throw new Error("A coluna " + (j + 1) + " tem soma zero; a normalização é indefinida.");
      for (b = 0; b < m; b++) normalizada[b][j] = matriz[alternativas[b]][j] / norma;
    }

    var ponderada = normalizada.map(function (linha) {
      return linha.map(function (valor, indice) { return valor * criterios[indice].peso; });
    });

    var ideal = [], antiIdeal = [];
    for (j = 0; j < n; j++) {
      var coluna = ponderada.map(function (linha) { return linha[j]; });
      ideal.push(criterios[j].custo ? Math.min.apply(null, coluna) : Math.max.apply(null, coluna));
      antiIdeal.push(criterios[j].custo ? Math.max.apply(null, coluna) : Math.min.apply(null, coluna));
    }

    var distanciaPositiva = ponderada.map(function (linha) {
      return Math.sqrt(linha.reduce(function (soma, valor, indice) {
        return soma + Math.pow(valor - ideal[indice], 2);
      }, 0));
    });
    var distanciaNegativa = ponderada.map(function (linha) {
      return Math.sqrt(linha.reduce(function (soma, valor, indice) {
        return soma + Math.pow(valor - antiIdeal[indice], 2);
      }, 0));
    });
    var coeficiente = distanciaPositiva.map(function (dPos, indice) {
      var soma = dPos + distanciaNegativa[indice];
      return soma === 0 ? 0 : distanciaNegativa[indice] / soma;
    });

    return {
      normalizada: normalizada, ponderada: ponderada, ideal: ideal, antiIdeal: antiIdeal,
      distanciaPositiva: distanciaPositiva, distanciaNegativa: distanciaNegativa,
      coeficiente: coeficiente,
      ranking: ordena(coeficiente, false).map(function (indice) { return alternativas[indice]; })
    };
  }

  function vikor(alternativas, criterios, matriz, v) {
    if (typeof v !== "number" || v < 0 || v > 1) throw new Error("v deve estar entre 0 e 1.");
    var erro = validar(alternativas, criterios, matriz);
    if (erro) throw new Error(erro);
    var n = criterios.length, m = alternativas.length, j;

    var melhor = [], pior = [];
    for (j = 0; j < n; j++) {
      var coluna = alternativas.map(function (a) { return matriz[a][j]; });
      melhor.push(criterios[j].custo ? Math.min.apply(null, coluna) : Math.max.apply(null, coluna));
      pior.push(criterios[j].custo ? Math.max.apply(null, coluna) : Math.min.apply(null, coluna));
    }

    var normalizada = alternativas.map(function (a) {
      return criterios.map(function (_, indice) {
        var amplitude = melhor[indice] - pior[indice];
        return amplitude === 0 ? 0 : (melhor[indice] - matriz[a][indice]) / amplitude;
      });
    });

    var S = normalizada.map(function (linha) {
      return linha.reduce(function (soma, valor, indice) { return soma + criterios[indice].peso * valor; }, 0);
    });
    var R = normalizada.map(function (linha) {
      return linha.reduce(function (maior, valor, indice) {
        return Math.max(maior, criterios[indice].peso * valor);
      }, -Infinity);
    });

    var sMin = Math.min.apply(null, S), sMax = Math.max.apply(null, S);
    var rMin = Math.min.apply(null, R), rMax = Math.max.apply(null, R);
    var Q = S.map(function (valorS, indice) {
      var parteS = sMax === sMin ? 0 : (valorS - sMin) / (sMax - sMin);
      var parteR = rMax === rMin ? 0 : (R[indice] - rMin) / (rMax - rMin);
      return v * parteS + (1 - v) * parteR;
    });

    var ordem = ordena(Q, true);
    var primeiro = ordem[0], segundo = m > 1 ? ordem[1] : ordem[0];
    var limiar = m > 1 ? 1 / (m - 1) : 0;
    var c1 = m > 1 && (Q[segundo] - Q[primeiro]) >= limiar;
    var c2 = R[primeiro] === rMin || S[primeiro] === sMin;

    var compromisso;
    if (m === 1) compromisso = [alternativas[primeiro]];
    else if (c1 && c2) compromisso = [alternativas[primeiro]];
    else if (c1) compromisso = [alternativas[primeiro], alternativas[segundo]];
    else {
      compromisso = ordem.filter(function (indice) { return Q[indice] - Q[primeiro] <= limiar; })
        .map(function (indice) { return alternativas[indice]; });
    }

    return {
      melhor: melhor, pior: pior, normalizada: normalizada, S: S, R: R, Q: Q,
      ranking: ordem.map(function (indice) { return alternativas[indice]; }),
      limiar: limiar, condicaoVantagem: c1, condicaoEstabilidade: c2,
      solucaoCompromisso: compromisso
    };
  }

  return { validar: validar, topsis: topsis, vikor: vikor };
});
