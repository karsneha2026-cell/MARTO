
// MARTO Customer Order History

document.addEventListener("DOMContentLoaded", loadMyOrders);

async function loadMyOrders() {
    const ordersContainer = document.getElementById("ordersContainer");

    const user = JSON.parse(localStorage.getItem("martoUser") || "null");
    const token = localStorage.getItem("martoToken");

    if (!user || !["customer", "admin"].includes(user.role) || !token) {
        alert("Please login with your customer account to view your orders.");
        window.location.href = "login.html";
        return;
    }

    try {
        const response = await fetch("https://marto-tc7o.onrender.com/api/my-orders", {
            method: "GET",
            headers: {
                "Authorization": `Bearer ${token}`
            }
        });

        const orders = await response.json();

        if (!response.ok) {
            ordersContainer.innerHTML = "<p>Unable to load your orders. Please login again.</p>";
            return;
        }

        if (orders.length === 0) {
    ordersContainer.innerHTML = `
        <div class="orders-empty">
            <h3>🛍️ No Orders Yet!</h3>
            <p>You haven't placed any orders yet. Your fresh shopping journey starts here!</p>
            <a href="products.html">Start Shopping</a>
        </div>
    `;
    return;
}

        ordersContainer.innerHTML = orders.map(orderData => {
            const order = orderData.order;

            const itemsHTML = orderData.items.map(item => `
                <p>
                    ${item.product_name} × ${item.quantity}
                    — ₹${Number(item.price).toFixed(2)}
                </p>
            `).join("");

            return `
                <div class="order-card">
                    <h3>Order #${order.id}</h3>
                    <p class="order-date">📅 Order Date: ${order.created_at}</p>
                    <p>Status: <span class="order-status">${order.status}</span></p>
                    ${itemsHTML}
                    <h4>Total: ₹${Number(order.total_price).toFixed(2)}</h4>
                </div>
            `;
        }).join("");

    } catch (error) {
        ordersContainer.innerHTML = "<p>Unable to connect to MARTO server.</p>";
    }
}

