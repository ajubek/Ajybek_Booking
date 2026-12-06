const restaurantList = document.getElementById("restaurant-list");
const restaurantCount = document.getElementById("restaurant-count");
const searchForm = document.getElementById("search-form");

async function loadRestaurants() {
    const params = new URLSearchParams();
    const search = document.getElementById("search-input").value.trim();
    const city = document.getElementById("city-select").value;

    if (search) params.append("search", search);
    if (city) params.append("city", city);

    try {
        const restaurants = await api(`/restaurants/?${params}`);
        renderRestaurants(restaurants);
    } catch (error) {
        restaurantList.innerHTML = `<p class="empty">${esc(error.message)}</p>`;
    }
}

function renderRestaurants(restaurants) {
    restaurantCount.textContent = restaurants.length ? `${restaurants.length} жай` : "";

    if (!restaurants.length) {
        restaurantList.innerHTML = `<p class="empty">Эч нерсе табылган жок. Башка аталыш же шаар менен издеп көрүңүз.</p>`;
        return;
    }

    restaurantList.innerHTML = restaurants.map((restaurant) => `
        <a class="restaurant-card" href="restaurant.html?id=${restaurant.id}">
            <div class="cover">${coverHtml(restaurant)}</div>
            <h3>${esc(restaurant.name)}</h3>
            <p>${esc(restaurant.address)}, ${esc(restaurant.city)}</p>
            <div class="facts">
                <span>${shortTime(restaurant.open_time)}–${shortTime(restaurant.close_time)}</span>
                ${restaurant.average_check ? `<span>Орточо чек ${money(restaurant.average_check)}</span>` : ""}
            </div>
        </a>
    `).join("");
}

searchForm.addEventListener("submit", (event) => {
    event.preventDefault();
    loadRestaurants();
});

loadRestaurants();
