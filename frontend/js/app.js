/**
 * app.js
 * Ponto de entrada do frontend — orquestra todos os módulos.
 *
 * Fluxo do jogador:
 *   Rolar → Fase keep → Selecionar dados → Confirmar (keep) → Rolar ou Bancar
 *
 * Fluxo da IA (automático, disparado após turno do jogador):
 *   POST /api/ai_turn → backend executa tudo → frontend exibe resultado
 */

import { apiCall, fetchBustProbs } from './api.js';
import { UIManager } from './uiManager.js';

// ─── Estado global ────────────────────────────────────────────────────────────

let gameState      = null;
let selectedIndices = new Set();
let uiManager      = null;

// Expõe toggleDie globalmente (chamado via onclick nas divs dos dados)
window.toggleDie = (idx) => {
    if (gameState?.phase === 'keep' && gameState?.turn === 'player') {
        selectedIndices.has(idx)
            ? selectedIndices.delete(idx)
            : selectedIndices.add(idx);
        uiManager.updateUI(gameState);
    }
};

// ─── Comunicação com backend ──────────────────────────────────────────────────

async function refreshState() {
    try {
        gameState = await apiCall('/state');
        uiManager.updateUI(gameState);
    } catch (err) {
        showConnectionError(err.message);
    }
}

// ─── Ações do jogador ─────────────────────────────────────────────────────────

/**
 * Botão "Rolar" cobre três casos:
 *  1. Fase 'bust'  → encerra turno
 *  2. Fase 'keep' com seleção → confirma dados (POST /keep)
 *  3. Fase 'roll'  → rola os dados (POST /roll)
 */
async function handleRoll() {
    if (!gameState || gameState.turn !== 'player' || gameState.game_over) return;

    try {
        if (gameState.phase === 'bust') {
            // Caso 1: encerrar turno após bust
            gameState = await apiCall('/end_turn', 'POST');
            uiManager.updateUI(gameState);
            if (!gameState.game_over && gameState.turn === 'ai') {
                await runAITurn();
            }
            return;
        }

        if (gameState.phase === 'keep' && selectedIndices.size > 0) {
            // Caso 2: confirmar dados selecionados
            const res = await apiCall('/keep', 'POST', {
                kept_indices: [...selectedIndices],
            });
            gameState = res;
            selectedIndices.clear();
            uiManager.updateUI(gameState);
            return;
        }

        // Caso 3: rolar dados normalmente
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
        if (!gameState.game_over && gameState.turn === 'ai') {
            await runAITurn();
        }
    } catch (err) {
        showError(err.message);
    }
}

// ─── Turno da IA ──────────────────────────────────────────────────────────────

async function runAITurn() {
    uiManager.updateDecisionLog('🤖 IA calculando Expectiminimax...');
    try {
        const res = await apiCall('/ai_turn', 'POST');
        gameState = res.state;

        // Exibe logs no painel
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

// ─── Novo jogo ────────────────────────────────────────────────────────────────

async function newGame() {
    try {
        const res = await apiCall('/new_game', 'POST');
        gameState = res.state;
        selectedIndices.clear();
        uiManager.updateDecisionLog(null);
        document.getElementById('ai-log-entries').innerHTML = '<em>Nenhum turno registrado ainda.</em>';
        document.getElementById('win-overlay').classList.remove('visible');
        uiManager.updateUI(gameState);
    } catch (err) {
        showError(err.message);
    }
}

// ─── Feedback de erro ─────────────────────────────────────────────────────────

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

// ─── Inicialização ────────────────────────────────────────────────────────────

async function init() {
    uiManager = new UIManager(
        () => gameState,
        selectedIndices,
        handleRoll,
        handleBank,
        newGame,
    );

    // Carrega probabilidades de bust para o indicador de risco
    const probs = await fetchBustProbs();
    uiManager.bustProbs = probs;

    await refreshState();
}

init();