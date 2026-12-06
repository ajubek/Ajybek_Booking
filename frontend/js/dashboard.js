const user = getUser();
const content = document.getElementById("content");
const statsBox = document.getElementById("stats");
const tabsBox = document.getElementById("dash-tabs");

const TABS = {
    customer: [["bookings", "Менин брондорум"], ["profile", "Профиль"]],
    owner: [["bookings", "Брондор"], ["restaurant", "Ресторан"], ["tables", "Столдор"], ["menu", "Меню"], ["profile", "Профиль"]],
    admin: [["bookings", "Брондор"], ["users", "Колдонуучулар"], ["restaurants", "Ресторандар"], ["profile", "Профиль"]],
};

let currentTab = null;
let myRestaurants = [];
let currentRestaurantId = null;

function messageBox() {
    return `<p class="message" id="dash-message"></p>`;
}

function flash(text, type = "success") {
    const element = document.getElementById("dash-message");
    if (element && text) showMessage(element, text, type);
}

function field(label, name, value = "", type = "text", extra = "") {
    return `
        <label class="field ${type === "textarea" || extra.includes("full") ? "full" : ""}">
            ${label}
            ${type === "textarea"
                ? `<textarea class="input" name="${name}">${esc(value)}</textarea>`
                : `<input class="input" type="${type}" name="${name}" value="${esc(value)}" ${extra.replace("full", "")}>`}
        </label>
    `;
}

async function loadMyRestaurants() {
    myRestaurants = await api(`/restaurants/?owner_id=${user.id}`);
    const exists = myRestaurants.some((restaurant) => restaurant.id === currentRestaurantId);
    if (!exists) {
        currentRestaurantId = myRestaurants.length ? myRestaurants[0].id : null;
    }
}

function ensureRestaurant() {
    if (!myRestaurants.length) {
        content.innerHTML = `<div class="panel"><p>Адегенде «Ресторан» бөлүмүнөн ресторан кошуңуз.</p></div>`;
        return false;
    }
    if (!currentRestaurantId) {
        currentRestaurantId = myRestaurants[0].id;
    }
    return true;
}

function restaurantPicker(extraButtons = "") {
    if (!myRestaurants.length) return "";
    return `
        <div class="toolbar">
            <label class="field">
                Ресторан
                <select class="input" id="restaurant-picker">
                    ${myRestaurants.map((restaurant) => `
                        <option value="${restaurant.id}" ${restaurant.id === currentRestaurantId ? "selected" : ""}>${esc(restaurant.name)}</option>
                    `).join("")}
                </select>
            </label>
            ${extraButtons}
        </div>
    `;
}

async function openTab(tab) {
    currentTab = tab;
    tabsBox.querySelectorAll(".dash-tab").forEach((button) => {
        button.classList.toggle("active", button.dataset.tab === tab);
    });
    statsBox.classList.add("hidden");

    try {
        await RENDERERS[tab]();
    } catch (error) {
        content.innerHTML = `<div class="panel"><p class="message error">${esc(error.message)}</p></div>`;
    }
}

/* Bookings */

function bookingActions(booking) {
    const isStaff = user.role !== "customer";
    const isFuture = new Date(booking.start_at) > new Date();

    if (isStaff && booking.status === "pending") {
        return `
            <button class="btn btn-small" data-action="confirm" data-id="${booking.id}">Ырастоо</button>
            <button class="btn btn-danger btn-small" data-action="reject" data-id="${booking.id}">Четке кагуу</button>
        `;
    }
    if (isStaff && booking.status === "confirmed") {
        return `
            <input class="input" type="number" min="0" id="total-${booking.id}" placeholder="Эсеп, сом">
            <button class="btn btn-small" data-action="complete" data-id="${booking.id}">Аяктоо</button>
            <button class="btn btn-danger btn-small" data-action="cancel" data-id="${booking.id}">Жокко чыгаруу</button>
        `;
    }
    if (!isStaff && ["pending", "confirmed"].includes(booking.status) && isFuture) {
        return `<button class="btn btn-danger btn-small" data-action="cancel" data-id="${booking.id}">Жокко чыгаруу</button>`;
    }
    if (!isStaff && booking.status === "completed") {
        return `<a class="btn btn-light btn-small" href="restaurant.html?id=${booking.restaurant_id}#review-form">Пикир калтыруу</a>`;
    }
    return "";
}

