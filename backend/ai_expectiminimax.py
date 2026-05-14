"""
ai_expectiminimax.py
────────────────────
IA para o Farkle usando Expectiminimax + Monte Carlo.

Por que esse algoritmo?
  O Farkle tem dois tipos de "nós":
    - Nós MAX: onde a IA escolhe entre BANCAR ou ROLAR.
    - Nós CHANCE: onde a sorte decide o resultado da rolagem.
  O Expectiminimax mistura os dois: maximização nos nós de decisão,
  e média ponderada (valor esperado) nos nós de chance.
  Como a árvore de possibilidades é enorme, usamos Monte Carlo para
  estimar o valor esperado em cada nó de chance.

A IA decide:
  1. Rolou os dados, guardou todos que pontuam (estratégia esfomeada kkkkkk).
  2. Calcula EV(bancar) = pontuação total atual (incluindo turn_score).
  3. Calcula EV(rolar) através da árvore Expectiminimax.
  4. Se EV(rolar) > EV(bancar) + margem, rola; senão, banca.
"""

from __future__ import annotations
import math
import logging
from typing import Tuple

from config import TARGET_SCORE, EXPECTIMINIMAX_DEPTH, MONTE_CARLO_SIMULATIONS, BANK_MARGIN
from game_logic import FarkleRules, GameState
from utils import roll_dice, clone_game_state

log = logging.getLogger(__name__)

# --- Pré-computação das probabilidades de bust (Farkle) -----------------

def _precompute_bust_probabilities(n_sims: int = 5000) -> dict[int, float]:
    """Roda milhares de simulações para estimar a chance de não pontuar com N dados.
       Essas probabilidades são usadas apenas para log e para heurísticas de risco."""
    probs = {}
    for n in range(1, 7):
        busts = 0
        for _ in range(n_sims):
            if FarkleRules.is_bust(roll_dice(n)):
                busts += 1
        probs[n] = busts / n_sims
    return probs

# Calculado uma única vez quando o módulo é carregado
BUST_PROB = _precompute_bust_probabilities()
log.info("Probabilidades de bust pré-computadas: %s",
         {k: f"{v:.2%}" for k, v in BUST_PROB.items()})

# --- Classe da IA -------------------------------------------------------

class ExpectiminimaxAI:
    def __init__(self, depth: int = EXPECTIMINIMAX_DEPTH):
        self.depth = depth

    def _evaluate(self, state: GameState) -> float:
        """
        Função heurística para nós folha da árvore.
        Quanto vale um estado para a IA?
        Base = pontuação total que a IA teria se bancasse agora.
        Bônus enorme se isso já for vitória.
        Ajustes de risco: se estiver na frente, penaliza (incentiva conservadorismo);
        se estiver atrás, bonifica (incentiva agressividade).
        """
        ai_total    = state.scores['ai'] + state.turn_score
        player_total = state.scores['player']
        lead         = ai_total - player_total

        value = float(ai_total)

        if ai_total >= TARGET_SCORE:
            return value + 100_000.0   # Vitória certa, valor altíssimo

        # Ajusta conforme a vantagem/desvantagem
        if lead > 1000:
            value *= 0.85      # muito na frente → conservador
        elif lead < -600:
            value *= 1.20      # muito atrás → agressivo
        elif lead < -200:
            value *= 1.10

        return value

    def _max_node(self, state: GameState, depth: int) -> float:
        """
        Nó MAX: a IA escolhe a melhor ação entre BANCAR e ROLAR.
        Retorna o valor (pontuação esperada) do melhor caminho.
        """
        ai_total = state.scores['ai'] + state.turn_score

        if ai_total >= TARGET_SCORE:
            return 1_000_000.0   # já venceu, qualquer coisa é irrelevante

        # Valor de bancar agora (certo)
        bank_value = float(ai_total)

        # Valor esperado de rolar (incerto)
        roll_value = -math.inf
        if depth > 0 and state.remaining_dice > 0:
            roll_value = self._chance_node(state, state.remaining_dice, depth - 1)
        elif depth > 0 and state.remaining_dice == 0:
            # Hot dice: todos os 6 dados foram guardados, rola 6 novamente
            roll_value = self._chance_node(state, 6, depth - 1)

        return max(bank_value, roll_value)

    def _chance_node(self, state: GameState, remaining_dice: int, depth: int) -> float:
        """
        Nó CHANCE: calcula o valor esperado de rolar 'remaining_dice' dados.
        Usa Monte Carlo: simula várias rolagens, para cada uma:
          - Se for bust, contribui com 0.
          - Se pontuar, avança para o próximo nó MAX (com o estado atualizado).
        A média das simulações é o valor esperado.
        """
        if depth < 0 or remaining_dice <= 0:
            return self._evaluate(state)

        total_value = 0.0

        for _ in range(MONTE_CARLO_SIMULATIONS):
            dice = roll_dice(remaining_dice)
            score, used_idx = FarkleRules.calculate_score(dice)

            if score == 0:
                total_value += 0.0   # bust, perde tudo
            else:
                # Cria um clone do estado e aplica a guardada dos dados que pontuaram
                child = clone_game_state(state)
                child.turn_score += score
                child.kept_dice.extend(dice[i] for i in used_idx)

                new_rem = remaining_dice - len(used_idx)
                if new_rem == 0:
                    new_rem = 6
                child.remaining_dice = new_rem

                total_value += self._max_node(child, depth)

        return total_value / MONTE_CARLO_SIMULATIONS

    def decide(self, state: GameState) -> Tuple[str, str]:
        """
        Interface principal: decide entre 'bank' ou 'roll' e retorna uma justificativa
        para exibir no frontend.
        """
        ai_total = state.scores['ai'] + state.turn_score
        player_total = state.scores['player']
        rem_dice = state.remaining_dice if state.remaining_dice > 0 else 6

        # Casos triviais (não precisa de árvore)
        if state.remaining_dice == 0:
            return 'roll', '🔥 Hot dice! Todos os dados marcaram — rolar 6 novamente.'

        if ai_total >= TARGET_SCORE:
            return 'bank', f'🏆 Vitória garantida com {ai_total} pts! Bancar imediatamente.'

        # Calcula os valores esperados via Expectiminimax
        ev_bank = float(ai_total)
        ev_roll = self._chance_node(state, rem_dice, self.depth - 1)

        # Guarda para mostrar no frontend
        state.last_ev_bank = ev_bank
        state.last_ev_roll = ev_roll

        bust_pct = BUST_PROB.get(rem_dice, 0.5) * 100
        lead = ai_total - player_total

        # Decisão com margem de segurança (evita oscilações)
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