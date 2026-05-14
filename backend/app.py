"""
app.py
──────
Servidor Flask — API REST do jogo Farkle (KCD).

Rotas:
  GET  /api/state          → estado atual do jogo
  POST /api/roll           → jogador rola os dados
  POST /api/keep           → jogador confirma dados selecionados
  POST /api/bank           → jogador banca os pontos
  POST /api/end_turn       → encerra turno do jogador (após bust)
  POST /api/ai_turn        → executa o turno completo da IA
  POST /api/new_game       → reinicia o jogo

Execução:
  python app.py
  → http://localhost:5000
  Abra frontend/index.html no navegador.
"""

import logging
from flask import Flask, jsonify, request
from flask_cors import CORS

from config import TARGET_SCORE
from game_logic import FarkleRules, GameState
from ai_expectiminimax import ExpectiminimaxAI, BUST_PROB
from utils import roll_dice

# ─── Setup ────────────────────────────────────────────────────────────────────

logging.basicConfig(
    level=logging.INFO,
    format='[%(levelname)s] %(message)s',
)

app = Flask(__name__)
CORS(app)

game = GameState()
ai   = ExpectiminimaxAI()

# ─── Helpers ──────────────────────────────────────────────────────────────────

def _err(msg: str, code: int = 400):
    return jsonify({'error': msg}), code


def _reset_turn_state():
    """Reseta os campos de turno para iniciar um novo turno."""
    game.current_dice    = []
    game.kept_dice       = []
    game.turn_score      = 0
    game.remaining_dice  = 6
    game.last_ev_roll    = 0.0
    game.last_ev_bank    = 0.0


# ─── Rotas da API ─────────────────────────────────────────────────────────────

@app.route('/api/state', methods=['GET'])
def get_state():
    """Retorna o estado atual do jogo."""
    return jsonify(game.to_dict())


@app.route('/api/bust_probs', methods=['GET'])
def bust_probs():
    """Expõe as probabilidades de bust pré-computadas para o frontend."""
    return jsonify({str(k): round(v, 4) for k, v in BUST_PROB.items()})


@app.route('/api/roll', methods=['POST'])
def roll():
    """
    Jogador rola os dados.
    Fase atual deve ser 'roll'. Detecta bust ou passa para fase 'keep'.
    """
    if game.game_over:
        return _err('Jogo encerrado.')
    if game.current_turn != 'player':
        return _err('Não é a vez do jogador.')
    if game.phase not in ('roll', 'keep'):
        return _err(f'Fase inválida para rolar: {game.phase}')

    dice  = roll_dice(game.remaining_dice)
    score, scoring_idx = FarkleRules.calculate_score(dice)

    game.current_dice = dice

    if score == 0:
        game.phase   = 'bust'
        game.message = '💀 FARKLE! Você perdeu todos os pontos do turno.'
    else:
        game.phase   = 'keep'
        game.message = (
            f'Rolagem! {score} pts potenciais disponíveis. '
            f'Selecione os dados a guardar e clique em Confirmar, '
            f'ou role novamente se não quiser guardar nenhum.'
        )
    return jsonify(game.to_dict())


@app.route('/api/keep', methods=['POST'])
def keep():
    """
    Jogador confirma os dados selecionados para guardar.
    Body: { "kept_indices": [0, 2, 4] }
    """
    if game.game_over:
        return _err('Jogo encerrado.')
    if game.current_turn != 'player':
        return _err('Não é a vez do jogador.')
    if game.phase != 'keep':
        return _err('Fase inválida para confirmar dados.')

    data = request.get_json(force=True, silent=True) or {}
    kept_indices: list = data.get('kept_indices', [])

    if not kept_indices:
        return _err('Selecione pelo menos um dado antes de confirmar.')

    # Valida índices
    max_idx = len(game.current_dice) - 1
    if any(i < 0 or i > max_idx for i in kept_indices):
        return _err('Índice de dado inválido.')

    # Valida que os dados selecionados pontuam
    kept_values = [game.current_dice[i] for i in kept_indices]
    score, _    = FarkleRules.calculate_score(kept_values)
    if score == 0:
        return _err('Os dados selecionados não marcam pontos. Selecione dados válidos.')

    # Aplica keep
    game.kept_dice  += kept_values
    game.turn_score += score

    remaining = [v for i, v in enumerate(game.current_dice) if i not in kept_indices]
    game.current_dice = remaining

    if len(remaining) == 0:
        game.remaining_dice = 6
        game.phase   = 'roll'
        game.message = f'🔥 HOT DICE! {game.turn_score} pts acumulados. Role todos os 6 dados novamente!'
    else:
        game.remaining_dice = len(remaining)
        game.phase   = 'roll'
        game.message = f'{game.turn_score} pts acumulados. Role os {game.remaining_dice} dados restantes ou banque.'

    return jsonify(game.to_dict())