function bookingRow(booking) {
    const isStaff = user.role !== "customer";
    const customer = isStaff
        ? `. ${esc(booking.customer_name)}${booking.customer_phone ? `, ${esc(booking.customer_phone)}` : ""}`
        : "";

    return `
        <div class="list-row">
            <div class="info">
                <strong>${esc(booking.restaurant_name)}</strong>
                <span class="badge ${booking.status}">${STATUS_LABELS[booking.status]}</span>
                <p>${formatDateTime(booking.start_at)}, ${booking.guests_count} конок, стол №${booking.table_number}${customer}</p>
                ${booking.comment ? `<p>«${esc(booking.comment)}»</p>` : ""}
                ${booking.prepayment_amount ? `<p>Алдын ала төлөм: <span class="gold">${money(booking.prepayment_amount)}</span></p>` : ""}
                ${booking.status === "completed" && isStaff
                    ? `<p>Эсеп ${money(booking.total_amount)}, комиссия ${money(booking.commission_amount)}</p>`
                    : ""}
            </div>
            <div class="actions">${bookingActions(booking)}</div>
        </div>
    `;
}

async function renderStats(bookings) {
    const count = (status) => bookings.filter((booking) => booking.status === status).length;
    const revenue = bookings.reduce((sum, booking) => sum + (booking.total_amount || 0), 0);
    const commission = bookings.reduce((sum, booking) => sum + (booking.commission_amount || 0), 0);

    const items = [
        [count("pending"), "Ырастоону күтөт"],
        [count("confirmed"), "Ырасталган"],
        [count("completed"), "Аяктаган"],
        [money(revenue), "Жалпы эсеп"],
        [money(commission), "Комиссия (10%)"],
    ];

    if (user.role === "admin") {
        const [users, restaurants] = await Promise.all([api("/users/"), api("/restaurants/")]);
        items.unshift([users.length, "Колдонуучу"], [restaurants.length, "Ресторан"]);
    }

    statsBox.innerHTML = items.map(([value, label]) => `<div class="stat"><b>${value}</b><span>${label}</span></div>`).join("");
    statsBox.classList.remove("hidden");
}

async function renderBookings() {
    const bookings = await api("/bookings/");
    if (user.role !== "customer") {
        await renderStats(bookings);
    }

    const emptyText = user.role === "customer"
        ? `Брон азырынча жок. <a href="index.html">Ресторан тандаңыз</a>.`
        : "Брон азырынча жок.";

    content.innerHTML = `
        ${messageBox()}
        <div class="panel">
            <h2>${user.role === "customer" ? "Менин брондорум" : "Брондор"}</h2>
            ${bookings.length ? bookings.map(bookingRow).join("") : `<p class="empty">${emptyText}</p>`}
        </div>
    `;
}

/* Owner: restaurant */

function renderRestaurant() {
    const restaurant = myRestaurants.find((item) => item.id === currentRestaurantId) || {};
    const isNew = !restaurant.id;

    content.innerHTML = `
        ${messageBox()}
        ${restaurantPicker(`<button class="btn btn-light" data-action="newRestaurant">Жаңы ресторан кошуу</button>`)}
        <div class="panel">
            <h2>${isNew ? "Жаңы ресторан" : "Ресторан тууралуу"}</h2>
            <form id="restaurant-form" class="form-grid">
                ${field("Аталышы", "name", restaurant.name, "text", "required")}
                ${field("Шаар", "city", restaurant.city || "Bishkek", "text", "required")}
                ${field("Дареги", "address", restaurant.address, "text", "required")}
                ${field("Телефон", "phone", restaurant.phone, "tel", "required")}
                ${field("Ачылат", "open_time", shortTime(restaurant.open_time) || "10:00", "time", "required")}
                ${field("Жабылат", "close_time", shortTime(restaurant.close_time) || "23:00", "time", "required")}
                ${field("Орточо чек, сом", "average_check", restaurant.average_check ?? "", "number", "min='0'")}
                ${field("Кеңдик (latitude)", "latitude", restaurant.latitude ?? "", "number", "step='any'")}
                ${field("Узундук (longitude)", "longitude", restaurant.longitude ?? "", "number", "step='any'")}
                ${field("Сүрөттүн шилтемеси", "image_url", restaurant.image_url, "url", "full")}
                ${field("Сүрөттөмө", "description", restaurant.description, "textarea")}
                <label class="checkbox full">
                    <input type="checkbox" name="requires_prepayment" ${restaurant.requires_prepayment ? "checked" : ""}>
                    Брон үчүн 10% алдын ала төлөм суралат
                </label>
                <div class="actions full">
                    <button class="btn" type="submit">${isNew ? "Ресторанды кошуу" : "Өзгөрүүлөрдү сактоо"}</button>
                    ${isNew ? "" : `
                        <a class="btn btn-light" href="restaurant.html?id=${restaurant.id}">Баракчаны көрүү</a>
                        <button class="btn btn-danger" type="button" data-action="deleteRestaurant" data-id="${restaurant.id}">Ресторанды өчүрүү</button>
                    `}
                </div>
            </form>
        </div>
    `;
}

