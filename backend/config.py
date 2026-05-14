# ─── Configurações Globais do Jogo Farkle (KCD) ──────────────────────────────

TARGET_SCORE        = 4000   # Pontuação necessária para vencer
INITIAL_DICE        = 6      # Dados por turno

# Parâmetros da IA Expectiminimax
EXPECTIMINIMAX_DEPTH     = 3    # Profundidade da árvore (MAX → CHANCE → MAX → ...)
MONTE_CARLO_SIMULATIONS  = 300  # Simulações por nó de chance (acurácia vs velocidade)

# Limiar de decisão: IA banca se EV de rolar não superar EV de bancar + margem
BANK_MARGIN = 50   # pts de vantagem mínima para a IA preferir rolar