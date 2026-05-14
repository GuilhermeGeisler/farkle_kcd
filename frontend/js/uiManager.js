/**
 * uiManager.js
 * Gerencia toda a interface: placar, dados, botões, painel de IA.
 */
import { renderDie, renderMiniDie } from './diceRenderer.js';

export class UIManager {
    /**
     * @param {function}  getState      - Retorna o estado atual do jogo
     * @param {Set}       selectedSet   - Conjunto de índices selecionados
     * @param {function}  onRoll        - Callback: rolar dados
     * @param {function}  onBank        - Callback: bancar pontos
     * @param {function}  onNewGame     - Callback: novo jogo
     */
    constructor(getState, selectedSet, onRoll, onBank, onNewGame) {
        this.getState       = getState;
        this.selectedIndices = selectedSet;
        this.onRoll         = onRoll;
        this.onBank         = onBank;
        this.onNewGame      = onNewGame;
        this.bustProbs      = {};   // preenchido externamente
        this._bindEvents();
    }

    _bindEvents() {
        document.getElementById('btn-roll').onclick    = () => this.onRoll();
        document.getElementById('btn-bank').onclick    = () => this.onBank();
        document.getElementById('btn-new').onclick     = () => this.onNewGame();
        document.getElementById('play-again').onclick  = () => this.onNewGame();
    }

    // ── Atualização principal ─────────────────────────────────────────────────

    updateUI(state) {
        if (!state) return;
        this._updateScores(state);
        this._updateTurnStrip(state);
        this._updateMessage(state);
        this._updateButtons(state);
        this._renderDiceTable(state);
        this._updateBustIndicator(state);
        this._updateWinOverlay(state);
    }

    // ── Placar ────────────────────────────────────────────────────────────────

    _updateScores(state) {
        const TARGET = 4000;
        ['player', 'ai'].forEach(who => {
            const sc = state.scores[who];
            document.getElementById(`score-${who}`).textContent = sc.toLocaleString('pt-BR');
            document.getElementById(`bar-${who}`).style.width   = `${Math.min((sc / TARGET) * 100, 100)}%`;
            document.getElementById(`card-${who}`)
                .classList.toggle('active-turn', state.turn === who && !state.game_over);
        });
    }

    // ── Strip de turno ────────────────────────────────────────────────────────

    _updateTurnStrip(state) {
        document.getElementById('turn-score').textContent     = state.turn_score.toLocaleString('pt-BR');
        document.getElementById('remaining-dice').textContent = state.remaining_dice;
    }

    // ── Mensagem central ──────────────────────────────────────────────────────

    _updateMessage(state) {
        const el  = document.getElementById('message');
        el.innerHTML = state.message;
        el.className = 'message-banner';
        if (state.phase === 'bust')  el.classList.add('bust');
        if (state.game_over)         el.classList.add('win');
    }

    // ── Botões ────────────────────────────────────────────────────────────────

    _updateButtons(state) {
        const isPlayer = state.turn === 'player' && !state.game_over;
        const hasSel   = this.selectedIndices.size > 0;

        const canRoll = isPlayer && (
            state.phase === 'roll' ||
            (state.phase === 'keep' && hasSel) ||
            state.phase === 'bust'
        );
        const canBank = isPlayer && state.turn_score > 0 && state.phase === 'roll';

        const rollBtn = document.getElementById('btn-roll');
        const bankBtn = document.getElementById('btn-bank');

        rollBtn.disabled = !canRoll;
        bankBtn.disabled = !canBank;

        if (state.phase === 'bust') {
            rollBtn.textContent = '💀 Encerrar Turno';
        } else if (state.phase === 'keep' && hasSel) {
            rollBtn.textContent = `✓ Confirmar (${this.selectedIndices.size} dado${this.selectedIndices.size > 1 ? 's' : ''})`;
        } else {
            rollBtn.textContent = '🎲 Rolar';
        }

        bankBtn.textContent = canBank
            ? `🏛 Bancar (${state.turn_score.toLocaleString('pt-BR')} pts)`
            : '🏛 Bancar';
    }

    // ── Mesa de dados ─────────────────────────────────────────────────────────