async function saveRestaurant(form) {
    const data = Object.fromEntries(new FormData(form));
    const payload = {
        name: data.name,
        city: data.city,
        address: data.address,
        phone: data.phone,
        open_time: data.open_time,
        close_time: data.close_time,
        average_check: Number(data.average_check || 0),
        latitude: data.latitude ? Number(data.latitude) : null,
        longitude: data.longitude ? Number(data.longitude) : null,
        image_url: data.image_url || null,
        description: data.description || null,
        requires_prepayment: form.elements.requires_prepayment.checked,
    };

    if (currentRestaurantId) {
        await api(`/restaurants/${currentRestaurantId}/`, "PUT", payload);
    } else {
        const restaurant = await api("/restaurants/", "POST", payload);
        currentRestaurantId = restaurant.id;
    }
    await loadMyRestaurants();
    return "Ресторан сакталды";
}

/* Owner: tables */

async function renderTables() {
    if (!ensureRestaurant()) return;
    const tables = await api(`/tables/?restaurant_id=${currentRestaurantId}`);
    const nextNumber = tables.length ? Math.max(...tables.map((table) => table.number)) + 1 : 1;

    content.innerHTML = `
        ${messageBox()}
        ${restaurantPicker()}
        <div class="panel">
            <h2>Столдор</h2>
            ${tables.length ? tables.map((table) => `
                <div class="list-row">
                    <div class="info">
                        <strong>Стол №${table.number}</strong>
                        <p>${table.capacity} орундуу, ${table.is_available ? "брондоого ачык" : "брондоого жабык"}</p>
                    </div>
                    <div class="actions">
                        <button class="btn btn-light btn-small" data-action="toggleTable" data-id="${table.id}" data-value="${!table.is_available}">
                            ${table.is_available ? "Брондоону жабуу" : "Брондоону ачуу"}
                        </button>
                        <button class="btn btn-danger btn-small" data-action="deleteTable" data-id="${table.id}">Өчүрүү</button>
                    </div>
                </div>
            `).join("") : `<p class="empty">Стол азырынча жок. Төмөндөн кошуңуз.</p>`}
        </div>
        <div class="panel">
            <h2>Стол кошуу</h2>
            <form id="table-form" class="form-grid">
                ${field("Номери", "number", nextNumber, "number", "min='1' required")}
                ${field("Канча орундуу", "capacity", 4, "number", "min='1' required")}
                <div class="actions full"><button class="btn" type="submit">Стол кошуу</button></div>
            </form>
        </div>
    `;
}

async function saveTable(form) {
    const data = Object.fromEntries(new FormData(form));
    await api("/tables/", "POST", {
        restaurant_id: currentRestaurantId,
        number: Number(data.number),
        capacity: Number(data.capacity),
    });
    return "Стол кошулду";
}

/* Owner: menu */

async function renderMenu() {
    if (!ensureRestaurant()) return;
    const categories = await api(`/menu_categories/?restaurant_id=${currentRestaurantId}`);

    content.innerHTML = `
        ${messageBox()}
        ${restaurantPicker()}
        ${categories.map((category) => `
            <div class="panel">
                <div class="list-row">
                    <h2 style="margin: 0">${esc(category.name)}</h2>
                    <button class="btn btn-danger btn-small" data-action="deleteCategory" data-id="${category.id}">Категорияны өчүрүү</button>
                </div>
                ${category.items.length ? category.items.map((item) => `
                    <div class="list-row">
                        <div class="info">
                            <strong>${esc(item.name)}</strong> ${money(item.price)}
                            <p>${item.is_available ? "Менюда бар" : "Азыр жок"}${item.description ? `. ${esc(item.description)}` : ""}</p>
                        </div>
                        <div class="actions">
                            <button class="btn btn-light btn-small" data-action="toggleItem" data-id="${item.id}" data-value="${!item.is_available}">
                                ${item.is_available ? "Жок деп белгилөө" : "Бар деп белгилөө"}
                            </button>
                            <button class="btn btn-danger btn-small" data-action="deleteItem" data-id="${item.id}">Өчүрүү</button>
                        </div>
                    </div>
                `).join("") : `<p class="empty">Бул категорияда тамак жок.</p>`}
            </div>
        `).join("")}
        <div class="panel">
            <h2>Категория кошуу</h2>
            <form id="category-form" class="form-grid">
                ${field("Аталышы", "name", "", "text", "required placeholder='Мисалы: Ысык тамактар'")}
                <div class="actions full"><button class="btn" type="submit">Категория кошуу</button></div>
            </form>
        </div>
        ${categories.length ? `
            <div class="panel">
                <h2>Тамак кошуу</h2>
                <form id="item-form" class="form-grid">
                    <label class="field">
                        Категория
                        <select class="input" name="category_id">
                            ${categories.map((category) => `<option value="${category.id}">${esc(category.name)}</option>`).join("")}
                        </select>
                    </label>
                    ${field("Аталышы", "name", "", "text", "required")}
                    ${field("Баасы, сом", "price", "", "number", "min='0' required")}
                    ${field("Сүрөттөмө", "description", "", "textarea")}
                    <div class="actions full"><button class="btn" type="submit">Тамак кошуу</button></div>
                </form>
            </div>
        ` : ""}
    `;
}

