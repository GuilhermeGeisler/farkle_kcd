"""
ai_expectiminimax.py
────────────────────
IA para o Farkle usando Expectiminimax com Monte Carlo nos nós de chance.

Estrutura da árvore de decisão:
────────────────────────────────────────────────────────────────
  MAX_NODE  →  escolhe a melhor ação (bancar OU rolar)
      └── CHANCE_NODE  →  valor esperado sobre todas as rolagens possíveis
              ├── bust  →  0  (perde pontos do turno)
              └── score →  MAX_NODE no estado resultante
────────────────────────────────────────────────────────────────

Heurísticas de risco incorporadas:
  • Agressividade adaptativa: IA arrisca mais quando está atrás no placar
  • Conservadorismo: IA banca com segurança quando está perto da vitória
  • Ajuste por dados restantes: probabilidade de bust pré-calculada
  • Margem de decisão configurável (BANK_MARGIN) evita oscilação

Reflexão sobre algoritmos:
  O Expectiminimax é o mais adequado porque o Farkle é um jogo estocástico
  com decisões do jogador (nós MAX) intercaladas com eventos aleatórios (nós
  CHANCE — as rolagens). Um Minimax puro ignoraria a aleatoriedade; um Monte
  Carlo puro não teria a estrutura de decisão adversarial. O Expectiminimax
  captura ambos: raciocina sobre o que fazer *em cada possível resultado* da
  rolagem, ponderando pela probabilidade de cada outcome.

  O Monte Carlo Tree Search (MCTS) seria uma alternativa válida: em vez de
  avaliar todos os nós, amostraria trajetórias completas e construiria a
  árvore de forma adaptativa — especialmente útil se a profundidade fosse
  muito maior (mais níveis de decisão). Com profundidade 3 e 300 simulações
  por nó, o Expectiminimax + MC já converge bem para este jogo.
"""

from __future__ import annotations
import math
import logging
from typing import Tuple

from config import (
    TARGET_SCORE,
    EXPECTIMINIMAX_DEPTH,
    MONTE_CARLO_SIMULATIONS,
    BANK_MARGIN,
)
from game_logic import FarkleRules, GameState
from utils import roll_dice, clone_game_state

log = logging.getLogger(__name__)


# ─── Pré-computação de probabilidades ────────────────────────────────────────

def _precompute_bust_probabilities(n_sims: int = 5000) -> dict[int, float]:
    """
    Estima P(bust | n_dados) via Monte Carlo na inicialização.
    Usado para logging e para a heurística de ajuste de risco.
    """
    probs: dict[int, float] = {}
    for n in range(1, 7):
        busts = sum(
            1 for _ in range(n_sims)
            if FarkleRules.is_bust(roll_dice(n))
        )
        probs[n] = busts / n_sims
    return probs


# Calculado uma vez no import do módulo
BUST_PROB: dict[int, float] = _precompute_bust_probabilities()
log.info("Probabilidades de bust pré-computadas: %s",
         {k: f"{v:.2%}" for k, v in BUST_PROB.items()})


# ─── IA Expectiminimax ────────────────────────────────────────────────────────