    _renderDiceTable(state) {
        const row      = document.getElementById('dice-row');
        const keptRow  = document.getElementById('kept-row');
        const keptSec  = document.getElementById('kept-section');

        // Dados na mesa
        if (state.current_dice && state.current_dice.length > 0) {
            const canSelect = state.phase === 'keep' && state.turn === 'player';
            row.innerHTML = state.current_dice.map((v, i) => {
                const sel     = this.selectedIndices.has(i);
                const onClick = canSelect ? `window.toggleDie(${i})` : null;
                return renderDie(v, i, { selected: sel, onClick });
            }).join('');
        } else {
            row.innerHTML = '<p class="dice-empty">Nenhum dado na mesa. Role!</p>';
        }

        // Dados guardados
        if (state.kept_dice && state.kept_dice.length > 0) {
            keptSec.style.display = '';
            keptRow.innerHTML = state.kept_dice.map((v, i) =>
                renderDie(v, i, { kept: true })
            ).join('');
        } else {
            keptSec.style.display = 'none';
        }
    }

    // ── Indicador de risco/bust ────────────────────────────────────────────────

    _updateBustIndicator(state) {
        const el = document.getElementById('bust-indicator');
        if (!el) return;

        const n   = state.remaining_dice;
        const pct = this.bustProbs[String(n)];
        if (pct == null || state.game_over) {
            el.style.display = 'none';
            return;
        }

        el.style.display = '';
        const pctInt  = Math.round(pct * 100);
        let color = pct < 0.20 ? '#5cb85c' : pct < 0.40 ? '#f0ad4e' : '#c0392b';
        el.innerHTML = `
            <span style="color:${color}; font-weight:700">${pctInt}%</span>
            <span> de bust com ${n} dado${n > 1 ? 's' : ''}</span>
        `;
    }

    // ── Overlay de vitória ────────────────────────────────────────────────────

    _updateWinOverlay(state) {
        const overlay = document.getElementById('win-overlay');
        if (!overlay) return;
        if (state.game_over) {
            overlay.classList.add('visible');
            const won = state.winner === 'player';
            document.getElementById('win-icon').textContent      = won ? '🏆' : '💀';
            document.getElementById('win-title').textContent     = won ? 'VITÓRIA!' : 'DERROTA';
            document.getElementById('win-subtitle').textContent  = won
                ? `Você venceu com ${state.scores.player.toLocaleString('pt-BR')} pontos!`
                : `IA venceu com ${state.scores.ai.toLocaleString('pt-BR')} pontos.`;
        } else {
            overlay.classList.remove('visible');
        }
    }

    // ── Painel da IA ──────────────────────────────────────────────────────────

    /**
     * Exibe o log completo do turno da IA.
     * @param {Array} logs - Entradas de log do backend
     */
    appendAILog(logs) {
        const container = document.getElementById('ai-log-entries');
        if (!logs || logs.length === 0) return;

        const html = [...logs].reverse().map(entry => {
            const diceHtml = entry.dice.map(v => renderMiniDie(v)).join('');
            if (entry.bust) {
                return `<div class="log-entry log-bust">
                    <span class="log-dice">${diceHtml}</span>
                    💀 <strong>Farkle!</strong> ${entry.reason}
                </div>`;
            }
            const keptHtml = entry.kept.map(v => renderMiniDie(v)).join('');
            return `<div class="log-entry">
                <span class="log-dice">${diceHtml}</span>
                <span class="log-kept">→ guardou: ${keptHtml}</span>
                <span class="log-score">+${entry.score} pts</span>
                <br>
                <span class="log-decision ${entry.decision === 'bank' ? 'dec-bank' : 'dec-roll'}">
                    ${entry.decision === 'bank' ? '🏛 BANCAR' : '🎲 ROLAR'}
                </span>
                <span class="log-reason">${entry.reason}</span>
                <span class="log-ev">EV rolar: ${entry.ev_roll} | EV bancar: ${entry.ev_bank}</span>
            </div>`;
        }).join('');

        container.insertAdjacentHTML('afterbegin', html);

        // Limita histórico a 30 entradas
        const entries = container.querySelectorAll('.log-entry');
        if (entries.length > 30) {
            for (let i = 30; i < entries.length; i++) entries[i].remove();
        }
    }

    /**
     * Atualiza o painel de raciocínio atual da IA.
     * @param {string|null} reason
     * @param {number}      evRoll
     * @param {number}      evBank
     */
    updateDecisionLog(reason, evRoll = 0, evBank = 0) {
        const div = document.getElementById('ai-decision-log');
        if (!div) return;
        if (!reason) {
            div.innerHTML = '<em>Aguardando o turno da IA...</em>';
            return;
        }
        div.innerHTML = `
            <div class="decision-reason">${reason}</div>
            ${evRoll || evBank ? `
            <div class="decision-ev">
                <span>📈 EV Rolar: <strong>${Math.round(evRoll)}</strong></span>
                <span>🏛 EV Bancar: <strong>${Math.round(evBank)}</strong></span>
            </div>` : ''}
        `;
    }
}