const loginForm = document.getElementById("login-form");
const registerForm = document.getElementById("register-form");
const authMessage = document.getElementById("auth-message");
const nextPage = new URLSearchParams(location.search).get("next") || "dashboard.html";

function switchTab(tabName) {
    document.querySelectorAll(".tab").forEach((tab) => {
        tab.classList.toggle("active", tab.dataset.tab === tabName);
    });
    loginForm.classList.toggle("hidden", tabName !== "login");
    registerForm.classList.toggle("hidden", tabName !== "register");
    document.getElementById("auth-title").textContent = tabName === "login" ? "Кирүү" : "Катталуу";
    authMessage.textContent = "";
}

function finishAuth(data) {
    saveAuth(data);
    location.href = nextPage;
}

document.querySelectorAll(".tab").forEach((tab) => {
    tab.addEventListener("click", () => switchTab(tab.dataset.tab));
});

loginForm.addEventListener("submit", async (event) => {
    event.preventDefault();
    try {
        const data = await api("/auth/login/", "POST", {
            email: document.getElementById("login-email").value.trim(),
            password: document.getElementById("login-password").value,
        });
        finishAuth(data);
    } catch (error) {
        showMessage(authMessage, error.message);
    }
});

registerForm.addEventListener("submit", async (event) => {
    event.preventDefault();
    try {
        const data = await api("/auth/register/", "POST", {
            full_name: document.getElementById("register-name").value.trim(),
            phone: document.getElementById("register-phone").value.trim() || null,
            email: document.getElementById("register-email").value.trim(),
            password: document.getElementById("register-password").value,
            role: registerForm.querySelector("input[name=role]:checked").value,
        });
        finishAuth(data);
    } catch (error) {
        showMessage(authMessage, error.message);
    }
});

if (getUser()) {
    location.href = "dashboard.html";
}
