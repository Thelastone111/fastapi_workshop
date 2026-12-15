import {
    registerUser,
    loginUser,
    createSession,
    getHistory,
    sendMessage,
    clearHistory,
} from "./api.js";

const authScreen = document.getElementById("auth-screen");
const chatScreen = document.getElementById("chat-screen");
const authForm = document.getElementById("auth-form");
const usernameInput = document.getElementById("auth-username");
const passwordInput = document.getElementById("auth-password");
const authError = document.getElementById("auth-error");
const registerButton = document.getElementById("register-btn");
const logoutButton = document.getElementById("logout-btn");

const chatMessages = document.getElementById("chat-messages");
const chatError = document.getElementById("chat-error");
const userInput = document.getElementById("user-input");
const sendButton = document.getElementById("send-button");
const typingIndicator = document.getElementById("typing-indicator");
const clearChatButton = document.getElementById("clear-chat");

const TOKEN_KEY = "game_support_token";
const SESSION_KEY = "game_support_session";

let isTyping = false;
let token = null;
let sessionId = null;

const delay = (ms) => new Promise((resolve) => setTimeout(resolve, ms));

// Отрисовка сообщения
function addMessage(text, isUser) {
    const messageElement = document.createElement("div");
    messageElement.className = `message ${isUser ? "user-message" : "bot-message"}`;

    const avatar = document.createElement("span");
    avatar.className = "message-avatar";
    avatar.textContent = isUser ? "👤" : "🤖";

    const textElement = document.createElement("div");
    textElement.className = "message-text";
    textElement.textContent = text;

    messageElement.appendChild(avatar);
    messageElement.appendChild(textElement);
    chatMessages.appendChild(messageElement);
    chatMessages.scrollTop = chatMessages.scrollHeight;
}

function renderMessages(messages) {
    chatMessages.innerHTML = "";
    messages.forEach((msg) => addMessage(msg.text, msg.sender === "user"));
}

function setTyping(isActive) {
    isTyping = isActive;
    typingIndicator.classList.toggle("active", isActive);
    userInput.disabled = isActive;
    sendButton.disabled = isActive;
    if (isActive) {
        chatMessages.scrollTop = chatMessages.scrollHeight;
    } else {
        userInput.focus();
    }
}

function showAuthError(message) {
    authError.textContent = message;
}

function hideAuthError() {
    authError.textContent = "";
}

function showChatError(message) {
    chatError.textContent = message;
}

function hideChatError() {
    chatError.textContent = "";
}

function showAuthScreen() {
    chatScreen.classList.add("hidden");
    authScreen.classList.remove("hidden");
    usernameInput.focus();
}

function showChatScreen() {
    authScreen.classList.add("hidden");
    chatScreen.classList.remove("hidden");
    userInput.focus();
}

// Получение или создание сессии
async function ensureSession() {
    const saved = Number(localStorage.getItem(SESSION_KEY));
    if (saved) {
        try {
            await getHistory(token, saved);
            sessionId = saved;
            return;
        } catch {
            localStorage.removeItem(SESSION_KEY);
        }
    }

    const session = await createSession(token);
    sessionId = session.id;
    localStorage.setItem(SESSION_KEY, sessionId);
}

async function openChat() {
    await ensureSession();
    const history = await getHistory(token, sessionId);
    renderMessages(history);
    showChatScreen();
}

// Вход и регистрация
async function handleAuth(isRegister) {
    hideAuthError();
    const username = usernameInput.value.trim();
    const password = passwordInput.value.trim();

    if (username.length < 3) {
        showAuthError("Логин должен содержать минимум 3 символа");
        return;
    }
    if (password.length < 4) {
        showAuthError("Пароль должен содержать минимум 4 символа");
        return;
    }

    try {
        if (isRegister) {
            await registerUser(username, password);
        }
        const data = await loginUser(username, password);
        token = data.access_token;
        localStorage.setItem(TOKEN_KEY, token);
        passwordInput.value = "";
        await openChat();
    } catch (error) {
        showAuthError(error.message);
    }
}

// Отправка сообщения
async function handleSendMessage() {
    if (isTyping) {
        return;
    }

    hideChatError();
    const text = userInput.value.trim();
    if (!text) {
        showChatError("Сообщение не может быть пустым");
        return;
    }

    addMessage(text, true);
    userInput.value = "";
    setTyping(true);

    try {
        const [response] = await Promise.all([
            sendMessage(token, sessionId, text),
            delay(900),
        ]);
        addMessage(response.bot_message.text, false);
    } catch {
        showChatError("Ошибка соединения с сервером. Попробуйте ещё раз.");
    } finally {
        setTyping(false);
    }
}

// Очистка истории
async function handleClearHistory() {
    if (isTyping) {
        return;
    }

    hideChatError();
    try {
        await clearHistory(token, sessionId);
        const session = await createSession(token);
        sessionId = session.id;
        localStorage.setItem(SESSION_KEY, sessionId);
        const history = await getHistory(token, sessionId);
        renderMessages(history);
    } catch {
        showChatError("Не удалось очистить историю. Попробуйте ещё раз.");
    }
}

// Выход
function handleLogout() {
    token = null;
    sessionId = null;
    localStorage.removeItem(TOKEN_KEY);
    localStorage.removeItem(SESSION_KEY);
    chatMessages.innerHTML = "";
    hideChatError();
    hideAuthError();
    showAuthScreen();
}

// Восстановление авторизации
async function restoreSession() {
    const savedToken = localStorage.getItem(TOKEN_KEY);
    if (!savedToken) {
        showAuthScreen();
        return;
    }

    token = savedToken;
    try {
        await openChat();
    } catch (error) {
        token = null;
        localStorage.removeItem(TOKEN_KEY);
        showAuthScreen();
        if (error.status === 401) {
            showAuthError("Сессия истекла, войдите снова");
        }
    }
}

authForm.addEventListener("submit", (event) => {
    event.preventDefault();
    handleAuth(false);
});

registerButton.addEventListener("click", () => {
    handleAuth(true);
});

sendButton.addEventListener("click", handleSendMessage);

userInput.addEventListener("keydown", (event) => {
    if (event.key === "Enter") {
        event.preventDefault();
        handleSendMessage();
    }
});

clearChatButton.addEventListener("click", handleClearHistory);
logoutButton.addEventListener("click", handleLogout);

restoreSession();