async function saveCategory(form) {
    await api("/menu_categories/", "POST", {
        restaurant_id: currentRestaurantId,
        name: form.elements.name.value.trim(),
    });
    return "Категория кошулду";
}

async function saveItem(form) {
    const data = Object.fromEntries(new FormData(form));
    await api("/menu_items/", "POST", {
        category_id: Number(data.category_id),
        name: data.name,
        price: Number(data.price),
        description: data.description || null,
    });
    return "Тамак кошулду";
}

/* Admin */

async function renderUsers() {
    const users = await api("/users/");
    content.innerHTML = `
        ${messageBox()}
        <div class="panel">
            <h2>Колдонуучулар</h2>
            ${users.map((item) => `
                <div class="list-row">
                    <div class="info">
                        <strong>${esc(item.full_name)}</strong>
                        <p>${esc(item.email)}${item.phone ? `, ${esc(item.phone)}` : ""}. ${ROLE_LABELS[item.role]}</p>
                    </div>
                    <div class="actions">
                        ${item.id === user.id ? "" : `<button class="btn btn-danger btn-small" data-action="deleteUser" data-id="${item.id}">Өчүрүү</button>`}
                    </div>
                </div>
            `).join("")}
        </div>
    `;
}

async function renderAllRestaurants() {
    const restaurants = await api("/restaurants/");
    content.innerHTML = `
        ${messageBox()}
        <div class="panel">
            <h2>Ресторандар</h2>
            ${restaurants.length ? restaurants.map((restaurant) => `
                <div class="list-row">
                    <div class="info">
                        <strong>${esc(restaurant.name)}</strong>
                        <p>${esc(restaurant.address)}, ${esc(restaurant.city)}</p>
                    </div>
                    <div class="actions">
                        <a class="btn btn-light btn-small" href="restaurant.html?id=${restaurant.id}">Ачуу</a>
                        <button class="btn btn-danger btn-small" data-action="deleteRestaurant" data-id="${restaurant.id}">Өчүрүү</button>
                    </div>
                </div>
            `).join("") : `<p class="empty">Ресторан азырынча жок.</p>`}
            <p class="message">Толук башкаруу үчүн <a href="/admin">admin панелди</a> ачыңыз.</p>
        </div>
    `;
}

/* Profile */

function renderProfile() {
    content.innerHTML = `
        ${messageBox()}
        <div class="panel">
            <h2>Профиль</h2>
            <form id="profile-form" class="form-grid">
                ${field("Аты-жөнү", "full_name", user.full_name, "text", "required")}
                ${field("Телефон", "phone", user.phone, "tel")}
                ${field("Жаңы сырсөз", "password", "", "password", "minlength='6' placeholder='Өзгөртпөсөңүз бош калтырыңыз'")}
                <div class="actions full">
                    <button class="btn" type="submit">Сактоо</button>
                    <button class="btn btn-danger" type="button" data-action="deleteAccount" data-id="${user.id}">Аккаунтту өчүрүү</button>
                </div>
            </form>
        </div>
    `;
}

async function saveProfile(form) {
    const data = Object.fromEntries(new FormData(form));
    const updated = await api(`/users/${user.id}/`, "PUT", {
        full_name: data.full_name,
        phone: data.phone || null,
        password: data.password || null,
    });
    Object.assign(user, updated);
    localStorage.setItem("user", JSON.stringify(user));
    document.getElementById("greeting").textContent = `Салам, ${user.full_name}`;
    return "Профиль сакталды";
}

