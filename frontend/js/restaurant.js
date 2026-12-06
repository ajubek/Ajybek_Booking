const restaurantId = new URLSearchParams(location.search).get("id");

const dateInput = document.getElementById("booking-date");
const guestsSelect = document.getElementById("booking-guests");
const slotsBox = document.getElementById("slots");
const tablesStep = document.getElementById("tables-step");
const tablesBox = document.getElementById("tables");
const prepaymentBox = document.getElementById("prepayment");
const bookingButton = document.getElementById("booking-button");
const bookingMessage = document.getElementById("booking-message");

let restaurant = null;
let selectedStart = null;
let selectedTable = null;

function pad(number) {
    return String(number).padStart(2, "0");
}

function toMinutes(time) {
    const [hours, minutes] = time.split(":").map(Number);
    return hours * 60 + minutes;
}

function localIso(date) {
    return `${toDateInput(date)}T${pad(date.getHours())}:${pad(date.getMinutes())}:00`;
}

async function loadRestaurant() {
    if (!restaurantId) {
        location.href = "index.html";
        return;
    }

    try {
        restaurant = await api(`/restaurants/${restaurantId}/`);
    } catch (error) {
        document.getElementById("restaurant-name").textContent = "Ресторан табылган жок";
        return;
    }

    document.title = `${restaurant.name} — AJYBEK Booking`;
    document.getElementById("restaurant-name").textContent = restaurant.name;
    document.getElementById("restaurant-description").textContent = restaurant.description || "";
    document.getElementById("restaurant-cover").innerHTML = coverHtml(restaurant);
    document.getElementById("restaurant-facts").innerHTML = `
        <dt>Дареги</dt><dd>${esc(restaurant.address)}, ${esc(restaurant.city)}</dd>
        <dt>Иштейт</dt><dd>${shortTime(restaurant.open_time)}–${shortTime(restaurant.close_time)}</dd>
        <dt>Телефон</dt><dd><a href="tel:${esc(restaurant.phone)}">${esc(restaurant.phone)}</a></dd>
        ${restaurant.average_check ? `<dt>Орточо чек</dt><dd>${money(restaurant.average_check)}</dd>` : ""}
    `;

    renderMap();
    renderSlots();
    updatePrepayment();
    loadMenu();
    loadReviews();
}

function renderMap() {
    const mapBlock = document.getElementById("map-block");
    if (restaurant.latitude == null || restaurant.longitude == null) {
        mapBlock.classList.add("hidden");
        return;
    }

    const lat = restaurant.latitude;
    const lng = restaurant.longitude;
    const bbox = `${lng - 0.01},${lat - 0.006},${lng + 0.01},${lat + 0.006}`;
    document.getElementById("map").innerHTML = `
        <iframe class="map" loading="lazy" title="Карта"
            src="https://www.openstreetmap.org/export/embed.html?bbox=${bbox}&layer=mapnik&marker=${lat},${lng}"></iframe>
    `;
}

async function loadMenu() {
    const menuBox = document.getElementById("menu");
    const categories = await api(`/menu_categories/?restaurant_id=${restaurantId}`);

    if (!categories.length) {
        menuBox.innerHTML = `<p class="empty">Меню азырынча кошула элек.</p>`;
        return;
    }

    menuBox.innerHTML = categories.map((category) => `
        <div class="menu-category">
            <h3>${esc(category.name)}</h3>
            ${category.items.map((item) => `
                <div class="menu-item ${item.is_available ? "" : "unavailable"}">
                    <div>
                        <strong>${esc(item.name)}</strong>
                        ${item.description ? `<p>${esc(item.description)}</p>` : ""}
                    </div>
                    <span class="price">${item.is_available ? money(item.price) : "Азыр жок"}</span>
                </div>
            `).join("")}
        </div>
    `).join("");
}

async function loadReviews() {
    const reviewsBox = document.getElementById("reviews");
    const reviews = await api(`/reviews/?restaurant_id=${restaurantId}`);
    const user = getUser();

    if (user && user.role === "customer") {
        document.getElementById("review-form").classList.remove("hidden");
    }

    if (!reviews.length) {
        reviewsBox.innerHTML = `<p class="empty">Пикир азырынча жок. Ресторанга барып келгенден кийин биринчи болуп жазыңыз.</p>`;
        return;
    }

    const average = reviews.reduce((sum, review) => sum + review.rating, 0) / reviews.length;
    reviewsBox.innerHTML = `
        <p style="margin-top: 16px">Орточо баа <span class="gold">${average.toFixed(1)}</span>, ${reviews.length} пикир</p>
        ${reviews.map((review) => `
            <div class="review">
                <strong>${esc(review.customer_name)}</strong>
                <span class="stars">${"★".repeat(review.rating)}</span>
                ${review.comment ? `<p>${esc(review.comment)}</p>` : ""}
            </div>
        `).join("")}
    `;
}

