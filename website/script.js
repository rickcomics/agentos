// website/script.js
// API_URL и API_KEY задаются через data-атрибуты <body> (или значения по умолчанию для локальной разработки),
// чтобы ключ не лежал в коде репозитория.
const body = document.body;
const API_URL = (body && body.dataset.apiUrl) || "http://127.0.0.1:8000";
const API_KEY = (body && body.dataset.apiKey) || "";

const emailRe = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;

async function loadStatus() {
    const el = document.getElementById("system-status");
    if (!el) return;

    try {
        const res = await fetch(`${API_URL}/status/`, {
            headers: { "Authorization": `Bearer ${API_KEY}` }
        });
        if (!res.ok) throw new Error(`HTTP ${res.status}`);

        const data = await res.json();
        const agents = data.agents ? Object.keys(data.agents).length : 0;
        el.innerText = `Система: ${data.system}, агентов: ${agents}`;
    } catch (e) {
        el.innerText = "Система: недоступна";
    }
}

async function sendRequest() {
    const emailEl = document.getElementById("email");
    const messageEl = document.getElementById("message");
    const responseEl = document.getElementById("response");
    if (!emailEl || !messageEl || !responseEl) return;

    const email = emailEl.value.trim();
    const message = messageEl.value.trim();

    // Клиентская валидация — до запроса, чтобы не ловить 422 зря
    if (!emailRe.test(email)) {
        responseEl.innerText = "Укажите корректный email";
        return;
    }
    if (message.length < 1) {
        responseEl.innerText = "Сообщение не может быть пустым";
        return;
    }

    responseEl.innerText = "Отправляем...";

    try {
        const res = await fetch(`${API_URL}/data/submit`, {
            method: "POST",
            headers: {
                "Authorization": `Bearer ${API_KEY}`,
                "Content-Type": "application/json"
            },
            body: JSON.stringify({ email, message })
        });

        if (res.status === 201) {
            responseEl.innerText = "Заявка отправлена! Мы свяжемся с вами.";
            emailEl.value = "";
            messageEl.value = "";
        } else if (res.status === 429) {
            responseEl.innerText = "Слишком много запросов, попробуйте чуть позже";
        } else if (res.status === 422 || res.status === 400) {
            responseEl.innerText = "Проверьте правильность заполнения формы";
        } else {
            responseEl.innerText = "Не удалось отправить заявку, попробуйте позже";
        }
    } catch (e) {
        responseEl.innerText = "Сервер недоступен, попробуйте позже";
    }
}

document.addEventListener("DOMContentLoaded", () => {
    loadStatus();
    const btn = document.getElementById("send-btn");
    if (btn) btn.addEventListener("click", sendRequest);
});
