#!/usr/bin/env python3
"""
run.py
──────
Script de inicialização do Farkle KCD.
Instala dependências (se necessário) e inicia o servidor Flask.

Uso:
    python run.py
    Depois abra:  frontend/index.html  no seu navegador.
"""

import subprocess
import sys
import os

def install_requirements():
    """Tenta importar Flask e Flask-CORS. Se falhar, instala via pip."""
    req_path = os.path.join(os.path.dirname(__file__), 'requirements.txt')
    try:
        import flask
        import flask_cors
        print('✅ Dependências já instaladas.')
    except ImportError:
        print('📦 Instalando dependências...')
        # Roda pip install -r requirements.txt, sem mostrar saída no terminal
        subprocess.check_call(
            [sys.executable, '-m', 'pip', 'install', '-r', req_path],
            stdout=subprocess.DEVNULL,
        )
        print('✅ Instalação concluída.')

def run_server():
    """Muda para o diretório backend/ e executa app.py."""
    backend_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'backend')
    os.chdir(backend_dir)

    print('\n🎲 FARKLE KCD — Kingdom Come: Deliverance')
    print('━' * 45)
    print('🚀 Servidor: http://localhost:5000')
    print('👉 Abra:     frontend/index.html no navegador')
    print('⏹  Parar:    Ctrl+C')
    print('━' * 45 + '\n')

    subprocess.call([sys.executable, 'app.py'])

if __name__ == '__main__':
    install_requirements()
    run_server()