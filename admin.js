document.addEventListener('DOMContentLoaded', () => {

    // Elements
    const lists = {
        'New': document.getElementById('list-New'),
        'Preparing': document.getElementById('list-Preparing'),
        'Ready': document.getElementById('list-Ready')
    };

    const counts = {
        'New': document.getElementById('count-New'),
        'Preparing': document.getElementById('count-Preparing'),
        'Ready': document.getElementById('count-Ready')
    };

    const activeCountEl = document.getElementById('activeCount');
    const emptyTemplate = document.getElementById('emptyStateTemplate').content;

    // Audio tracking for new orders
    let knownOrderIds = new Set();
    let isFirstRender = true;
    const notificationSound = new Audio('https://assets.mixkit.co/active_storage/sfx/2869/2869-preview.mp3');

    // Load orders from Database API
    async function getOrders() {
        try {
            const res = await fetch('/api/orders');
            if (res.status === 401) {
                window.location.href = 'login.html';
                return [];
            }
            return await res.json();
        } catch (e) {
            console.error(e);
            return [];
        }
    }

    // Format timestamp
    function formatTime(isoString) {
        const date = new Date(isoString);
        return date.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
    }

    // Move order to a new status
    window.updateOrderStatus = async function (orderId, newStatus) {
        try {
            await fetch(`/api/orders/${orderId}`, {
                method: 'PUT',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ status: newStatus })
            });
            renderDashboard(); // Re-render everything
        } catch (e) { console.error(e); }
    };

    // Remove order (Archive/Complete)
    window.completeOrder = async function (orderId) {
        try {
            await fetch(`/api/orders/${orderId}`, {
                method: 'PUT',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ status: 'Completed' })
            });
            renderDashboard();
        } catch (e) { console.error(e); }
    };

    // Render the dashboard
    async function renderDashboard() {
        const orders = await getOrders();

        // Reset lists
        Object.values(lists).forEach(list => list.innerHTML = '');

        // Track counts
        let stateCounts = { 'New': 0, 'Preparing': 0, 'Ready': 0 };
        let activeTotal = 0;
        let hasNewOrder = false;

        orders.forEach(order => {
            // Check for new orders to trigger sound
            if (!knownOrderIds.has(order.id)) {
                knownOrderIds.add(order.id);
                if (!isFirstRender && order.status === 'New') {
                    hasNewOrder = true;
                }
            }

            if (lists[order.status]) {
                const card = createOrderCard(order);
                lists[order.status].appendChild(card);
                stateCounts[order.status]++;
                activeTotal++;
            }
        });

        if (hasNewOrder) {
            notificationSound.play().catch(e => console.log("Audio play blocked by browser", e));
        }

        isFirstRender = false;

        // Update UI Counts
        Object.keys(counts).forEach(status => {
            counts[status].textContent = stateCounts[status];
            // Show empty state if list is empty
            if (stateCounts[status] === 0) {
                lists[status].appendChild(document.importNode(emptyTemplate, true));
            }
        });

        activeCountEl.textContent = `${activeTotal} Active`;
    }

    // Create a DOM element for the order card
    function createOrderCard(order) {
        const div = document.createElement('div');
        div.className = 'order-card';

        // Build Toppings String
        let toppingsStr = order.details.toppings.length > 0
            ? order.details.toppings.join(', ')
            : 'None';

        // Build Actions based on status
        let actionsHtml = '';
        if (order.status === 'New') {
            actionsHtml = `<button class="action-btn btn-primary" onclick="updateOrderStatus('${order.id}', 'Preparing')">Start Prep</button>`;
        } else if (order.status === 'Preparing') {
            actionsHtml = `<button class="action-btn btn-ready" onclick="updateOrderStatus('${order.id}', 'Ready')">Mark Ready</button>`;
        } else if (order.status === 'Ready') {
            actionsHtml = `<button class="action-btn btn-complete" onclick="completeOrder('${order.id}')">Handed Over</button>`;
        }

        div.innerHTML = `
            <div class="card-top">
                <div>
                    <div class="order-id">${order.id}</div>
                    <div class="order-time">${formatTime(order.timestamp)} • Qty: ${order.details.quantity}</div>
                </div>
                <div style="text-align: right;">
                    <div class="customer-name">${order.customer.name}</div>
                    <div class="customer-phone">${order.customer.phone}</div>
                </div>
            </div>
            <div class="card-details">
                <div class="detail-row">
                    <span class="detail-label">Base:</span>
                    <span class="detail-value">${order.details.base}</span>
                </div>
                <div class="detail-row">
                    <span class="detail-label">Protein:</span>
                    <span class="detail-value">${order.details.protein}</span>
                </div>
                <div class="detail-row">
                    <span class="detail-label">Drink:</span>
                    <span class="detail-value">${order.details.drink || 'None'}</span>
                </div>
                <div class="detail-row">
                    <span class="detail-label">Adds:</span>
                    <span class="detail-value" style="font-weight: normal; color: var(--text-muted);">${toppingsStr}</span>
                </div>
                ${order.details.specialInstructions ? `<div class="special-badge">📌 ${order.details.specialInstructions}</div>` : ''}
            </div>
            <div class="card-actions">
                ${actionsHtml}
            </div>
        `;

        return div;
    }

    // Initial Render
    renderDashboard();

    // Polling mechanism to check for new orders from Database
    setInterval(() => {
        renderDashboard();
    }, 5000); // Poll every 5 seconds instead of 2 for DB

});
