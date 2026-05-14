/**
 * api.js
 * Comunicação com o backend Flask via fetch.
 */

const API_BASE = 'http://localhost:5000/api';

/**
 * Faz uma chamada HTTP à API Flask.
 * @param {string} endpoint  - Ex: '/state', '/roll'
 * @param {string} method    - 'GET' | 'POST'
 * @param {object|null} body - Payload JSON (para POST)
 * @returns {Promise<object>}
 */
export async function apiCall(endpoint, method = 'GET', body = null) {
    const options = {
        method,
        headers: { 'Content-Type': 'application/json' },
    };
    if (body) options.body = JSON.stringify(body);

    const res = await fetch(`${API_BASE}${endpoint}`, options);
    const data = await res.json();

    if (!res.ok) {
        throw new Error(data.error || `HTTP ${res.status}`);
    }
    return data;
}

/**
 * Busca as probabilidades de bust pré-computadas pelo backend.
 * @returns {Promise<Object.<string,number>>}  ex: {"1": 0.33, "2": 0.22, ...}
 */
export async function fetchBustProbs() {
    try {
        return await apiCall('/bust_probs');
    } catch {
        return {};
    }
}