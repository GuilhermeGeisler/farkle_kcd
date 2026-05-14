/**
 * app.js
 * Ponto de entrada do frontend.
 * Orquestra os módulos: api, renderizador de dados, gerenciador de UI.
 *
 * Fluxo:
 *   Rolar → fase 'keep' → jogador seleciona dados → confirma (keep) → rola novamente ou banca.
 *   Quando o turno acaba (bust ou bank), se a vez for da IA, chama /ai_turn automaticamente.
 */

import { apiCall, fetchBustProbs } from './api.js';
import { UIManager } from './uiManager.js';

// --- Estado global --------------------------------------------------------
let gameState      = null;            // último estado recebido do backend
let selectedIndices = new Set();      // índices dos dados que o jogador clicou (para guardar)
let uiManager      = null;

// Função que o HTML chama quando um dado é clicado (onclick global)
window.toggleDie = (idx) => {
    // Só permite selecionar se estivermos na fase 'keep' e for a vez do jogador
    if (gameState?.phase === 'keep' && gameState?.turn === 'player') {
        if (selectedIndices.has(idx)) {
            selectedIndices.delete(idx);
        } else {
            selectedIndices.add(idx);
        }
        uiManager.updateUI(gameState);   // atualiza visual (verde, texto do botão)
    }
};

// --- Comunicação com o backend -------------------------------------------
async function refreshState() {
    try {
        gameState = await apiCall('/state');
        uiManager.updateUI(gameState);
    } catch (err) {
        showConnectionError(err.message);
    }
}

// --- Ações do jogador ----------------------------------------------------
async function handleRoll() {
    // Validações: se não for vez do jogador, ou jogo acabou, não faz nada
    if (!gameState || gameState.turn !== 'player' || gameState.game_over) return;

    try {
        // Caso 1: estamos em bust? Então encerra o turno (chama /end_turn)
        if (gameState.phase === 'bust') {
            gameState = await apiCall('/end_turn', 'POST');
            uiManager.updateUI(gameState);
            // Se o jogo não acabou e agora é a vez da IA, dispara o turno dela
            if (!gameState.game_over && gameState.turn === 'ai') {
                await runAITurn();
            }
            return;
        }

        // Caso 2: fase 'keep' e pelo menos um dado selecionado → confirma guardar
        if (gameState.phase === 'keep' && selectedIndices.size > 0) {
            const res = await apiCall('/keep', 'POST', {
                kept_indices: [...selectedIndices],
            });
            gameState = res;
            selectedIndices.clear();           // limpa seleção após confirmar
            uiManager.updateUI(gameState);
            return;
        }

        // Caso 3: fase 'roll' → rolar os dados normalmente
        if (gameState.phase === 'roll') {
            const res = await apiCall('/roll', 'POST');
            gameState = res;
            selectedIndices.clear();
            uiManager.updateUI(gameState);
        }
    } catch (err) {
        showError(err.message);
    }
}

async function handleBank() {
    if (!gameState || gameState.turn !== 'player' || gameState.game_over) return;
    try {
        gameState = await apiCall('/bank', 'POST');
        uiManager.updateUI(gameState);
        // Depois de bancar, se a vez passou para a IA, roda o turno dela
        if (!gameState.game_over && gameState.turn === 'ai') {
            await runAITurn();
        }
    } catch (err) {
        showError(err.message);
    }
}

// --- Turno completo da IA (chamado uma vez, e a IA joga até decidir ou bust) ---
async function runAITurn() {
    uiManager.updateDecisionLog('🤖 IA calculando Expectiminimax...');
    try {
        const res = await apiCall('/ai_turn', 'POST');
        gameState = res.state;

        // Se a IA gerou logs (cada rolagem), exibe no painel de histórico
        if (res.ai_log && res.ai_log.length) {
            uiManager.appendAILog(res.ai_log);
            const last = res.ai_log[res.ai_log.length - 1];
            if (!last.bust) {
                uiManager.updateDecisionLog(last.reason, last.ev_roll, last.ev_bank);
            } else {
                uiManager.updateDecisionLog('💀 IA sofreu Farkle neste turno.');
            }
        }

        uiManager.updateUI(gameState);
    } catch (err) {
        showError(err.message);
    }
}

// --- Novo jogo -----------------------------------------------------------
async function newGame() {
    try {
        const res = await apiCall('/new_game', 'POST');
        gameState = res.state;
        selectedIndices.clear();
        uiManager.updateDecisionLog(null);
        // Limpa o histórico de turnos da IA
        document.getElementById('ai-log-entries').innerHTML = '<em>Nenhum turno registrado ainda.</em>';
        document.getElementById('win-overlay').classList.remove('visible');
        uiManager.updateUI(gameState);
    } catch (err) {
        showError(err.message);
    }
}

// --- Feedback de erro ----------------------------------------------------
function showError(msg) {
    const el = document.getElementById('message');
    el.innerHTML = `⚠️ ${msg}`;
    el.className = 'message-banner bust';
}

function showConnectionError(msg) {
    const el = document.getElementById('message');
    el.innerHTML = `
        ⚠️ Não foi possível conectar ao backend.<br>
        <small>Certifique-se de que <code>python app.py</code> está rodando em localhost:5000</small>
    `;
    el.className = 'message-banner bust';
}

// --- Inicialização -------------------------------------------------------
async function init() {
    uiManager = new UIManager(
        () => gameState,
        selectedIndices,
        handleRoll,
        handleBank,
        newGame,
    );

    // Carrega as probabilidades de bust (usadas no indicador de risco)
    const probs = await fetchBustProbs();
    uiManager.bustProbs = probs;

    await refreshState();
}

init();