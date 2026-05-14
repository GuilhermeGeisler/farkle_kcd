/**
 * diceRenderer.js
 * Renderiza dados visualmente usando grade de 3×3 pips (pontos).
 */

/** Layout de pips para cada face (1–6): posições ativas numa grade 3×3 */
export const PIP_LAYOUT = {
    1: [4],
    2: [0, 8],
    3: [0, 4, 8],
    4: [0, 2, 6, 8],
    5: [0, 2, 4, 6, 8],
    6: [0, 2, 3, 5, 6, 8],
};

/**
 * Gera o HTML de um dado com pips SVG-like via divs.
 *
 * @param {number}      value       - Valor da face (1–6)
 * @param {number}      idx         - Índice do dado (para identificação)
 * @param {object}      opts
 * @param {boolean}     opts.kept       - Dado já guardado no turno
 * @param {boolean}     opts.selected   - Dado selecionado pelo jogador
 * @param {boolean}     opts.scoring    - Dado que pontua na rolagem atual
 * @param {boolean}     opts.nonScoring - Dado que NÃO pontua
 * @param {string|null} opts.onClick    - Código onclick (string)
 * @returns {string} HTML do dado
 */
export function renderDie(value, idx, opts = {}) {
    const { kept = false, selected = false, scoring = false, nonScoring = false, onClick = null } = opts;

    const layout = PIP_LAYOUT[value] || [];
    const pips = Array.from({ length: 9 }, (_, i) =>
        `<div class="pip ${layout.includes(i) ? 'pip-on' : 'pip-off'}"></div>`
    ).join('');

    let cls = 'die';
    if (kept)       cls += ' die-kept';
    if (selected)   cls += ' die-selected';
    if (scoring)    cls += ' die-scoring';
    if (nonScoring) cls += ' die-nonscore';

    const onclickAttr = onClick ? ` onclick="${onClick}"` : '';
    const title = `Dado ${idx + 1}: face ${value}`;

    return `<div class="${cls}" data-idx="${idx}" title="${title}"${onclickAttr} role="button" aria-label="${title}">
        <div class="pip-grid">${pips}</div>
    </div>`;
}

/**
 * Renderiza um dado compacto (numérico) para logs.
 * @param {number} value
 * @returns {string}
 */
export function renderMiniDie(value) {
    return `<span class="mini-die">${value}</span>`;
}