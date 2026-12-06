const API_URL = location.port === "8000" ? "" : "http://127.0.0.1:8000";

const STATUS_LABELS = {
    pending: "Күтүүдө",
    confirmed: "Ырасталды",
    rejected: "Четке кагылды",
    cancelled: "Жокко чыгарылды",
    completed: "Аяктады",
};

const ROLE_LABELS = {
    customer: "Кардар",
    owner: "Ресторандын ээси",
    admin: "Администратор",
};

const ERROR_TEXT = {
    "Incorrect email or password": "Email же сырсөз туура эмес",
    "Email already registered": "Бул email менен мурун катталышкан",
    "Access denied": "Бул аракетке укугуңуз жок",
    "Table is already booked for this time": "Бул убакытка стол бош эмес, башка убакытты тандаңыз",
    "Restaurant is closed at this time": "Ресторан бул убакта иштебейт",
    "Booking time must be in the future": "Өтүп кеткен убакытты тандоого болбойт",
    "Booking has already started": "Брондун убактысы башталып калган",
    "Enter total amount to complete booking": "Аяктоо үчүн эсептин суммасын жазыңыз",
    "You can review only visited restaurants": "Пикирди ресторанга барып келгенден кийин гана калтырса болот",
    "Restaurant has bookings": "Бул ресторанда брондор бар, аны өчүрүүгө болбойт",
    "User has restaurants or bookings": "Бул колдонуучунун ресторандары же брондору бар",
    "Table has bookings, make it unavailable": "Бул столго брондор бар. Өчүрбөй, бош эмес деп белгилеңиз",
};

function getToken() {
    return localStorage.getItem("token");
}

function getUser() {
    return JSON.parse(localStorage.getItem("user") || "null");
}

function saveAuth(data) {
    localStorage.setItem("token", data.access_token);
    localStorage.setItem("user", JSON.stringify(data.user));
}

function logout() {
    localStorage.removeItem("token");
    localStorage.removeItem("user");
    location.href = "index.html";
}

async function api(path, method = "GET", body = null) {
    const headers = { "Content-Type": "application/json" };
    const token = getToken();
    if (token) {
        headers.Authorization = `Bearer ${token}`;
    }

    const response = await fetch(API_URL + path, {
        method,
        headers,
        body: body ? JSON.stringify(body) : null,
    });

    if (response.status === 401 && token) {
        logout();
        return null;
    }

    const data = await response.json().catch(() => null);

    if (!response.ok) {
        const detail = data && data.detail;
        const text = Array.isArray(detail) ? detail[0].msg : detail;
        throw new Error(ERROR_TEXT[text] || text || "Ката кетти, кайра аракет кылыңыз");
    }
    return data;
}

function esc(value) {
    const div = document.createElement("div");
    div.textContent = value ?? "";
    return div.innerHTML;
}

function money(value) {
    return `${Number(value || 0).toLocaleString("ru-RU")} сом`;
}

function shortTime(value) {
    return value ? value.slice(0, 5) : "";
}

const MONTHS = [
    "январь", "февраль", "март", "апрель", "май", "июнь",
    "июль", "август", "сентябрь", "октябрь", "ноябрь", "декабрь",
];

function formatDateTime(value) {
    const date = new Date(value);
    const hours = String(date.getHours()).padStart(2, "0");
    const minutes = String(date.getMinutes()).padStart(2, "0");
    return `${date.getDate()}-${MONTHS[date.getMonth()]}, ${hours}:${minutes}`;
}

function toDateInput(date) {
    const month = String(date.getMonth() + 1).padStart(2, "0");
    const day = String(date.getDate()).padStart(2, "0");
    return `${date.getFullYear()}-${month}-${day}`;
}

function showMessage(element, text, type = "error") {
    element.textContent = text;
    element.className = `message ${type}`;
}

function coverHtml(restaurant) {
    if (restaurant.image_url) {
        return `<img src="${esc(restaurant.image_url)}" alt="${esc(restaurant.name)}">`;
    }
    return `<div class="cover-letter">${esc(restaurant.name.charAt(0))}</div>`;
}

function renderNav() {
    const nav = document.getElementById("nav");
    const user = getUser();

    if (user) {
        nav.innerHTML = `
            <a href="index.html">Ресторандар</a>
            <a href="dashboard.html">Кабинет</a>
            <button class="btn-link" id="logout-button">Чыгуу</button>
        `;
        document.getElementById("logout-button").addEventListener("click", logout);
    } else {
        nav.innerHTML = `
            <a href="index.html">Ресторандар</a>
            <a href="auth.html">Кирүү</a>
        `;
    }
}

document.addEventListener("DOMContentLoaded", renderNav);
