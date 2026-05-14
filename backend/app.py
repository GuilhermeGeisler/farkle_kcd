"""
app.py
──────
Servidor Flask que recebe as requisições do frontend e mantém o estado do jogo.
Rotas principais:
  /api/roll   → jogador rola os dados
  /api/keep   → jogador confirma os dados selecionados
  /api/bank   → jogador encerra turno e soma pontos
  /api/ai_turn → IA joga o turno inteiro de uma vez
  /api/new_game → reinicia a partida
"""

import logging
from flask import Flask, jsonify, request
from flask_cors import CORS

from config import TARGET_SCORE
from game_logic import FarkleRules, GameState
from ai_expectiminimax import ExpectiminimaxAI, BUST_PROB
from utils import roll_dice

# Configura o log para aparecer no terminal com nível INFO
logging.basicConfig(level=logging.INFO, format='[%(levelname)s] %(message)s')

app = Flask(__name__)
CORS(app)  # Permite que o frontend (em outro endereço) chame a API

# Estado global do jogo e instância da IA
game = GameState()
ai   = ExpectiminimaxAI()

# --- Helpers internos -------------------------------------------------

def _err(msg: str, code: int = 400):
    """Retorna uma mensagem de erro no formato JSON."""
    return jsonify({'error': msg}), code

def _reset_turn_state():
    """Zera as variáveis que guardam informações do turno atual.
       Usado quando o turno acaba (bust, bank, ou troca de jogador)."""
    game.current_dice    = []
    game.kept_dice       = []
    game.turn_score      = 0
    game.remaining_dice  = 6
    game.last_ev_roll    = 0.0
    game.last_ev_bank    = 0.0

# --- Rotas da API -----------------------------------------------------

@app.route('/api/state', methods=['GET'])
def get_state():
    """Devolve o estado atual do jogo em JSON para o frontend."""
    return jsonify(game.to_dict())

@app.route('/api/bust_probs', methods=['GET'])
def bust_probs():
    """Retorna as probabilidades de bust (Farkle) para cada quantidade de dados.
       Essas probabilidades são pré-computadas no módulo ai_expectiminimax."""
    return jsonify({str(k): round(v, 4) for k, v in BUST_PROB.items()})

@app.route('/api/roll', methods=['POST'])
def roll():
    """
    Ação de rolar os dados (jogador humano).
    - Se for a primeira rolagem do turno, usa game.remaining_dice (começa em 6).
    - Calcula a pontuação dos dados rolados.
    - Se score == 0 → bust (Farkle). O turno termina, mas só depois que o jogador
      clicar em "Encerrar Turno".
    - Caso contrário, vai para a fase 'keep', onde o jogador pode escolher quais
      dados guardar.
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
    Confirma os dados selecionados pelo jogador (após uma rolagem).
    Body da requisição: { "kept_indices": [0, 2, 4] }
    - Soma a pontuação dos dados selecionados ao turn_score.
    - Remove esses dados do current_dice.
    - Se sobrou dados, eles continuam na mesa para próxima rolagem.
    - Se não sobrou nenhum (todos guardados), ativa "hot dice" (remaining_dice = 6).
    """
    if game.game_over:
        return _err('Jogo encerrado.')
    if game.current_turn != 'player':
        return _err('Não é a vez do jogador.')
    if game.phase != 'keep':
        return _err('Fase inválida para confirmar dados.')

    data = request.get_json(force=True, silent=True) or {}
    kept_indices = data.get('kept_indices', [])

    if not kept_indices:
        return _err('Selecione pelo menos um dado antes de confirmar.')

    # Verifica se os índices existem
    max_idx = len(game.current_dice) - 1
    if any(i < 0 or i > max_idx for i in kept_indices):
        return _err('Índice de dado inválido.')

    # Valida que os dados selecionados realmente marcam pontos
    kept_values = [game.current_dice[i] for i in kept_indices]
    score, _ = FarkleRules.calculate_score(kept_values)
    if score == 0:
        return _err('Os dados selecionados não marcam pontos. Selecione dados válidos.')

    # Guarda os dados e atualiza pontuação do turno
    game.kept_dice  += kept_values
    game.turn_score += score

    # Remove os dados selecionados da mesa
    remaining = [v for i, v in enumerate(game.current_dice) if i not in kept_indices]
    game.current_dice = remaining

    if len(remaining) == 0:
        # Hot dice: todos os 6 dados foram guardados, então ganha o direito de rolar 6 dados novamente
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
    Jogador decide parar o turno e somar os pontos acumulados à pontuação permanente.
    - Só pode ser feito se turn_score > 0 e na fase 'roll' (não pode bancar enquanto
      ainda não rolou ou depois de um bust).
    - Se o jogador atingir ou ultrapassar TARGET_SCORE, o jogo acaba.
    - Caso contrário, passa a vez para a IA.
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
    Encerra o turno do jogador depois de um bust (Farkle).
    - Zera tudo e passa a vez para a IA.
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
    Executa o turno completo da IA.
    - A IA rola, guarda automaticamente todos os dados que pontuam (estratégia gulosa),
      e a cada rolagem decide se deve bancar ou continuar, usando o algoritmo Expectiminimax.
    - O loop continua até a IA decidir bancar, sofrer bust, ou vencer.
    - Retorna o estado final do jogo mais um log (ai_log) com todas as decisões tomadas,
      para exibir no frontend.
    """
    if game.game_over:
        return _err('Jogo encerrado.')
    if game.current_turn != 'ai':
        return _err('Não é vez da IA.')

    logs = []  # Armazena o histórico de cada rolagem/decisão

    while game.current_turn == 'ai' and not game.game_over:
        if game.phase != 'roll':
            break

        # 1. Rolar os dados atuais
        dice             = roll_dice(game.remaining_dice)
        score, used_idx  = FarkleRules.calculate_score(dice)

        # 2. Verifica se é bust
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

            # Passa a vez para o jogador
            game.current_turn = 'player'
            game.phase        = 'roll'
            _reset_turn_state()
            break

        # 3. Guarda TODOS os dados que pontuaram (a IA não seleciona subconjuntos)
        kept_values = [dice[i] for i in used_idx]
        game.kept_dice  += kept_values
        game.turn_score += score

        new_rem = game.remaining_dice - len(used_idx)
        if new_rem == 0:
            new_rem = 6   # Hot dice: todos os dados guardados, rola 6 novamente
        game.remaining_dice = new_rem
        game.current_dice   = []  # Os dados já foram guardados, não ficam na mesa

        # 4. Decisão: bancar ou continuar? Usa o Expectiminimax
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

        # 5. Executa a decisão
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
            # decision == 'roll' → continua o loop, ou seja, a IA vai rolar novamente
            game.phase = 'roll'

    return jsonify({'state': game.to_dict(), 'ai_log': logs})

@app.route('/api/new_game', methods=['POST'])
def new_game():
    """Reinicia toda a partida, criando um novo GameState do zero."""
    global game
    game = GameState()
    return jsonify({'message': 'Novo jogo iniciado.', 'state': game.to_dict()})

if __name__ == '__main__':
    import os
    port = int(os.environ.get('PORT', 5000))
    print(f'\n🎲 FARKLE KCD — Backend iniciado')
    print(f'   → http://localhost:{port}')
    print(f'   → Abra frontend/index.html no navegador\n')
    app.run(debug=True, port=port, use_reloader=False)