function renderSlots() {
    selectedStart = null;
    selectedTable = null;
    tablesStep.classList.add("hidden");
    updateButton();

    const open = toMinutes(restaurant.open_time);
    let close = toMinutes(restaurant.close_time);
    if (close <= open) {
        close += 24 * 60;
    }

    const now = new Date();
    const slots = [];
    for (let minutes = open; minutes <= close - 120; minutes += 30) {
        const date = new Date(`${dateInput.value}T00:00:00`);
        date.setMinutes(minutes);
        if (date > now) {
            slots.push(date);
        }
    }

    if (!slots.length) {
        slotsBox.innerHTML = `<p class="hint" style="grid-column: 1 / -1">Бул күнгө бош убакыт калган жок. Башка күндү тандаңыз.</p>`;
        return;
    }

    slotsBox.innerHTML = slots.map((date) => `
        <button type="button" class="slot" data-start="${localIso(date)}">${pad(date.getHours())}:${pad(date.getMinutes())}</button>
    `).join("");
}

async function loadTables() {
    selectedTable = null;
    updateButton();

    const params = new URLSearchParams({
        restaurant_id: restaurantId,
        start_at: selectedStart,
        guests_count: guestsSelect.value,
    });
    const tables = await api(`/tables/?${params}`);
    tablesStep.classList.remove("hidden");

    if (!tables.length) {
        tablesBox.innerHTML = `<p class="hint" style="grid-column: 1 / -1">Бул убакытка бош стол жок. Башка убакытты тандаңыз.</p>`;
        return;
    }

    tablesBox.innerHTML = tables.map((table) => `
        <button type="button" class="table-option" data-id="${table.id}">
            Стол №${table.number}
            <small>${table.capacity} орундуу</small>
        </button>
    `).join("");

    selectTable(tablesBox.querySelector(".table-option"));
}

function selectTable(button) {
    tablesBox.querySelectorAll(".table-option").forEach((item) => item.classList.remove("active"));
    button.classList.add("active");
    selectedTable = Number(button.dataset.id);
    updateButton();
}

function updatePrepayment() {
    if (!restaurant.requires_prepayment || !restaurant.average_check) {
        prepaymentBox.classList.add("hidden");
        return;
    }

    const amount = Math.round(restaurant.average_check * Number(guestsSelect.value) * 0.1);
    prepaymentBox.innerHTML = `Бул ресторан алдын ала төлөм сурайт: <b>${money(amount)}</b>. Ресторан сиз менен байланышып, кантип төлөөнү айтат.`;
    prepaymentBox.classList.remove("hidden");
}

function updateButton() {
    bookingButton.disabled = !(selectedStart && selectedTable);
}

async function createBooking() {
    const user = getUser();
    if (!user) {
        location.href = `auth.html?next=${encodeURIComponent(`restaurant.html?id=${restaurantId}`)}`;
        return;
    }
    if (user.role !== "customer") {
        showMessage(bookingMessage, "Стол брондоо үчүн кардар аккаунту менен кириңиз.");
        return;
    }

    bookingButton.disabled = true;
    try {
        await api("/bookings/", "POST", {
            table_id: selectedTable,
            start_at: selectedStart,
            guests_count: Number(guestsSelect.value),
            comment: document.getElementById("booking-comment").value.trim() || null,
        });
        bookingMessage.innerHTML = `Брондолду. Статусун <a href="dashboard.html">кабинеттен</a> көрө аласыз.`;
        bookingMessage.className = "message success";
        document.getElementById("booking-comment").value = "";
        renderSlots();
    } catch (error) {
        showMessage(bookingMessage, error.message);
        updateButton();
    }
}

document.getElementById("review-form").addEventListener("submit", async (event) => {
    event.preventDefault();
    const message = document.getElementById("review-message");

    try {
        await api("/reviews/", "POST", {
            restaurant_id: Number(restaurantId),
            rating: Number(document.getElementById("review-rating").value),
            comment: document.getElementById("review-comment").value.trim() || null,
        });
        document.getElementById("review-comment").value = "";
        showMessage(message, "Пикириңиз кошулду.", "success");
        loadReviews();
    } catch (error) {
        showMessage(message, error.message);
    }
});

slotsBox.addEventListener("click", (event) => {
    const slot = event.target.closest(".slot");
    if (!slot) return;

    slotsBox.querySelectorAll(".slot").forEach((item) => item.classList.remove("active"));
    slot.classList.add("active");
    selectedStart = slot.dataset.start;
    bookingMessage.textContent = "";
    loadTables();
});

tablesBox.addEventListener("click", (event) => {
    const button = event.target.closest(".table-option");
    if (button) selectTable(button);
});

dateInput.addEventListener("change", renderSlots);

guestsSelect.addEventListener("change", () => {
    updatePrepayment();
    if (selectedStart) loadTables();
});

bookingButton.addEventListener("click", createBooking);

for (let count = 1; count <= 12; count++) {
    guestsSelect.innerHTML += `<option value="${count}" ${count === 2 ? "selected" : ""}>${count}</option>`;
}

dateInput.value = toDateInput(new Date());
dateInput.min = dateInput.value;

loadRestaurant();

