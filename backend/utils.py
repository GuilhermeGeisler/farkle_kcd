"""
utils.py
────────
Utilitários: rolagem de dados e clonagem de estado.
"""

from __future__ import annotations
import random
import copy
from typing import List, TYPE_CHECKING

if TYPE_CHECKING:
    from game_logic import GameState


def roll_dice(num: int) -> List[int]:
    """Rola `num` dados de 6 faces e retorna lista de resultados (1–6)."""
    if num <= 0:
        return []
    return [random.randint(1, 6) for _ in range(num)]


def clone_game_state(state: "GameState") -> "GameState":
    """
    Cria uma cópia rasa-mas-segura do estado para uso nas simulações da IA.
    Usa copy.copy() para o objeto e recria as estruturas mutáveis.
    """
    from game_logic import GameState   # evita import circular no nível de módulo
    new = GameState.__new__(GameState)
    new.scores          = state.scores.copy()
    new.current_turn    = state.current_turn
    new.current_dice    = state.current_dice[:]
    new.kept_dice       = state.kept_dice[:]
    new.turn_score      = state.turn_score
    new.remaining_dice  = state.remaining_dice
    new.phase           = state.phase
    new.message         = state.message
    new.game_over       = state.game_over
    new.winner          = state.winner
    new.last_ev_roll    = state.last_ev_roll
    new.last_ev_bank    = state.last_ev_bank
    return new