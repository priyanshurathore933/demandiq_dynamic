// api.js — DemandIQ v3 Frontend API Client
// Product-wise sentiment + fixed CSV upload + OpenRouter AI

const BASE_URL = "http://localhost:5000/api";

class ApiClient {
  constructor() { this.baseUrl = BASE_URL; }

  async request(endpoint, options = {}) {
    const url = `${this.baseUrl}${endpoint}`;
    const config = {
      headers: { 'Content-Type': 'application/json', ...options.headers },
      ...options,
    };
    try {
      const response = await fetch(url, config);
      if (!response.ok) {
        const err = await response.json().catch(() => ({ error: 'Request failed' }));
        throw new Error(err.error || `HTTP ${response.status}`);
      }
      return response.json();
    } catch (error) {
      console.error(`API [${endpoint}]:`, error.message);
      throw error;
    }
  }

  // ── Auth ─────────────────────────────────────────────────────────────
  register(data)   { return this.request('/auth/register', { method: 'POST', body: JSON.stringify(data) }); }
  login(data)      { return this.request('/auth/login',    { method: 'POST', body: JSON.stringify(data) }); }
  getCurrentUser() { return this.request('/auth/me'); }

  // ── Dashboard ─────────────────────────────────────────────────────────
  async getDashboardStats() {
    try {
      const [inv, sales] = await Promise.all([this.getInventoryStats(), this.getSalesStats()]);
      return {
        total_products: inv.total_items || 0,
        total_value: inv.total_value || 0,
        low_stock_count: inv.low_stock_count || 0,
        today_sales: sales.today_sales || 0,
        month_sales: sales.month_sales || 0,
        total_sales: sales.total_sales || 0,
        forecast_accuracy: '92%',
        active_alerts: inv.low_stock_count || 0,
        sales_growth: '+5.2%',
      };
    } catch { return {}; }
  }

  // ── Inventory ─────────────────────────────────────────────────────────
  getInventoryItems(params = {}) {
    const q = new URLSearchParams(Object.fromEntries(Object.entries(params).filter(([,v]) => v))).toString();
    return this.request(`/inventory/items${q ? '?' + q : ''}`);
  }
  getInventoryItem(id)           { return this.request(`/inventory/item/${id}`); }
  addInventoryItem(data)         { return this.request('/inventory/add',          { method: 'POST', body: JSON.stringify(data) }); }
  updateInventoryItem(id, data)  { return this.request(`/inventory/update/${id}`, { method: 'PUT',  body: JSON.stringify(data) }); }
  deleteInventoryItem(id)        { return this.request(`/inventory/delete/${id}`, { method: 'DELETE' }); }
  bulkAddInventory(items)        { return this.request('/inventory/bulk-add',     { method: 'POST', body: JSON.stringify({ items }) }); }
  getCategories()                { return this.request('/inventory/categories'); }
  getLowStock()                  { return this.request('/inventory/low-stock'); }
  getInventoryAlerts()           { return this.request('/inventory/alerts'); }
  getInventoryMovements(id)      { return this.request(`/inventory/movements/${id}`); }
  getInventoryStats()            { return this.request('/inventory/stats'); }
  exportInventory()              { window.open(`${this.baseUrl}/inventory/export`, '_blank'); }

  // ── Sales ─────────────────────────────────────────────────────────────
  getSalesTransactions(params = {}) {
    const q = new URLSearchParams(Object.fromEntries(Object.entries(params).filter(([,v]) => v))).toString();
    return this.request(`/sales/transactions${q ? '?' + q : ''}`);
  }
  createSale(data)           { return this.request('/sales/create',         { method: 'POST', body: JSON.stringify(data) }); }
  getSaleTransaction(id)     { return this.request(`/sales/transaction/${id}`); }
  getSalesStats()            { return this.request('/sales/stats'); }
  getSalesHistory(limit=100) { return this.request(`/sales/history?limit=${limit}`); }
  exportSales()              { window.open(`${this.baseUrl}/sales/export`, '_blank'); }

  // ── Customers ─────────────────────────────────────────────────────────
  getCustomers()     { return this.request('/customers'); }
  addCustomer(data)  { return this.request('/customers/add', { method: 'POST', body: JSON.stringify(data) }); }

  // ── Forecasting ───────────────────────────────────────────────────────
  getForecastData(params = {}) {
    const q = new URLSearchParams(Object.fromEntries(Object.entries(params).filter(([,v]) => v))).toString();
    return this.request(`/forecast/data${q ? '?' + q : ''}`);
  }
  generateForecast(data = {}) {
    return this.request('/forecast/generate', { method: 'POST', body: JSON.stringify(data) });
  }
  generateSocialPrediction(productId, days = 30) {
    return this.request('/forecast/social-prediction', {
      method: 'POST', body: JSON.stringify({ product_id: productId, days }),
    });
  }
  getSocialImpact(productId) { return this.request(`/forecast/social-impact/${productId}`); }

  // ── Social / Product-Wise Sentiment (NEW) ────────────────────────────

  /**
   * Get product-wise sentiment data.
   * @param {string|null} product - optional filter e.g. "iPhone"
   * Returns: [{ product, positive, neutral, negative, total, avg_score, signal, posts }]
   */
  getProductSentiment(product = null) {
    const q = product ? `?product=${encodeURIComponent(product)}` : '';
    return this.request(`/social/sentiment${q}`);
  }

  /** Alias used by existing code */
  getSentimentData() { return this.getProductSentiment(); }

  /** List of products with sentiment data */
  getSentimentProducts() { return this.request('/social/products'); }

  /** Posts filtered by product name */
  getSocialPosts(params = {}) {
    const q = new URLSearchParams(Object.fromEntries(Object.entries(params).filter(([,v]) => v))).toString();
    return this.request(`/social/posts${q ? '?' + q : ''}`).catch(() => []);
  }

  getTrendingProducts()    { return this.request('/social/trending'); }
  getTrendingHashtags()    { return this.request('/social/trending/hashtags'); }
  getViralPosts()          { return this.request('/social/viral-posts'); }
  getRealtimeSocialStats() { return this.request('/social/stats/realtime'); }
  triggerNewsCollection()  { return this.request('/social/collect-now', { method: 'POST' }); }

  aiAnalyzeTopic(topic, days = 7) {
    return this.request('/social/ai-analyze', {
      method: 'POST', body: JSON.stringify({ topic, days }),
    });
  }

  // ── CSV Upload (FIXED) ────────────────────────────────────────────────
  /**
   * Upload a CSV file with sales data.
   * CSV must have columns: date, product, quantity, price
   * Uses multipart/form-data (NOT JSON).
   */
  async uploadSalesFile(file) {
    const formData = new FormData();
    formData.append('file', file);          // field name MUST be 'file'

    // Important: do NOT set Content-Type header — browser sets it with boundary
    const response = await fetch(`${this.baseUrl}/upload/sales`, {
      method: 'POST',
      body: formData,
      // headers intentionally omitted so browser adds multipart boundary
    });

    if (!response.ok) {
      const err = await response.json().catch(() => ({ error: 'Upload failed' }));
      throw new Error(err.error || `Upload HTTP ${response.status}`);
    }
    return response.json();
  }

  /** Legacy alias: /api/upload also works */
  async uploadFile(file) { return this.uploadSalesFile(file); }
}

export const api = new ApiClient();