@app.route('/api/bank', methods=['POST'])
def bank():
    """
    Jogador banca os pontos acumulados no turno.
    Só permitido se turn_score > 0 e fase == 'roll'.
    """
    if game.game_over:
        return _err('Jogo encerrado.')
    if game.current_turn != 'player':
        return _err('Não é a vez do jogador.')
    if game.turn_score == 0:
        return _err('Não há pontos para bancar. Role os dados primeiro.')
    if game.phase not in ('roll',):
        return _err(f'Não é possível bancar na fase: {game.phase}')

    game.scores['player'] += game.turn_score

    if game.scores['player'] >= TARGET_SCORE:
        game.game_over = True
        game.winner    = 'player'
        game.phase     = 'win'
        game.message   = f'🎉 PARABÉNS! Você venceu com {game.scores["player"]} pontos!'
    else:
        game.current_turn = 'ai'
        game.phase        = 'roll'
        game.message      = f'Você bancou {game.turn_score} pts. Vez da IA...'

    _reset_turn_state()
    return jsonify(game.to_dict())


@app.route('/api/end_turn', methods=['POST'])
def end_turn():
    """
    Encerra o turno do jogador após um bust.
    Passa a vez para a IA.
    """
    if game.phase != 'bust':
        return _err('Não há bust pendente para encerrar.')

    game.current_turn = 'ai'
    game.phase        = 'roll'
    game.message      = 'Vez da IA...'
    _reset_turn_state()
    return jsonify(game.to_dict())


@app.route('/api/ai_turn', methods=['POST'])
def ai_turn():
    """
    Executa o turno completo da IA de forma síncrona.

    A IA continua rolando até decidir bancar ou sofrer bust.
    Retorna o estado final + log detalhado de cada rolagem/decisão.
    """
    if game.game_over:
        return _err('Jogo encerrado.')
    if game.current_turn != 'ai':
        return _err('Não é vez da IA.')

    logs = []

    while game.current_turn == 'ai' and not game.game_over:

        if game.phase != 'roll':
            break

        # ── 1. Rolar ────────────────────────────────────────────────────────
        dice             = roll_dice(game.remaining_dice)
        score, used_idx  = FarkleRules.calculate_score(dice)

        # ── 2. Bust ─────────────────────────────────────────────────────────
        if score == 0:
            logs.append({
                'dice':    dice,
                'score':   0,
                'bust':    True,
                'reason':  '💀 Farkle! Nenhum dado pontuou.',
            })
            game.phase   = 'bust'
            game.message = '🤖 IA sofreu Farkle! Perdeu todos os pontos do turno.'
            game.current_dice = dice

            # Transfere turno para o jogador
            game.current_turn = 'player'
            game.phase        = 'roll'
            _reset_turn_state()
            break

        # ── 3. Guardar dados que pontuaram ──────────────────────────────────
        kept_values = [dice[i] for i in used_idx]
        game.kept_dice  += kept_values
        game.turn_score += score

        new_rem = game.remaining_dice - len(used_idx)
        if new_rem == 0:
            new_rem = 6   # Hot dice!
        game.remaining_dice = new_rem
        game.current_dice   = []

        # ── 4. Decisão Expectiminimax ────────────────────────────────────────
        decision, reason = ai.decide(game)

        logs.append({
            'dice':       dice,
            'kept':       kept_values,
            'score':      score,
            'turn_score': game.turn_score,
            'decision':   decision,
            'reason':     reason,
            'ev_roll':    round(game.last_ev_roll, 1),
            'ev_bank':    round(game.last_ev_bank, 1),
            'bust':       False,
        })

        # ── 5. Executar decisão ──────────────────────────────────────────────
        if decision == 'bank':
            game.scores['ai'] += game.turn_score

            if game.scores['ai'] >= TARGET_SCORE:
                game.game_over = True
                game.winner    = 'ai'
                game.phase     = 'win'
                game.message   = f'🤖 IA venceu com {game.scores["ai"]} pontos!'
            else:
                game.current_turn = 'player'
                game.phase        = 'roll'
                game.message      = f'IA bancou {game.turn_score} pts. Sua vez!'

            _reset_turn_state()
            break

        else:
            # Continua rolando
            game.phase = 'roll'

    return jsonify({'state': game.to_dict(), 'ai_log': logs})


@app.route('/api/new_game', methods=['POST'])
def new_game():
    """Reinicia o jogo do zero."""
    global game
    game = GameState()
    return jsonify({'message': 'Novo jogo iniciado.', 'state': game.to_dict()})


# ─── Entry Point ──────────────────────────────────────────────────────────────

if __name__ == '__main__':
    import os
    port = int(os.environ.get('PORT', 5000))
    print(f'\n🎲 FARKLE KCD — Backend iniciado')
    print(f'   → http://localhost:{port}')
    print(f'   → Abra frontend/index.html no navegador\n')
    app.run(debug=True, port=port, use_reloader=False)