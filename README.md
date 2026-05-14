# 🎲 Farkle KCD — Kingdom Come: Deliverance (IA com Expectiminimax + Monte Carlo)

## 🌟 Sobre o Projeto  
Este é um trabalho acadêmico desenvolvido em grupo para a disciplina de **Inteligência Artificial**. O objetivo foi implementar o jogo de dados **Farkle** (na versão utilizada no jogo *Kingdom Come: Deliverance*) com uma **IA adversária inteligente**, capaz de tomar decisões autônomas usando o algoritmo **Expectiminimax** combinado com **simulações de Monte Carlo**.

O projeto completo consiste em um **backend em Flask** que gerencia a lógica do jogo e a IA, e um **frontend em HTML/CSS/JS** com uma interface medieval imersiva.

👥 **Grupo:**  
- Guilherme Geisler  
- Joyce K  
- Vinicius M. Simplício  

---

## 🚀 Funcionalidades  

| **Funcionalidade**               | **Descrição**                                                                 |
|----------------------------------|-------------------------------------------------------------------------------|
| 🎲 Regras completas do Farkle    | Sequências (1‑6, 1‑5, 2‑6), trincas, quadras, quinas, sextetos, 1 e 5 avulsos |
| 🧠 IA Expectiminimax + Monte Carlo | Decide entre **bancar** ou **rolar** baseada em valor esperado               |
| 📊 Painel de decisão da IA       | Mostra o raciocínio, EV(rolar) e EV(bancar)                                  |
| 📜 Histórico de turnos da IA     | Registra cada rolagem e decisão                                              |
| 🎨 Interface medieval temática   | Dados com pips, placar com barras de progresso, efeitos visuais              |
| 🏆 Vitória aos 4000 pontos       | Jogo termina quando alguém atinge a meta                                     |
| 🔄 Hot dice                      | Se todos os 6 dados pontuam, o jogador/IA rola 6 dados novamente             |

---

## 🛠️ Tecnologias Utilizadas  

<div align="center">
  <img src="https://img.shields.io/badge/Python-3776AB?style=for-the-badge&logo=python&logoColor=white" alt="Python">
  <img src="https://img.shields.io/badge/Flask-000000?style=for-the-badge&logo=flask&logoColor=white" alt="Flask">
  <img src="https://img.shields.io/badge/HTML5-E34F26?style=for-the-badge&logo=html5&logoColor=white" alt="HTML5">
  <img src="https://img.shields.io/badge/CSS3-1572B6?style=for-the-badge&logo=css3&logoColor=white" alt="CSS3">
  <img src="https://img.shields.io/badge/JavaScript-F7DF1E?style=for-the-badge&logo=javascript&logoColor=black" alt="JavaScript">
</div>

- **Backend:** Python 3.13, Flask, Flask-CORS  
- **Frontend:** HTML5, CSS3 (flexbox/grid, responsivo), JavaScript (ES Modules)  
- **Algoritmos de IA:** Expectiminimax, Monte Carlo Tree Search (simulações), poda heurística  

---

## 📂 Estrutura do Projeto
```
farkle-kcd/
├── backend/
│ ├── app.py # Servidor Flask, rotas da API
│ ├── ai_expectiminimax.py # Implementação da IA (Expectiminimax + Monte Carlo)
│ ├── game_logic.py # Regras do Farkle e classe GameState
│ ├── config.py # Parâmetros do jogo (meta, profundidade, simulações)
│ └── utils.py # Rolagem de dados, clonagem de estado
├── frontend/
│ ├── index.html # Interface principal
│ ├── css/
│ │ └── style.css # Estilos medievais, dados, responsividade
│ └── js/
│ ├── app.js # Orquestração do frontend
│ ├── api.js # Chamadas à API Flask
│ ├── diceRenderer.js # Renderização visual dos dados (pips)
│ └── uiManager.js # Atualização dinâmica da UI
├── requirements.txt # Dependências: flask, flask-cors
└── run.py # Script que instala dependências e inicia o servidor
```

---

## 🧠 Abordagem da IA (Expectiminimax + Monte Carlo)

O Farkle é um jogo de **soma zero** com dois tipos de nós:

- **Nós MAX (decisão da IA):** escolhe entre **BANCAR** (valor certo) ou **ROLAR** (valor esperado).
- **Nós CHANCE (rolagem dos dados):** a sorte determina o resultado; o valor esperado é a média sobre todas as possibilidades.

Como o espaço de estados é enorme, implementamos:

