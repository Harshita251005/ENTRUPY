const API_KEY = "super-secret-key";
const HEADERS = {
    "X-API-Key": API_KEY,
    "Content-Type": "application/json"
};

// State
let allProducts = [];
let charts = {};

// DOM Elements
const views = document.querySelectorAll('.view');
const navLinks = document.querySelectorAll('.nav-links li');
const refreshBtn = document.getElementById('refreshBtn');
const refreshStatus = document.getElementById('refreshStatus');
const dashboardView = document.getElementById('dashboardView');
const productsView = document.getElementById('productsView');
const sourceFilter = document.getElementById('sourceFilter');
const applyFiltersBtn = document.getElementById('applyFiltersBtn');
const productsGrid = document.getElementById('productsGrid');
const productModal = document.getElementById('productModal');
const closeModalBtn = document.querySelector('.close-modal');

// Initialize
document.addEventListener('DOMContentLoaded', () => {
    initNavigation();
    loadDashboard();
    startPolling();
    setupEventListeners();
});

let pollInterval;
function startPolling() {
    if (pollInterval) clearInterval(pollInterval);
    pollInterval = setInterval(loadDashboard, 10000); // Pro UX real-time polling
}

function initNavigation() {
    navLinks.forEach(link => {
        link.addEventListener('click', (e) => {
            navLinks.forEach(l => l.classList.remove('active'));
            e.target.classList.add('active');
            
            const viewName = e.target.getAttribute('data-view');
            
            views.forEach(v => {
                v.classList.remove('active-view');
                v.classList.add('hidden-view');
            });
            
            document.getElementById(`${viewName}View`).classList.remove('hidden-view');
            document.getElementById(`${viewName}View`).classList.add('active-view');

            if (viewName === 'products') {
                loadProducts();
            } else {
                loadDashboard();
            }
        });
    });
}

function setupEventListeners() {
    refreshBtn.addEventListener('click', async () => {
        try {
            const res = await fetch('/api/v1/refresh', { method: 'POST', headers: HEADERS });
            if (res.ok) {
                refreshStatus.classList.remove('hidden');
                setTimeout(() => refreshStatus.classList.add('hidden'), 3000);
            }
        } catch (e) {
            console.error(e);
        }
    });

    applyFiltersBtn.addEventListener('click', () => {
        loadProducts(sourceFilter.value);
    });

    closeModalBtn.addEventListener('click', () => {
        productModal.classList.add('hidden');
    });

    // Close modal on outside click
    window.addEventListener('click', (e) => {
        if (e.target === productModal) {
            productModal.classList.add('hidden');
        }
    });

    const themeToggleBtn = document.getElementById('themeToggle');
    if (themeToggleBtn) {
        themeToggleBtn.addEventListener('click', () => {
            const isLight = document.documentElement.getAttribute('data-theme') === 'light';
            document.documentElement.setAttribute('data-theme', isLight ? 'dark' : 'light');
            if (charts.source) renderSourceChart(lastSourceData);
            if (charts.brand) renderBrandChart(lastBrandData);
        });
    }
}

let lastSourceData = {};
let lastBrandData = {};

async function loadDashboard() {
    try {
        const res = await fetch('/api/v1/analytics', { headers: HEADERS });
        const data = await res.json();
        
        // Update Stats & Remove Skeletons
        const elTotal = document.getElementById('statTotalProducts');
        elTotal.innerText = data.total_products;
        elTotal.classList.remove('skeleton-text');
        
        const elSources = document.getElementById('statTotalSources');
        elSources.innerText = Object.keys(data.products_by_source).length;
        elSources.classList.remove('skeleton-text');
        
        const elChanges = document.getElementById('statPriceChanges');
        elChanges.innerText = data.recent_activity.filter(a => a.action !== 'Item Added').length;
        elChanges.classList.remove('skeleton-text');

        // Update Trends
        if(data.trends) {
            document.getElementById('trendTotal').innerHTML = `${data.trends.total} &uarr;`;
            document.getElementById('trendAvg').innerHTML = `${data.trends.avg} &darr;`;
            document.getElementById('trendActivity').innerHTML = `${data.trends.activity} &uarr;`;
        }
        
        lastSourceData = data.products_by_source;
        lastBrandData = data.average_price_by_brand;

        renderFeeds(data.recent_activity, data.top_products);
        renderSourceChart(data.products_by_source);
        renderBrandChart(data.average_price_by_brand);
    } catch (e) {
        console.error("Dashboard load error", e);
    }
}

function renderFeeds(activity, tops) {
    const actList = document.getElementById('recentActivityList');
    if (activity && activity.length > 0) {
        actList.innerHTML = activity.map(a => `
            <li class="feed-item">
                <div class="feed-item-left">
                    <h4>${a.action}</h4>
                    <p>${a.brand} - ${a.model}</p>
                </div>
                <div class="feed-item-right">${a.time_ago}</div>
            </li>
        `).join('');
    } else {
        actList.innerHTML = '<li class="feed-item"><p>Awaiting ingestion...</p></li>';
    }

    const topsList = document.getElementById('topProductsList');
    if (tops && tops.length > 0) {
        topsList.innerHTML = tops.map(t => `
            <li class="feed-item">
                <div class="feed-item-left" style="overflow: hidden;">
                    <h4 style="white-space:nowrap;text-overflow:ellipsis;overflow:hidden;">${t.brand}</h4>
                    <p style="white-space:nowrap;text-overflow:ellipsis;overflow:hidden;max-width:200px;">${t.model}</p>
                </div>
                <div class="feed-item-right">${formatPrice(t.price, t.currency)}</div>
            </li>
        `).join('');
    }
}

