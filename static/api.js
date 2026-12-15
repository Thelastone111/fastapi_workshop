// Запросы к API
async function request(url, options = {}) {
    const response = await fetch(url, {
        ...options,
        headers: {
            "Content-Type": "application/json",
            ...(options.headers || {}),
        },
    });

    const data = await response.json().catch(() => ({}));

    if (!response.ok) {
        let message = "Ошибка запроса к серверу";
        if (typeof data.detail === "string") {
            message = data.detail;
        } else if (Array.isArray(data.detail) && data.detail.length > 0) {
            message = data.detail[0].msg || message;
        }
        const error = new Error(message);
        error.status = response.status;
        throw error;
    }

    return data;
}

function authHeaders(token) {
    return { Authorization: `Bearer ${token}` };
}

export async function registerUser(username, password) {
    return await request("/auth/register", {
        method: "POST",
        body: JSON.stringify({ username, password }),
    });
}

export async function loginUser(username, password) {
    return await request("/auth/login", {
        method: "POST",
        body: JSON.stringify({ username, password }),
    });
}

export async function createSession(token) {
    return await request("/chat/session", {
        method: "POST",
        headers: authHeaders(token),
    });
}

export async function getHistory(token, sessionId) {
    return await request(`/chat/history/${sessionId}`, {
        method: "GET",
        headers: authHeaders(token),
    });
}

export async function sendMessage(token, sessionId, text) {
    return await request("/chat/message", {
        method: "POST",
        headers: authHeaders(token),
        body: JSON.stringify({ session_id: sessionId, text }),
    });
}

export async function clearHistory(token, sessionId) {
    return await request(`/chat/history/${sessionId}`, {
        method: "DELETE",
        headers: authHeaders(token),
    });
}