1. **Expectiminimax** com profundidade limitada (`EXPECTIMINIMAX_DEPTH = 3`).
2. **Monte Carlo** para estimar o valor esperado em cada nó de chance (`MONTE_CARLO_SIMULATIONS = 300` simulações por rolagem).
3. **Heurística de avaliação** para nós folha: considera pontuação total da IA, vantagem/desvantagem sobre o jogador e incentivo à agressividade/conservadorismo.
4. **Margem de decisão** (`BANK_MARGIN = 50`): a IA só rola se EV(rolar) > EV(bancar) + 50, evitando oscilações.

**Estratégia esfomeada (greedy) na escolha dos dados:**  
Em cada rolagem, a IA guarda **todos os dados que pontuam** (não escolhe subconjuntos). Isso simplifica a árvore de decisão e mantém a jogabilidade aceitável.

---

## 🎮 Como Executar o Jogo

> **Atenção:** O projeto foi desenvolvido com viés **acadêmico/estudo** e roda apenas em **localhost**. Não há deploy em servidor remoto.

### Pré‑requisitos
- Python 3.8 ou superior instalado
- Navegador web moderno (Chrome, Firefox, Edge)

### Passo a passo

1. **Clone ou baixe o repositório** e acesse a pasta raiz (onde está `run.py`).

2. **Execute o script de inicialização**  
   ```bash
   python run.py
   ```
O script verifica se `flask` e `flask-cors` estão instalados; se não, instala automaticamente.

3. **Abra o frontend**  
   No seu navegador, acesse o arquivo `frontend/index.html` (pode usar caminho absoluto ou, se preferir, um servidor http simples).  
   Exemplo: `C:\projetos\farkle-kcd\frontend\index.html` ou arraste o arquivo para o navegador.

4. **Jogue**  
   - Clique em **🎲 Rolar** para começar o turno do jogador.
   - Após a rolagem, os dados que pontuam ficam destacados. Clique neles para selecionar (ficam verdes) e depois confirme com o mesmo botão (agora "Confirmar").
   - Você pode **Bancar** os pontos a qualquer momento (se houver pontos no turno).
   - Quando o jogador termina, a IA joga automaticamente (pode demorar alguns segundos – veja observação abaixo).

---

## ⚠️ Observação sobre desempenho da IA

A IA executa **centenas de simulações de Monte Carlo** a cada decisão. Com 300 simulações e profundidade 3, cada jogada da IA pode levar **entre 2 e 5 segundos** (dependendo do hardware). Isso é esperado para um algoritmo não otimizado rodando em Python puro.

**Por que isso acontece?**  
- A árvore de possibilidades do Farkle é muito ramificada.  
- Cada simulação de Monte Carlo precisa clonar o estado do jogo, rolar dados, calcular pontuação e percorrer nós recursivamente.  
- Optamos por manter a lógica didática e legível em vez de otimizações agressivas (como caching ou aproximações mais rápidas).

---

## 🔧 Possíveis Melhorias (Versão Futura)

Na próxima iteração, planejamos:

- ⚡ **Cache de resultados**: armazenar estados já avaliados (transposição) para evitar recomputação.  
- 📊 **Amostragem adaptativa**: reduzir o número de simulações quando a diferença entre EV(rolar) e EV(bancar) é muito grande.  
- 🧠 **Seleção inteligente de dados**: permitir que a IA escolha *quais* dados guardar (não apenas todos que pontuam) – isso exige um nó extra de decisão.  
- 🚀 **Otimizar clonagem de estado**: usar estruturas de dados mais leves (ex: tuplas em vez de listas, `__slots__` no GameState).  
- 📦 **Empacotamento com Electron**: transformar o jogo em um aplicativo desktop standalone.  
- 🌐 **Deploy online**: se o desempenho for otimizado, disponibilizar em um servidor gratuito (ex: Render, PythonAnywhere).  

---

## 🧑‍💻 Desenvolvedores  

| <img src="https://avatars.githubusercontent.com/u/53203780?s=100&v=4" width="80"><br>Guilherme Geisler | <img src="https://via.placeholder.com/80?text=JK" width="80"><br>Joyce K | <img src="https://avatars.githubusercontent.com/u/84933890?v=4&s=100" width="80"><br>Vinicius M. Simplício |
|:---:|:---:|:---:|
| [LinkedIn](https://www.linkedin.com/in/guilhermegeisler/) | - | [GitHub](https://github.com/ConquistadorDeJerusalem) |

---

## 📧 Contato

Se tiver alguma dúvida, sugestão ou quiser contribuir, entre em contato:

- **Guilherme Geisler** – [guilherme.sgeisler@gmail.com](mailto:guilherme.sgeisler@gmail.com)

---

## 📄 Licença

Este projeto é apenas para fins **educacionais e de estudo**, conforme os objetivos da disciplina de Inteligência Artificial.

---

Feito com ❤️ pelo grupo para demonstrar a aplicação de Expectiminimax e Monte Carlo em jogos de soma zero com componente aleatório.