async function loadProducts(source = "") {
    try {
        let url = '/api/v1/products?limit=100';
        if (source) url += `&source=${source}`;
        
        const res = await fetch(url, { headers: HEADERS });
        allProducts = await res.json();
        
        renderProductsGrid(allProducts);
    } catch (e) {
        console.error("Products load error", e);
    }
}

function renderProductsGrid(products) {
    productsGrid.innerHTML = '';
    
    if (products.length === 0) {
        productsGrid.innerHTML = '<p style="color:var(--text-muted); padding:2rem; font-weight:500;">No products have been ingested yet. Please click "Trigger Refresh" on the sidebar.</p>';
        return;
    }

    products.forEach(p => {
        const div = document.createElement('div');
        div.className = 'product-card';
        div.innerHTML = `
            <div class="product-image-wrapper">
                <img src="${p.image_url}" alt="Product" class="product-image" onerror="this.src='https://via.placeholder.com/300x250/111/444?text=No+Image'">
            </div>
            <div class="product-info">
                <div class="product-tags">
                    <span class="brand-tag">${p.brand}</span>
                    <span class="source-tag">${p.source}</span>
                </div>
                <div class="p-model">${p.model}</div>
                <div class="p-price">${formatPrice(p.current_price, p.currency)}</div>
            </div>
        `;
        div.addEventListener('click', () => openProductModal(p.id));
        productsGrid.appendChild(div);
    });
}

async function openProductModal(productId) {
    try {
        const res = await fetch(`/api/v1/products/${productId}`, { headers: HEADERS });
        const product = await res.json();

        document.getElementById('modalImage').src = product.image_url;
        document.getElementById('modalBrand').innerText = product.brand;
        document.getElementById('modalModel').innerText = product.model;
        document.getElementById('modalPrice').innerText = formatPrice(product.current_price, product.currency);
        document.getElementById('modalUrl').href = product.product_url;

        renderPriceHistoryChart(product.price_history);
        
        productModal.classList.remove('hidden');
    } catch (e) {
        console.error(e);
    }
}

// Charts Logic
Chart.defaults.color = "#a0a0b0";
Chart.defaults.font.family = "'Outfit', sans-serif";
if (typeof ChartDataLabels !== 'undefined') {
    Chart.register(ChartDataLabels);
}

function renderSourceChart(data) {
    const ctx = document.getElementById('sourceChart').getContext('2d');
    if (charts.source) charts.source.destroy();

    const total = Object.values(data).reduce((acc, val) => acc + val, 0);

    charts.source = new Chart(ctx, {
        type: 'doughnut',
        data: {
            labels: Object.keys(data).map(k => k.toUpperCase()),
            datasets: [{
                data: Object.values(data),
                backgroundColor: ['#9d4edd', '#ff8a80', '#48cae4', '#b388ff'],
                borderWidth: 0,
                hoverOffset: 10
            }]
        },
        options: { 
            responsive: true, 
            maintainAspectRatio: false, 
            cutout: '75%',
            plugins: {
                legend: { position: 'bottom', labels: { padding: 20 } },
                datalabels: {
                    color: '#fff',
                    font: { weight: 'bold', size: 14 },
                    formatter: (value) => total > 0 ? ((value * 100) / total).toFixed(0) + '%' : '',
                    anchor: 'end',
                    align: 'end',
                    offset: -5
                }
            },
            layout: { padding: 30 }
        }
    });
}

function renderBrandChart(data) {
    const ctx = document.getElementById('brandChart').getContext('2d');
    if (charts.brand) charts.brand.destroy();

    charts.brand = new Chart(ctx, {
        type: 'bar',
        data: {
            labels: Object.keys(data),
            datasets: [{
                label: 'Avg Price',
                data: Object.values(data),
                backgroundColor: '#9d4edd',
                borderRadius: 8,
                barThickness: 30
            }]
        },
        options: {
            responsive: true, maintainAspectRatio: false,
            scales: {
                y: { grid: { color: 'rgba(255,255,255,0.05)' } },
                x: { grid: { display: false } }
            }
        }
    });
}

function renderPriceHistoryChart(history) {
    const ctx = document.getElementById('priceHistoryChart').getContext('2d');
    if (charts.history) charts.history.destroy();

    const sortedHistory = history.sort((a,b) => new Date(a.recorded_at) - new Date(b.recorded_at));
    const labels = sortedHistory.map(h => new Date(h.recorded_at).toLocaleDateString());
    const data = sortedHistory.map(h => h.price);

    charts.history = new Chart(ctx, {
        type: 'line',
        data: {
            labels: labels,
            datasets: [{
                label: 'Price History',
                data: data,
                borderColor: '#48cae4',
                backgroundColor: 'rgba(72, 202, 228, 0.2)',
                borderWidth: 3,
                tension: 0.4,
                fill: true,
                pointBackgroundColor: '#fff',
                pointRadius: 5
            }]
        },
        options: {
            responsive: true, maintainAspectRatio: false,
            scales: {
                y: { grid: { color: 'rgba(255,255,255,0.05)' }, beginAtZero: false },
                x: { grid: { display: false } }
            }
        }
    });
}

function formatPrice(price, currency = 'USD') {
    return new Intl.NumberFormat('en-US', { style: 'currency', currency: currency }).format(price);
}
