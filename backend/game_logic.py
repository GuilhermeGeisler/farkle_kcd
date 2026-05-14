"""
game_logic.py
─────────────
Motor de regras do Farkle (Kingdom Come: Deliverance).

Regras de pontuação implementadas:
  • 1 avulso        = 100 pts
  • 5 avulso        =  50 pts
  • Três 1s         = 1000 pts
  • Três Xs (2-6)   = X * 100 pts
  • Quatro iguais   = 2 × (três iguais)
  • Cinco iguais    = 4 × (três iguais)
  • Seis iguais     = 8 × (três iguais)
  • Sequência 1-5   =  500 pts
  • Sequência 2-6   =  750 pts
  • Sequência 1-6   = 1500 pts
  • Bust            = 0 pts, perde acumulado do turno
  • Hot Dice        = todos marcaram → rolar 6 novamente
"""

from __future__ import annotations
from typing import List, Tuple, Dict


# ─── Motor de Pontuação ───────────────────────────────────────────────────────

class FarkleRules:
    """Implementa todas as regras de pontuação do Farkle KCD."""

    # Pontuação base de uma trinca para cada face
    _TRIPLE_BASE = {1: 1000, 2: 200, 3: 300, 4: 400, 5: 500, 6: 600}

    @classmethod
    def calculate_score(cls, dice: List[int]) -> Tuple[int, List[int]]:
        """
        Recebe uma lista de valores de dados e retorna
          (pontuação_total, índices_dos_dados_que_pontuaram).

        A função tenta encontrar o conjunto de maior pontuação,
        respeitando a prioridade: sequências > combinações múltiplas > avulsos.
        """
        if not dice:
            return 0, []

        n = len(dice)
        counts = [0] * 7          # counts[v] = quantas vezes v apareceu
        for v in dice:
            counts[v] += 1

        # ── 1. Sequências (têm prioridade, usam dados específicos) ────────────
        if n >= 6 and all(counts[v] >= 1 for v in range(1, 7)):
            return 1500, list(range(6))

        if n >= 5 and all(counts[v] >= 1 for v in (1, 2, 3, 4, 5)):
            idx = _first_indices(dice, {1, 2, 3, 4, 5})
            return 500, idx

        if n >= 5 and all(counts[v] >= 1 for v in (2, 3, 4, 5, 6)):
            idx = _first_indices(dice, {2, 3, 4, 5, 6})
            return 750, idx

        # ── 2. Combinações múltiplas (4×, 5×, 6×, 3×) e avulsos 1 / 5 ───────
        score = 0
        used  = [False] * n
        rem   = counts[:]   # cópia mutável das contagens

        for v in range(1, 7):
            base = cls._TRIPLE_BASE[v]
            if rem[v] >= 6:
                score += base * 8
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

        # Avulsos individuais (somente se não usados acima)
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
        """True se nenhum dado pontua (Farkle)."""
        score, _ = cls.calculate_score(dice)
        return score == 0

    @classmethod
    def best_keep(cls, dice: List[int]) -> Tuple[int, List[int]]:
        """
        Retorna (pontuação, índices) do melhor subconjunto a guardar.
        Por padrão, guarda todos os dados que marcam pontos.
        """
        return cls.calculate_score(dice)


# ─── Helpers internos ─────────────────────────────────────────────────────────

def _mark_n(dice: List[int], used: List[bool], value: int, n: int) -> None:
    """Marca os primeiros n dados com 'value' como usados."""
    count = 0
    for i in range(len(dice)):
        if dice[i] == value and not used[i] and count < n:
            used[i] = True
            count += 1


def _first_indices(dice: List[int], values: set) -> List[int]:
    """Retorna os índices da primeira ocorrência de cada valor no conjunto."""
    seen: Dict[int, bool] = {}
    result = []
    for i, v in enumerate(dice):
        if v in values and v not in seen:
            seen[v] = True
            result.append(i)
    return result


# ─── Estado do Jogo ───────────────────────────────────────────────────────────

class GameState:
    """
    Estado completo de uma partida de Farkle.

    Fases (phase):
      'roll'  → jogador/IA deve rolar
      'keep'  → aguardando seleção de dados a guardar (apenas jogador humano)
      'bust'  → Farkle! Turno terminou sem pontos
      'win'   → Jogo encerrado
    """

    def __init__(self):
        self.reset()

    def reset(self) -> None:
        self.scores: Dict[str, int] = {'player': 0, 'ai': 0}
        self.current_turn: str      = 'player'
        self.current_dice: List[int] = []
        self.kept_dice:    List[int] = []
        self.turn_score:   int       = 0
        self.remaining_dice: int     = 6
        self.phase:        str       = 'roll'
        self.message:      str       = 'Sua vez! Role os dados.'
        self.game_over:    bool      = False
        self.winner:       str | None = None
        # Estatísticas de debugging / exibição da IA
        self.last_ev_roll: float = 0.0
        self.last_ev_bank: float = 0.0

    def to_dict(self) -> Dict:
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