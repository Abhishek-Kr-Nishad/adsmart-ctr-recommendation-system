import axios from "axios"

const API_BASE_URL = "http://localhost:8000/api/"

const api = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    "Content-Type": "application/json",
  },
})

// Request Interceptor: Inject JWT token if present
api.interceptors.request.use(
  (config) => {
    const token = localStorage.getItem("access_token")
    if (token) {
      config.headers.Authorization = `Bearer ${token}`
    }
    return config
  },
  (error) => Promise.reject(error)
)

// Response Interceptor: Handle Token Refresh
api.interceptors.response.use(
  (response) => response,
  async (error) => {
    const originalRequest = error.config
    if (error.response?.status === 401 && !originalRequest._retry) {
      originalRequest._retry = true
      const refreshToken = localStorage.getItem("refresh_token")
      
      if (refreshToken) {
        try {
          const res = await axios.post(`${API_BASE_URL}token/refresh/`, {
            refresh: refreshToken,
          })
          if (res.status === 200) {
            localStorage.setItem("access_token", res.data.access)
            api.defaults.headers.common.Authorization = `Bearer ${res.data.access}`
            return api(originalRequest)
          }
        } catch (refreshError) {
          // Refresh token expired - log out user
          localStorage.removeItem("access_token")
          localStorage.removeItem("refresh_token")
          localStorage.removeItem("user_info")
          window.location.reload()
        }
      }
    }
    return Promise.reject(error)
  }
)

export const authService = {
  register: (username, password, email, role) => 
    api.post("register/register/", { username, password, email, role }),
  login: async (username, password) => {
    const res = await api.post("login/", { username, password })
    if (res.data.access) {
      localStorage.setItem("access_token", res.data.access)
      localStorage.setItem("refresh_token", res.data.refresh)
      // Call profile to store user info
      const profileRes = await api.get("register/profile/")
      localStorage.setItem("user_info", JSON.stringify(profileRes.data))
      return profileRes.data
    }
    return null
  },
  logout: () => {
    localStorage.removeItem("access_token")
    localStorage.removeItem("refresh_token")
    localStorage.removeItem("user_info")
  },
  getProfile: () => api.get("register/profile/"),
  updateProfile: (brands, categories) => 
    api.post("register/profile/", { preferred_brands: brands, preferred_categories: categories }),
}

export const catalogService = {
  getProducts: (params) => api.get("products/", { params }),
  getProductDetails: (id) => api.get(`products/${id}/`),
  getProductReviews: (asin) => api.get(`reviews/product/${asin}/`),
}

export const searchService = {
  semanticSearch: (query, topK = 12) => api.post("search/", { query, top_k: topK }),
}

export const ctrService = {
  predict: (asin, userId) => api.post("predict/predict/", { product_id: asin, user_id: userId }),
  explain: (asin, userId) => api.get("explain/explain/", { params: { product_id: asin, user_id: userId } }),
}

export const recommendationService = {
  getRecommendations: (params) => api.get("recommend/", { params }),
  registerClick: (historyId) => api.post("recommend/click/", { history_id: historyId }),
}

export const aiService = {
  chat: (query, userId) => api.post("chat/", { query, user_id: userId }),
}

export const analyticsService = {
  getDashboardStats: () => api.get("dashboard/"),
}

export default api
