"""
game_logic.py
─────────────
Implementa as regras de pontuação do Farkle (versão Kingdom Come Deliverance).
Inclui combinações: 1s e 5s avulsos, trincas, quadras, sequências, etc.
Também define a classe GameState que guarda o estado de uma partida.
"""

from __future__ import annotations
from typing import List, Tuple, Dict

class FarkleRules:
    """Todas as regras de pontuação em métodos estáticos."""

    # Base para pontuação de três dados iguais: 1 → 1000, 2 → 200, 3 → 300, ...
    _TRIPLE_BASE = {1: 1000, 2: 200, 3: 300, 4: 400, 5: 500, 6: 600}

    @classmethod
    def calculate_score(cls, dice: List[int]) -> Tuple[int, List[int]]:
        """
        Dada uma lista de valores (ex: [1,2,3,4,5,6]), retorna:
          - pontuação total da melhor combinação possível
          - índices dos dados que foram usados para formar essa pontuação
        A ordem de prioridade é: sequências > combinações múltiplas (6,5,4,3 iguais) > 1 e 5 avulsos.
        """
        if not dice:
            return 0, []

        n = len(dice)
        counts = [0] * 7          # índices 1..6; counts[1] = quantos 1s apareceram
        for v in dice:
            counts[v] += 1

        # --- 1. Sequências (usam todos os dados) ---
        # Sequência 1-6 (se tiver pelo menos um de cada face)
        if n >= 6 and all(counts[v] >= 1 for v in range(1, 7)):
            return 1500, list(range(6))   # Índices 0..5 (todos os dados)

        # Sequência 1-5
        if n >= 5 and all(counts[v] >= 1 for v in (1,2,3,4,5)):
            idx = _first_indices(dice, {1,2,3,4,5})
            return 500, idx

        # Sequência 2-6
        if n >= 5 and all(counts[v] >= 1 for v in (2,3,4,5,6)):
            idx = _first_indices(dice, {2,3,4,5,6})
            return 750, idx

        # --- 2. Combinações iguais (sextetos, quintetos, quartetos, trincas) e avulsos ---
        score = 0
        used  = [False] * n       # marca quais dados já foram contabilizados
        rem   = counts[:]         # cópia para ir diminuindo as contagens

        for v in range(1, 7):
            base = cls._TRIPLE_BASE[v]
            if rem[v] >= 6:
                score += base * 8   # 6 iguais vale 8× a trinca
                _mark_n(dice, used, v, 6)
                rem[v] = 0
            elif rem[v] >= 5:
                score += base * 4
                _mark_n(dice, used, v, 5)
                rem[v] -= 5
            elif rem[v] >= 4:
                score += base * 2
                _mark_n(dice, used, v, 4)
                rem[v] -= 4
            elif rem[v] >= 3:
                score += base
                _mark_n(dice, used, v, 3)
                rem[v] -= 3

        # Avulsos: 1 vale 100, 5 vale 50 (desde que não tenham sido usados nas combinações acima)
        for i in range(n):
            if not used[i]:
                if dice[i] == 1:
                    score += 100
                    used[i] = True
                elif dice[i] == 5:
                    score += 50
                    used[i] = True

        used_idx = [i for i, u in enumerate(used) if u]
        return score, used_idx

    @classmethod
    def is_bust(cls, dice: List[int]) -> bool:
        """Retorna True se a jogada não marca nenhum ponto (Farkle)."""
        score, _ = cls.calculate_score(dice)
        return score == 0

    @classmethod
    def best_keep(cls, dice: List[int]) -> Tuple[int, List[int]]:
        """Por enquanto, é igual a calculate_score. No futuro poderia ser mais esperta."""
        return cls.calculate_score(dice)

# --- Funções auxiliares (fora da classe) ---

def _mark_n(dice: List[int], used: List[bool], value: int, n: int) -> None:
    """Marca os primeiros 'n' dados que têm o valor 'value' como usados."""
    count = 0
    for i in range(len(dice)):
        if dice[i] == value and not used[i] and count < n:
            used[i] = True
            count += 1

def _first_indices(dice: List[int], values: set) -> List[int]:
    """Dado um conjunto de valores, retorna a primeira ocorrência de cada um (na ordem em que aparecem)."""
    seen = {}
    result = []
    for i, v in enumerate(dice):
        if v in values and v not in seen:
            seen[v] = True
            result.append(i)
    return result

# --- Estado do jogo ---

class GameState:
    """
    Guarda tudo o que acontece em uma partida: pontuações, turno atual, dados na mesa,
    pontos do turno, fase, etc.
    Fases:
      'roll' → esperando jogador/IA rolar os dados
      'keep' → jogador humano deve selecionar dados (a IA não usa essa fase)
      'bust' → turno terminou sem pontuar (só ocorre depois de uma rolagem sem pontos)
      'win'  → jogo acabou
    """

    def __init__(self):
        self.reset()

    def reset(self) -> None:
        self.scores = {'player': 0, 'ai': 0}
        self.current_turn = 'player'      # 'player' ou 'ai'
        self.current_dice = []            # dados que estão na mesa (após rolagem)
        self.kept_dice = []               # dados já guardados no turno atual
        self.turn_score = 0               # pontos acumulados neste turno
        self.remaining_dice = 6           # quantos dados serão rolados na próxima rolagem
        self.phase = 'roll'
        self.message = 'Sua vez! Role os dados.'
        self.game_over = False
        self.winner = None
        # Para exibir os valores esperados da IA no frontend
        self.last_ev_roll = 0.0
        self.last_ev_bank = 0.0

    def to_dict(self) -> Dict:
        """Converte o estado para um dicionário JSON-friendly."""
        return {
            'scores':          self.scores.copy(),
            'turn':            self.current_turn,
            'current_dice':    self.current_dice[:],
            'kept_dice':       self.kept_dice[:],
            'turn_score':      self.turn_score,
            'remaining_dice':  self.remaining_dice,
            'phase':           self.phase,
            'message':         self.message,
            'game_over':       self.game_over,
            'winner':          self.winner,
            'ev_roll':         round(self.last_ev_roll, 1),
            'ev_bank':         round(self.last_ev_bank, 1),
        }