"use strict";

const formulario = document.getElementById("formulario");
const campo = formulario.querySelector("input");
const resultado = document.getElementById("resultado");
const estado = document.getElementById("estado-consulta");
const botao = document.getElementById("botao");
const lista = document.getElementById("lista-elementos");
const painel = document.getElementById("painel");

let animacoes = [];
let pausado = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
let velocidade = "1";

// Leva a tela suavemente até o resultado (instantâneo se o usuário preferir menos movimento).
function rolarParaResultado() {
    const reduzir = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    resultado.scrollIntoView({ behavior: reduzir ? "auto" : "smooth", block: "start" });
}

function iniciarModeloAtomico() {
    const controles = resultado.querySelector(".atomo__controles");
    if (!controles || !Element.prototype.animate) return;

    const pausa = controles.querySelector("[data-pausa]");
    const seletor = controles.querySelector("select");
    animacoes = Array.from(resultado.querySelectorAll("[data-giro]"), (grupo, indice) => {
        return grupo.animate(
            [{ transform: "rotate(0turn)" }, { transform: "rotate(1turn)" }],
            {
                duration: 5200 + indice * 1100,
                iterations: Infinity,
                direction: indice % 2 === 0 ? "normal" : "reverse",
            }
        );
    });

    function atualizarReproducao() {
        for (const animacao of animacoes) {
            if (pausado) animacao.pause();
            else animacao.play();
        }
        pausa.textContent = pausado ? "Reproduzir" : "Pausar";
    }

    seletor.value = velocidade;
    for (const animacao of animacoes) animacao.playbackRate = Number(velocidade);
    atualizarReproducao();
    controles.hidden = false;

    pausa.addEventListener("click", () => {
        pausado = !pausado;
        atualizarReproducao();
    });
    seletor.addEventListener("change", () => {
        velocidade = seletor.value;
        for (const animacao of animacoes) animacao.updatePlaybackRate(Number(velocidade));
    });
}

formulario.addEventListener("submit", async (evento) => {
    evento.preventDefault();
    if (botao.disabled) return;

    const origem = evento.submitter;
    const usouLista = origem?.name === campo.name;
    const valor = usouLista ? origem.value : campo.value;
    campo.value = valor;

    botao.disabled = true;
    if (lista) lista.disabled = true;
    for (const animacao of animacoes) animacao.cancel();
    animacoes = [];
    resultado.replaceChildren();
    estado.classList.remove("visually-hidden");
    estado.textContent = "Processando...";

    try {
        const resposta = await fetch(formulario.action, {
            method: "POST",
            body: new URLSearchParams({ [campo.name]: valor }),
        });

        if (resposta.status >= 500) throw new Error("Falha no servidor");

        const conteudo = await resposta.text();

        if (resposta.ok) {
            resultado.innerHTML = conteudo;
            iniciarModeloAtomico();
            if (painel) painel.open = false;
            estado.classList.add("visually-hidden");
            const titulo = resultado.querySelector("#resultado-titulo");
            estado.textContent = painel ? `Resultado da consulta de ${titulo.textContent} disponível.` : "Resultado da análise disponível.";
            if (usouLista) titulo.focus({ preventScroll: true });
            rolarParaResultado();
        } else {
            estado.textContent = conteudo;
        }
    } catch {
        estado.textContent = "Não foi possível receber a resposta. Tente novamente.";
    } finally {
        botao.disabled = false;
        if (lista) lista.disabled = false;
    }
});