/* Actions and forms */

const RENDERERS = {
    bookings: renderBookings,
    restaurant: renderRestaurant,
    tables: renderTables,
    menu: renderMenu,
    users: renderUsers,
    restaurants: renderAllRestaurants,
    profile: renderProfile,
};

const FORMS = {
    "restaurant-form": saveRestaurant,
    "table-form": saveTable,
    "category-form": saveCategory,
    "item-form": saveItem,
    "profile-form": saveProfile,
};

const ACTIONS = {
    confirm: async (id) => {
        await api(`/bookings/${id}/`, "PUT", { status: "confirmed" });
        return "Брон ырасталды";
    },
    reject: async (id) => {
        await api(`/bookings/${id}/`, "PUT", { status: "rejected" });
        return "Брон четке кагылды";
    },
    cancel: async (id) => {
        await api(`/bookings/${id}/`, "DELETE");
        return "Брон жокко чыгарылды";
    },
    complete: async (id) => {
        const total = document.getElementById(`total-${id}`).value;
        await api(`/bookings/${id}/`, "PUT", { status: "completed", total_amount: total ? Number(total) : null });
        return "Брон аяктады, комиссия эсептелди";
    },
    newRestaurant: async () => {
        currentRestaurantId = null;
        return "";
    },
    deleteRestaurant: async (id) => {
        await api(`/restaurants/${id}/`, "DELETE");
        if (user.role === "owner") {
            currentRestaurantId = null;
            await loadMyRestaurants();
        }
        return "Ресторан өчүрүлдү";
    },
    toggleTable: async (id, button) => {
        await api(`/tables/${id}/`, "PUT", { is_available: button.dataset.value === "true" });
        return "Стол жаңыртылды";
    },
    deleteTable: async (id) => {
        await api(`/tables/${id}/`, "DELETE");
        return "Стол өчүрүлдү";
    },
    deleteCategory: async (id) => {
        await api(`/menu_categories/${id}/`, "DELETE");
        return "Категория өчүрүлдү";
    },
    toggleItem: async (id, button) => {
        await api(`/menu_items/${id}/`, "PUT", { is_available: button.dataset.value === "true" });
        return "Меню жаңыртылды";
    },
    deleteItem: async (id) => {
        await api(`/menu_items/${id}/`, "DELETE");
        return "Тамак өчүрүлдү";
    },
    deleteUser: async (id) => {
        await api(`/users/${id}/`, "DELETE");
        return "Колдонуучу өчүрүлдү";
    },
    deleteAccount: async (id) => {
        await api(`/users/${id}/`, "DELETE");
        logout();
        return "";
    },
};

const NEEDS_CONFIRM = ["cancel", "reject", "deleteRestaurant", "deleteTable", "deleteCategory", "deleteItem", "deleteUser", "deleteAccount"];

content.addEventListener("click", async (event) => {
    const button = event.target.closest("[data-action]");
    if (!button) return;

    const action = button.dataset.action;
    if (NEEDS_CONFIRM.includes(action) && !button.dataset.armed) {
        button.dataset.armed = "true";
        button.textContent = "Ооба, ырастайм";
        return;
    }

    button.disabled = true;
    try {
        const text = await ACTIONS[action](Number(button.dataset.id), button);
        await openTab(currentTab);
        flash(text);
    } catch (error) {
        button.disabled = false;
        flash(error.message, "error");
    }
});

content.addEventListener("submit", async (event) => {
    event.preventDefault();
    const handler = FORMS[event.target.id];
    if (!handler) return;

    try {
        const text = await handler(event.target);
        await openTab(currentTab);
        flash(text);
    } catch (error) {
        flash(error.message, "error");
    }
});

content.addEventListener("change", (event) => {
    if (event.target.id === "restaurant-picker") {
        currentRestaurantId = Number(event.target.value);
        openTab(currentTab);
    }
});

tabsBox.addEventListener("click", (event) => {
    const button = event.target.closest(".dash-tab");
    if (button) openTab(button.dataset.tab);
});

async function init() {
    if (!user) {
        location.href = "auth.html?next=dashboard.html";
        return;
    }

    document.getElementById("greeting").textContent = `Салам, ${user.full_name}`;
    document.getElementById("role").textContent = ROLE_LABELS[user.role];
    tabsBox.innerHTML = TABS[user.role]
        .map(([key, label]) => `<button class="dash-tab" data-tab="${key}">${label}</button>`)
        .join("");

    if (user.role === "owner") {
        await loadMyRestaurants();
    }
    openTab(TABS[user.role][0][0]);
}

init();