class ExpectiminimaxAI:
    """
    Agente de IA para o Farkle baseado em Expectiminimax.

    A cada turno, o agente:
      1. Rola os dados.
      2. Guarda todos os dados que pontuam (estratégia gulosa no keep).
      3. Decide entre BANCAR (garantir pontos) ou ROLAR (buscar mais).

    A decisão é tomada pelo método `decide()`, que constrói uma árvore
    Expectiminimax com nós MAX (decisões) e CHANCE (rolagens aleatórias),
    usando Monte Carlo para aproximar o valor esperado dos nós de chance.
    """

    def __init__(self, depth: int = EXPECTIMINIMAX_DEPTH):
        self.depth = depth

    # ── Função de Avaliação (folha da árvore) ─────────────────────────────────

    def _evaluate(self, state: GameState) -> float:
        """
        Heurística terminal: quanto vale este estado para a IA?

        Raciocínio:
          • Base: pontuação total que a IA teria se bancasse agora
          • Bônus enorme se isso já garante a vitória
          • Penalidade se a IA estiver muito na frente (incentiva conservadorismo)
          • Bônus se estiver atrás (incentiva agressividade)
        """
        ai_total    = state.scores['ai'] + state.turn_score
        player_total = state.scores['player']
        lead         = ai_total - player_total

        value = float(ai_total)

        # Vitória iminente: banco imediato vale tudo
        if ai_total >= TARGET_SCORE:
            return value + 100_000.0

        # Ajuste de risco por posição no placar
        if lead > 1000:
            value *= 0.85    # na frente: ser conservador
        elif lead < -600:
            value *= 1.20    # atrás: arriscar mais
        elif lead < -200:
            value *= 1.10    # levemente atrás: um pouco mais agressivo

        return value

    # ── Nó MAX: a IA escolhe a melhor ação ────────────────────────────────────

    def _max_node(self, state: GameState, depth: int) -> float:
        """
        Nó MAX da árvore Expectiminimax.
        A IA decide entre BANCAR (valor certo) ou ROLAR (valor esperado).
        Retorna o valor do melhor caminho.
        """
        ai_total = state.scores['ai'] + state.turn_score

        # Bancar já garante vitória → valor máximo
        if ai_total >= TARGET_SCORE:
            return 1_000_000.0

        # Valor de bancar agora (certo)
        bank_value = float(ai_total)

        # Valor esperado de continuar rolando (incerto)
        roll_value = -math.inf
        if depth > 0 and state.remaining_dice > 0:
            roll_value = self._chance_node(state, state.remaining_dice, depth - 1)
        elif depth > 0 and state.remaining_dice == 0:
            # Hot dice: todos os dados marcaram → rolar 6 novamente
            roll_value = self._chance_node(state, 6, depth - 1)

        return max(bank_value, roll_value)

    # ── Nó CHANCE: valor esperado sobre todas as rolagens ─────────────────────

    def _chance_node(self, state: GameState, remaining_dice: int, depth: int) -> float:
        """
        Nó CHANCE da árvore Expectiminimax.
        Aproxima E[valor | rolar `remaining_dice` dados] via Monte Carlo.

        Para cada simulação:
          • Se bust → contribuição = 0 (perde o turno)
          • Se marca pontos → contribuição = MAX_NODE no estado resultante
        """
        if depth < 0 or remaining_dice <= 0:
            return self._evaluate(state)

        total_value = 0.0

        for _ in range(MONTE_CARLO_SIMULATIONS):
            dice = roll_dice(remaining_dice)
            score, used_idx = FarkleRules.calculate_score(dice)

            if score == 0:
                # Bust: perde todos os pontos do turno
                total_value += 0.0
            else:
                # Cria estado filho após guardar os dados que pontuaram
                child = clone_game_state(state)
                child.turn_score += score
                child.kept_dice.extend(dice[i] for i in used_idx)

                new_rem = remaining_dice - len(used_idx)
                if new_rem == 0:
                    new_rem = 6   # Hot dice!
                child.remaining_dice = new_rem

                # Propaga para o próximo nó MAX
                total_value += self._max_node(child, depth)

        return total_value / MONTE_CARLO_SIMULATIONS

    # ── Decisão Principal ─────────────────────────────────────────────────────

    def decide(self, state: GameState) -> Tuple[str, str]:
        """
        Ponto de entrada: decide 'bank' ou 'roll' e retorna justificativa
        detalhada com os valores de EV usados na decisão.

        Retorna:
          (ação: 'bank' | 'roll', razão: str com detalhes do raciocínio)
        """
        ai_total   = state.scores['ai'] + state.turn_score
        player_total = state.scores['player']
        rem_dice   = state.remaining_dice if state.remaining_dice > 0 else 6

        # ── Casos especiais triviais ─────────────────────────────────────────
        if state.remaining_dice == 0:
            return 'roll', '🔥 Hot dice! Todos os dados marcaram — rolar 6 novamente.'

        if ai_total >= TARGET_SCORE:
            return 'bank', f'🏆 Vitória garantida com {ai_total} pts! Bancar imediatamente.'

        # ── Expectiminimax ───────────────────────────────────────────────────
        ev_bank = float(ai_total)
        ev_roll = self._chance_node(state, rem_dice, self.depth - 1)

        # Guarda no estado para exibir no frontend
        state.last_ev_bank = ev_bank
        state.last_ev_roll = ev_roll

        bust_pct = BUST_PROB.get(rem_dice, 0.5) * 100
        lead     = ai_total - player_total

        # ── Lógica de decisão com margem configurável ────────────────────────
        if ev_roll > ev_bank + BANK_MARGIN:
            reason = (
                f'📈 EV[rolar]={ev_roll:.0f} > EV[bancar]={ev_bank:.0f} '
                f'(+{ev_roll - ev_bank:.0f} pts esperados). '
                f'Risco de bust: {bust_pct:.0f}%. '
            )
            if lead < -600:
                reason += '⚔️ Atrás no placar — estratégia agressiva.'
            elif lead > 800:
                reason += '🛡️ Na frente, mas EV justifica rolar.'
            else:
                reason += '⚖️ EV favorece continuar.'
            return 'roll', reason
        else:
            reason = (
                f'⚖️ EV[bancar]={ev_bank:.0f} ≥ EV[rolar]={ev_roll:.0f}. '
                f'Risco de bust com {rem_dice} dados: {bust_pct:.0f}%. '
            )
            if ai_total + 500 >= TARGET_SCORE:
                reason += '🎯 Perto da meta — banca com segurança.'
            elif lead > 500:
                reason += '🛡️ Na frente — proteger vantagem.'
            else:
                reason += '⚠️ Risco não compensa. Bancar.'
            return 'bank', reason