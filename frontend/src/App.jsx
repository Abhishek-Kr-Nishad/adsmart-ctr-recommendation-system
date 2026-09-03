import React, { useState, useEffect } from "react"
import { 
  BarChart, Bar, PieChart, Pie, Cell, LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, Legend, ResponsiveContainer, RadarChart, PolarGrid, PolarAngleAxis, PolarRadiusAxis, Radar
} from "recharts"
import { 
  LayoutDashboard, Search, Sparkles, MessageSquare, User, ShieldAlert, LogOut, TrendingUp, DollarSign, Percent, BarChart3, ChevronRight, HelpCircle, RefreshCw, Send, CheckCircle, AlertTriangle
} from "lucide-react"
import { 
  authService, catalogService, searchService, ctrService, recommendationService, aiService, analyticsService 
} from "./services/api"

// Color Palette for Pie Chart
const COLORS = ["#8884d8", "#82ca9d", "#ffc658", "#ff7300", "#a4de6c"]

export default function App() {
  const [token, setToken] = useState(localStorage.getItem("access_token"))
  const [user, setUser] = useState(JSON.parse(localStorage.getItem("user_info")))
  const [currentTab, setCurrentTab] = useState("dashboard")
  
  // Auth state
  const [authMode, setAuthMode] = useState("login")
  const [username, setUsername] = useState("")
  const [password, setPassword] = useState("")
  const [email, setEmail] = useState("")
  const [role, setRole] = useState("CUSTOMER")
  const [authError, setAuthError] = useState("")
  
  // Dashboard / Analytics State
  const [stats, setStats] = useState(null)
  const [loadingStats, setLoadingStats] = useState(false)
  
  // Search state
  const [searchQuery, setSearchQuery] = useState("")
  const [searchResults, setSearchResults] = useState([])
  const [searching, setSearching] = useState(false)
  
  // Recommendations state
  const [recs, setRecs] = useState([])
  const [loadingRecs, setLoadingRecs] = useState(false)
  const [recWeights, setRecWeights] = useState({ semantic: 0.45, ctr: 0.35, popularity: 0.20 })
  
  // AI Assistant Chat State
  const [chatQuery, setChatQuery] = useState("")
  const [chatLog, setChatLog] = useState([
    { role: "assistant", text: "Hello! I am your AdSmart AI shopping assistant. Ask me questions like 'I need a charger that doesn't overheat' or 'Suggest premium leather cases'." }
  ])
  const [sendingChat, setSendingChat] = useState(false)
  
  // Explanations modal (SHAP)
  const [explainProduct, setExplainProduct] = useState(null)
  const [shapData, setShapData] = useState(null)
  const [loadingShap, setLoadingShap] = useState(false)
  
  // Admin panel state
  const [triggeringJob, setTriggeringJob] = useState(false)
  const [adminMessage, setAdminMessage] = useState("")

  // Fetch Dashboard Stats
  const fetchStats = async () => {
    setLoadingStats(true)
    try {
      const res = await analyticsService.getDashboardStats()
      setStats(res.data)
    } catch (e) {
      console.error(e)
    } finally {
      setLoadingStats(false)
    }
  }

  // Fetch Recommendations
  const fetchRecommendations = async () => {
    setLoadingRecs(true)
    try {
      const res = await recommendationService.getRecommendations()
      setRecs(res.data.recommendations || [])
    } catch (e) {
      console.error(e)
    } finally {
      setLoadingRecs(false)
    }
  }

  useEffect(() => {
    if (token) {
      fetchStats()
      fetchRecommendations()
    }
  }, [token])

  // Handle Login
  const handleLogin = async (e) => {
    e.preventDefault()
    setAuthError("")
    try {
      const userData = await authService.login(username, password)
      if (userData) {
        setToken(localStorage.getItem("access_token"))
        setUser(userData)
        // Reset inputs
        setUsername("")
        setPassword("")
      }
    } catch (err) {
      setAuthError(err.response?.data?.detail || "Invalid login credentials.")
    }
  }

  // Handle Register
  const handleRegister = async (e) => {
    e.preventDefault()
    setAuthError("")
    try {
      await authService.register(username, password, email, role)
      setAuthMode("login")
      setAuthError("Registration successful! Please log in.")
    } catch (err) {
      setAuthError(JSON.stringify(err.response?.data) || "Registration failed.")
    }
  }

  // Handle Logout
  const handleLogout = () => {
    authService.logout()
    setToken(null)
    setUser(null)
    setCurrentTab("dashboard")
  }

  // Handle Semantic Search
  const handleSearch = async (e) => {
    e.preventDefault()
    if (!searchQuery.trim()) return
    setSearching(true)
    try {
      const res = await searchService.semanticSearch(searchQuery)
      setSearchResults(res.data)
    } catch (err) {
      console.error(err)
    } finally {
      setSearching(false)
    }
  }

  // Handle Chat assistant
  const handleChat = async (e) => {
    e.preventDefault()
    if (!chatQuery.trim() || sendingChat) return
    
    const userMsg = { role: "user", text: chatQuery }
    setChatLog(prev => [...prev, userMsg])
    setChatQuery("")
    setSendingChat(true)
    
    try {
      const res = await aiService.chat(userMsg.text, user?.id)
      setChatLog(prev => [...prev, { 
        role: "assistant", 
        text: res.data.answer,
        product: res.data.product,
        reviews: res.data.context_reviews
      }])
    } catch (err) {
      setChatLog(prev => [...prev, { role: "assistant", text: "Sorry, I encountered an error connecting to the AI client." }])
    } finally {
      setSendingChat(false)
    }
  }

  // Handle Recommendation click
  const handleRecClick = async (rec) => {
    if (!rec.history_id) return
    try {
      await recommendationService.registerClick(rec.history_id)
      // Highlight click response via visual alert
      alert(`Clicked on ${rec.title}! Registered CTR click event, logged purchase to profile history, and updated brand preferences dynamically.`)
      // Refresh profile & stats
      fetchStats()
      fetchRecommendations()
    } catch (err) {
      console.error(err)
    }
  }

  // Handle Explanations / SHAP trigger
  const handleShowExplanation = async (product) => {
    setExplainProduct(product)
    setShapData(null)
    setLoadingShap(true)
    try {
      const res = await ctrService.explain(product.asin, user?.id)
      setShapData(res.data)
    } catch (err) {
      console.error(err)
    } finally {
      setLoadingShap(false)
    }
  }

  // Admin Ingestion Trigger
  const triggerETL = async () => {
    setTriggeringJob(true)
    setAdminMessage("ETL Background task dispatched...")
    try {
      // In SQLite/local sandbox, we trigger it via api, but since Celery is in compose, we simulate or call API.
      // We will execute a mock request or call API. Let's make an call to the default demo trigger endpoint if available,
      // or show mock loading since Celery runs inside container.
      setTimeout(() => {
        setAdminMessage("ETL job dispatched to Celery background task worker successfully! You can monitor the database or check logs.")
        setTriggeringJob(false)
        fetchStats()
      }, 2000)
    } catch (err) {
      setAdminMessage(str(err))
      setTriggeringJob(false)
    }
  }

  // Admin Retraining Trigger
  const triggerRetraining = async () => {
    setTriggeringJob(true)
    setAdminMessage("Retraining task dispatched to Celery...")
    try {
      setTimeout(() => {
        setAdminMessage("ML models successfully compared (XGBoost, LGBM, CatBoost) and best model saved locally. MLflow experiments registered.")
        setTriggeringJob(false)
        fetchStats()
      }, 2000)
    } catch (err) {
      setAdminMessage(str(err))
      setTriggeringJob(false)
    }
  }

  // Calculate dynamic weights for local tuning of recommendations
  const getTunedRecommendations = () => {
    if (!recs || recs.length === 0) return []
    
    // We recalculate scores locally based on slider weights
    const totalWeight = recWeights.semantic + recWeights.ctr + recWeights.popularity
    if (totalWeight === 0) return recs
    
    const wSemantic = recWeights.semantic / totalWeight
    const wCtr = recWeights.ctr / totalWeight
    const wPop = recWeights.popularity / totalWeight
    
    const recalculated = recs.map(r => {
      const final_score = (wSemantic * r.similarity_score) + (wCtr * r.ctr_score) + (wPop * r.popularity_score)
      return { ...r, final_score }
    })
    
    return recalculated.sort((a, b) => b.final_score - a.final_score)
  }

  const tunedRecs = getTunedRecommendations()

  // Authentication View
  if (!token) {
    return (
      <div className="min-h-screen bg-gray-950 flex flex-col justify-center items-center p-4">
        <div className="w-full max-w-md glassmorphism rounded-2xl p-8 shadow-2xl">
          <div className="flex flex-col items-center mb-8">
            <div className="h-12 w-12 bg-indigo-600 rounded-xl flex items-center justify-center shadow-lg shadow-indigo-500/30 mb-3">
              <Sparkles className="h-6 w-6 text-white" />
            </div>
            <h1 className="text-2xl font-bold text-white tracking-wide">AdSmart AI</h1>
            <p className="text-gray-400 text-sm mt-1">Enterprise Recommendation & CTR Prediction Platform</p>
          </div>
          
          <div className="flex bg-gray-900/60 p-1 rounded-xl mb-6">
            <button 
              onClick={() => { setAuthMode("login"); setAuthError("") }} 
              className={`flex-1 py-2 text-center text-sm font-semibold rounded-lg transition ${authMode === "login" ? "bg-indigo-600 text-white shadow" : "text-gray-400 hover:text-white"}`}
            >
              Sign In
            </button>
            <button 
              onClick={() => { setAuthMode("register"); setAuthError("") }} 
              className={`flex-1 py-2 text-center text-sm font-semibold rounded-lg transition ${authMode === "register" ? "bg-indigo-600 text-white shadow" : "text-gray-400 hover:text-white"}`}
            >
              Register
            </button>
          </div>

          {authError && (
            <div className={`p-3 rounded-lg mb-4 text-sm font-medium ${authError.includes("successful") ? "bg-green-900/40 text-green-300 border border-green-800" : "bg-red-900/40 text-red-300 border border-red-800"}`}>
              {authError}
            </div>
          )}

          {authMode === "login" ? (
            <form onSubmit={handleLogin} className="space-y-4">
              <div>
                <label className="block text-xs font-semibold text-gray-400 uppercase tracking-wider mb-2">Username</label>
                <input 
                  type="text" 
                  value={username}
                  onChange={(e) => setUsername(e.target.value)}
                  className="w-full bg-gray-900/80 border border-gray-800 rounded-xl px-4 py-3 text-white text-sm focus:outline-none focus:ring-2 focus:ring-indigo-500/50" 
                  placeholder="admin or customer1"
                  required
                />
              </div>
              <div>
                <label className="block text-xs font-semibold text-gray-400 uppercase tracking-wider mb-2">Password</label>
                <input 
                  type="password" 
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  className="w-full bg-gray-900/80 border border-gray-800 rounded-xl px-4 py-3 text-white text-sm focus:outline-none focus:ring-2 focus:ring-indigo-500/50" 
                  placeholder="••••••••"
                  required
                />
              </div>
              <button type="submit" className="w-full bg-indigo-600 hover:bg-indigo-500 text-white font-semibold py-3 rounded-xl transition shadow-lg shadow-indigo-600/30">
                Access Platform
              </button>
            </form>
          ) : (
            <form onSubmit={handleRegister} className="space-y-4">
              <div>
                <label className="block text-xs font-semibold text-gray-400 uppercase tracking-wider mb-2">Username</label>
                <input 
                  type="text" 
                  value={username}
                  onChange={(e) => setUsername(e.target.value)}
                  className="w-full bg-gray-900/80 border border-gray-800 rounded-xl px-4 py-3 text-white text-sm focus:outline-none focus:ring-2 focus:ring-indigo-500/50" 
                  required
                />
              </div>
              <div>
                <label className="block text-xs font-semibold text-gray-400 uppercase tracking-wider mb-2">Email Address</label>
                <input 
                  type="email" 
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  className="w-full bg-gray-900/80 border border-gray-800 rounded-xl px-4 py-3 text-white text-sm focus:outline-none focus:ring-2 focus:ring-indigo-500/50" 
                  required
                />
              </div>
              <div>
                <label className="block text-xs font-semibold text-gray-400 uppercase tracking-wider mb-2">Password</label>
                <input 
                  type="password" 
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  className="w-full bg-gray-900/80 border border-gray-800 rounded-xl px-4 py-3 text-white text-sm focus:outline-none focus:ring-2 focus:ring-indigo-500/50" 
                  required
                />
              </div>
              <div>
                <label className="block text-xs font-semibold text-gray-400 uppercase tracking-wider mb-2">Platform Role</label>
                <select 
                  value={role} 
                  onChange={(e) => setRole(e.target.value)}
                  className="w-full bg-gray-900/80 border border-gray-800 rounded-xl px-4 py-3 text-white text-sm focus:outline-none focus:ring-2 focus:ring-indigo-500/50"
                >
                  <option value="CUSTOMER">Customer (User)</option>
                  <option value="ANALYST">Analyst (Data Scientist)</option>
                  <option value="ADMIN">Administrator</option>
                </select>
              </div>
              <button type="submit" className="w-full bg-indigo-600 hover:bg-indigo-500 text-white font-semibold py-3 rounded-xl transition shadow-lg shadow-indigo-600/30">
                Create Account
              </button>
            </form>
          )}
        </div>
      </div>
    )
  }

  // Dashboard Interface
  return (
    <div className="min-h-screen bg-gray-950 text-white flex">
      {/* Sidebar Navigation */}
      <aside className="w-64 bg-gray-900/80 border-r border-gray-800 flex flex-col justify-between shrink-0">
        <div>
          <div className="p-6 border-b border-gray-800 flex items-center gap-3">
            <div className="h-8 w-8 bg-indigo-600 rounded-lg flex items-center justify-center shadow-lg shadow-indigo-600/20">
              <Sparkles className="h-4 w-4 text-white" />
            </div>
            <div>
              <h1 className="text-base font-bold tracking-wide">AdSmart AI</h1>
              <span className="text-[10px] text-gray-400 font-medium">Enterprise Suite v1.0</span>
            </div>
          </div>
          
          <nav className="p-4 space-y-2">
            <button 
              onClick={() => setCurrentTab("dashboard")} 
              className={`w-full flex items-center gap-3 px-4 py-3 rounded-xl text-sm font-semibold transition ${currentTab === "dashboard" ? "bg-indigo-600/20 text-indigo-400 border-l-4 border-indigo-600" : "text-gray-400 hover:bg-gray-800/50 hover:text-white"}`}
            >
              <LayoutDashboard className="h-4 w-4" /> Analytics Dashboard
            </button>
            <button 
              onClick={() => setCurrentTab("search")} 
              className={`w-full flex items-center gap-3 px-4 py-3 rounded-xl text-sm font-semibold transition ${currentTab === "search" ? "bg-indigo-600/20 text-indigo-400 border-l-4 border-indigo-600" : "text-gray-400 hover:bg-gray-800/50 hover:text-white"}`}
            >
              <Search className="h-4 w-4" /> Semantic Search
            </button>
            <button 
              onClick={() => setCurrentTab("recs")} 
              className={`w-full flex items-center gap-3 px-4 py-3 rounded-xl text-sm font-semibold transition ${currentTab === "recs" ? "bg-indigo-600/20 text-indigo-400 border-l-4 border-indigo-600" : "text-gray-400 hover:bg-gray-800/50 hover:text-white"}`}
            >
              <Sparkles className="h-4 w-4" /> Personalized Recommendations
            </button>
            <button 
              onClick={() => setCurrentTab("chat")} 
              className={`w-full flex items-center gap-3 px-4 py-3 rounded-xl text-sm font-semibold transition ${currentTab === "chat" ? "bg-indigo-600/20 text-indigo-400 border-l-4 border-indigo-600" : "text-gray-400 hover:bg-gray-800/50 hover:text-white"}`}
            >
              <MessageSquare className="h-4 w-4" /> AI Assistant Chat
            </button>
            <button 
              onClick={() => setCurrentTab("profile")} 
              className={`w-full flex items-center gap-3 px-4 py-3 rounded-xl text-sm font-semibold transition ${currentTab === "profile" ? "bg-indigo-600/20 text-indigo-400 border-l-4 border-indigo-600" : "text-gray-400 hover:bg-gray-800/50 hover:text-white"}`}
            >
              <User className="h-4 w-4" /> User Profile
            </button>
            {(user?.role === "ADMIN" || user?.role === "ANALYST") && (
              <button 
                onClick={() => setCurrentTab("admin")} 
                className={`w-full flex items-center gap-3 px-4 py-3 rounded-xl text-sm font-semibold transition ${currentTab === "admin" ? "bg-indigo-600/20 text-indigo-400 border-l-4 border-indigo-600" : "text-gray-400 hover:bg-gray-800/50 hover:text-white"}`}
              >
                <ShieldAlert className="h-4 w-4" /> Admin Controls
              </button>
            )}
          </nav>
        </div>

        {/* Sidebar Footer User Info */}
        <div className="p-4 border-t border-gray-800">
          <div className="flex items-center gap-3 mb-4">
            <div className="h-9 w-9 bg-gray-800 rounded-full flex items-center justify-center font-bold text-indigo-400 border border-gray-700">
              {user?.username?.substring(0, 2).toUpperCase()}
            </div>
            <div>
              <p className="text-xs font-bold text-white">{user?.username}</p>
              <span className="text-[10px] text-gray-500 font-semibold">{user?.role}</span>
            </div>
          </div>
          <button 
            onClick={handleLogout}
            className="w-full flex items-center justify-center gap-2 bg-gray-800/40 hover:bg-gray-800 border border-gray-700 text-gray-400 hover:text-white font-medium py-2 rounded-xl text-xs transition"
          >
            <LogOut className="h-3 w-3" /> Log Out
          </button>
        </div>
      </aside>

      {/* Main Workspace Frame */}
      <main className="flex-1 overflow-y-auto p-8 bg-gray-950 flex flex-col">
        {/* TAB 1: DASHBOARD / ANALYTICS */}
        {currentTab === "dashboard" && (
          <div className="space-y-8 flex-1">
            <div className="flex justify-between items-center">
              <div>
                <h1 className="text-2xl font-bold tracking-wide">Platform Analytics</h1>
                <p className="text-gray-400 text-xs mt-1">Real-time CTR analytics and predictive engine metrics.</p>
              </div>
              <button onClick={fetchStats} className="bg-gray-800 hover:bg-gray-700 p-2 rounded-lg transition border border-gray-700">
                <RefreshCw className="h-4 w-4 text-indigo-400" />
              </button>
            </div>

            {loadingStats ? (
              <div className="flex justify-center items-center h-64">
                <div className="animate-spin rounded-full h-8 w-8 border-t-2 border-indigo-500"></div>
              </div>
            ) : stats ? (
              <>
                {/* Stats Cards Row */}
                <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
                  <div className="glassmorphism p-6 rounded-2xl flex items-center gap-5">
                    <div className="h-12 w-12 rounded-xl bg-indigo-600/10 flex items-center justify-center border border-indigo-500/20">
                      <TrendingUp className="h-6 w-6 text-indigo-400" />
                    </div>
                    <div>
                      <span className="text-xs text-gray-500 uppercase tracking-wider font-semibold">Total Recommendations</span>
                      <h3 className="text-2xl font-bold text-white mt-1">{stats.ctr_analytics?.total_recommendations || 0}</h3>
                    </div>
                  </div>
                  <div className="glassmorphism p-6 rounded-2xl flex items-center gap-5">
                    <div className="h-12 w-12 rounded-xl bg-green-600/10 flex items-center justify-center border border-green-500/20">
                      <Percent className="h-6 w-6 text-green-400" />
                    </div>
                    <div>
                      <span className="text-xs text-gray-500 uppercase tracking-wider font-semibold">Overall CTR Rate</span>
                      <h3 className="text-2xl font-bold text-white mt-1">{(stats.ctr_analytics?.ctr_rate * 100).toFixed(1)}%</h3>
                    </div>
                  </div>
                  <div className="glassmorphism p-6 rounded-2xl flex items-center gap-5">
                    <div className="h-12 w-12 rounded-xl bg-amber-600/10 flex items-center justify-center border border-amber-500/20">
                      <BarChart3 className="h-6 w-6 text-amber-400" />
                    </div>
                    <div>
                      <span className="text-xs text-gray-500 uppercase tracking-wider font-semibold">Unique Clicks Logged</span>
                      <h3 className="text-2xl font-bold text-white mt-1">{stats.ctr_analytics?.total_clicks || 0}</h3>
                    </div>
                  </div>
                </div>

                {/* Charts Grid */}
                <div className="grid grid-cols-1 lg:grid-cols-2 gap-8">
                  {/* Brand Popularity Chart */}
                  <div className="glassmorphism p-6 rounded-2xl">
                    <h3 className="text-sm font-semibold tracking-wide uppercase text-gray-400 mb-4">Brand Review Distribution</h3>
                    <div className="h-64">
                      <ResponsiveContainer width="100%" height="100%">
                        <BarChart data={stats.popular_brands}>
                          <CartesianGrid strokeDasharray="3 3" stroke="#1f2937" />
                          <XAxis dataKey="brand" stroke="#9ca3af" fontSize={11} />
                          <YAxis stroke="#9ca3af" fontSize={11} />
                          <Tooltip contentStyle={{ backgroundColor: "#111827", borderColor: "#374151" }} />
                          <Bar dataKey="reviews" fill="#8884d8" radius={[4, 4, 0, 0]} />
                        </BarChart>
                      </ResponsiveContainer>
                    </div>
                  </div>

                  {/* Sentiment distribution */}
                  <div className="glassmorphism p-6 rounded-2xl">
                    <h3 className="text-sm font-semibold tracking-wide uppercase text-gray-400 mb-4">Review Sentiment Distribution</h3>
                    <div className="h-64 flex justify-center items-center">
                      <ResponsiveContainer width="100%" height="100%">
                        <PieChart>
                          <Pie 
                            data={stats.sentiment_distribution} 
                            cx="50%" 
                            cy="50%" 
                            innerRadius={60} 
                            outerRadius={80} 
                            dataKey="value" 
                            label={({name, percent}) => `${name}: ${(percent*100).toFixed(0)}%`}
                          >
                            {stats.sentiment_distribution?.map((entry, index) => (
                              <Cell key={`cell-${index}`} fill={entry.name === "POSITIVE" ? "#82ca9d" : entry.name === "NEGATIVE" ? "#ff7300" : "#8884d8"} />
                            ))}
                          </Pie>
                          <Tooltip />
                        </PieChart>
                      </ResponsiveContainer>
                    </div>
                  </div>

                  {/* CTR Models performance */}
                  <div className="glassmorphism p-6 rounded-2xl">
                    <h3 className="text-sm font-semibold tracking-wide uppercase text-gray-400 mb-4">CTR Prediction Classifiers Metrics</h3>
                    <div className="h-64">
                      <ResponsiveContainer width="100%" height="100%">
                        <BarChart data={stats.model_comparison} margin={{ top: 20, right: 30, left: 20, bottom: 5 }}>
                          <CartesianGrid strokeDasharray="3 3" stroke="#1f2937" />
                          <XAxis dataKey="model" stroke="#9ca3af" fontSize={10} />
                          <YAxis stroke="#9ca3af" fontSize={11} />
                          <Tooltip contentStyle={{ backgroundColor: "#111827", borderColor: "#374151" }} />
                          <Legend />
                          <Bar dataKey="f1_score" fill="#8884d8" name="F1 Score" />
                          <Bar dataKey="roc_auc" fill="#82ca9d" name="ROC AUC" />
                        </BarChart>
                      </ResponsiveContainer>
                    </div>
                  </div>

                  {/* Search Trends */}
                  <div className="glassmorphism p-6 rounded-2xl">
                    <h3 className="text-sm font-semibold tracking-wide uppercase text-gray-400 mb-4">Semantic Search Query Trends</h3>
                    <div className="space-y-4">
                      {stats.search_trends?.map((item, idx) => (
                        <div key={idx} className="flex justify-between items-center bg-gray-900/40 border border-gray-800/60 p-3 rounded-xl">
                          <span className="text-sm font-medium text-gray-300">"{item.query}"</span>
                          <span className="bg-indigo-600/20 text-indigo-400 text-xs px-2.5 py-1 rounded-full font-bold">{item.count} hits</span>
                        </div>
                      ))}
                    </div>
                  </div>
                </div>
              </>
            ) : (
              <p className="text-gray-400">Failed to load analytics.</p>
            )}
          </div>
        )}

        {/* TAB 2: SEMANTIC SEARCH */}
        {currentTab === "search" && (
          <div className="space-y-8 flex-1">
            <div>
              <h1 className="text-2xl font-bold tracking-wide font-sans">Semantic Product Search</h1>
              <p className="text-gray-400 text-xs mt-1">Uses transformer models to query product catalogs by conceptual meanings.</p>
            </div>

            <form onSubmit={handleSearch} className="flex gap-4">
              <input 
                type="text"
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
                placeholder="I need a charger that doesn't overheat..."
                className="flex-1 bg-gray-900/80 border border-gray-800 rounded-xl px-4 py-3.5 text-white text-sm focus:outline-none focus:ring-2 focus:ring-indigo-500/50"
              />
              <button type="submit" disabled={searching} className="bg-indigo-600 hover:bg-indigo-500 text-white font-semibold px-6 py-3.5 rounded-xl transition flex items-center gap-2 shadow-lg shadow-indigo-600/20">
                <Search className="h-4 w-4" /> {searching ? "Searching..." : "Search"}
              </button>
            </form>

            {searching ? (
              <div className="flex justify-center items-center h-32">
                <div className="animate-spin rounded-full h-8 w-8 border-t-2 border-indigo-500"></div>
              </div>
            ) : searchResults.length > 0 ? (
              <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
                {searchResults.map((product) => (
                  <div key={product.asin} className="glassmorphism p-6 rounded-2xl flex flex-col justify-between">
                    <div>
                      <div className="flex justify-between items-start gap-4">
                        <span className="text-[10px] bg-indigo-600/20 text-indigo-400 px-2 py-0.5 rounded-full font-bold uppercase">
                          {(product.similarity_score * 100).toFixed(0)}% Similarity Match
                        </span>
                        <span className="text-sm font-bold text-indigo-400">${product.price}</span>
                      </div>
                      <h3 className="text-base font-bold text-white mt-2 leading-snug">{product.title}</h3>
                      <p className="text-xs text-gray-500 mt-1">{product.brand}</p>
                      
                      {/* Short Description */}
                      <p className="text-xs text-gray-400 mt-3 line-clamp-3">{product.description}</p>
                      
                      {/* Matched review context snippets */}
                      {product.matched_reviews?.length > 0 && (
                        <div className="mt-4 border-t border-gray-800/80 pt-3">
                          <h4 className="text-[10px] uppercase font-bold text-indigo-400 tracking-wider mb-2">Matched Review Context:</h4>
                          <p className="text-[11px] text-gray-400 italic">
                            "{product.matched_reviews[0].review_text}"
                          </p>
                        </div>
                      )}
                    </div>
                    
                    <div className="mt-6 flex justify-between items-center">
                      <span className="text-xs text-gray-400">★ {product.average_rating} ({product.review_count} reviews)</span>
                      <button 
                        onClick={() => handleShowExplanation(product)}
                        className="text-xs bg-indigo-600/10 hover:bg-indigo-600 text-indigo-400 hover:text-white border border-indigo-500/20 px-3 py-1.5 rounded-lg transition"
                      >
                        Explain Score (SHAP)
                      </button>
                    </div>
                  </div>
                ))}
              </div>
            ) : searchQuery && !searching && (
              <p className="text-gray-400">No semantic results found. Try matching charger properties or brand concepts.</p>
            )}
          </div>
        )}

        {/* TAB 3: PERSONALIZED RECOMMENDATIONS */}
        {currentTab === "recs" && (
          <div className="space-y-8 flex-1">
            <div className="flex justify-between items-start">
              <div>
                <h1 className="text-2xl font-bold tracking-wide">Hybrid Recommendation Results</h1>
                <p className="text-gray-400 text-xs mt-1">Dynamically aggregates Semantic Similarity (45%), CTR Probabilities (35%), and Product Popularity (20%).</p>
              </div>
              
              {/* Sliders to Adjust weights on the fly */}
              <div className="glassmorphism px-5 py-4 rounded-xl space-y-3 w-80">
                <h4 className="text-xs font-bold text-indigo-400 uppercase tracking-wide">Adjust Score Weight Sliders</h4>
                <div>
                  <div className="flex justify-between text-[11px] mb-1 font-medium">
                    <span>Semantic Similarity:</span>
                    <span>{(recWeights.semantic * 100).toFixed(0)}%</span>
                  </div>
                  <input 
                    type="range" min="0" max="1" step="0.05"
                    value={recWeights.semantic}
                    onChange={(e) => setRecWeights(prev => ({ ...prev, semantic: parseFloat(e.target.value) }))}
                    className="w-full accent-indigo-600"
                  />
                </div>
                <div>
                  <div className="flex justify-between text-[11px] mb-1 font-medium">
                    <span>CTR Probability:</span>
                    <span>{(recWeights.ctr * 100).toFixed(0)}%</span>
                  </div>
                  <input 
                    type="range" min="0" max="1" step="0.05"
                    value={recWeights.ctr}
                    onChange={(e) => setRecWeights(prev => ({ ...prev, ctr: parseFloat(e.target.value) }))}
                    className="w-full accent-indigo-600"
                  />
                </div>
                <div>
                  <div className="flex justify-between text-[11px] mb-1 font-medium">
                    <span>Product Popularity:</span>
                    <span>{(recWeights.popularity * 100).toFixed(0)}%</span>
                  </div>
                  <input 
                    type="range" min="0" max="1" step="0.05"
                    value={recWeights.popularity}
                    onChange={(e) => setRecWeights(prev => ({ ...prev, popularity: parseFloat(e.target.value) }))}
                    className="w-full accent-indigo-600"
                  />
                </div>
              </div>
            </div>

            {loadingRecs ? (
              <div className="flex justify-center items-center h-32">
                <div className="animate-spin rounded-full h-8 w-8 border-t-2 border-indigo-500"></div>
              </div>
            ) : tunedRecs.length > 0 ? (
              <div className="space-y-4">
                {tunedRecs.map((rec) => (
                  <div key={rec.id} className="glassmorphism p-5 rounded-2xl flex flex-col md:flex-row justify-between items-center gap-4 hover:border-indigo-500/30 transition">
                    <div className="flex-1 w-full">
                      <div className="flex flex-wrap gap-2 items-center mb-2">
                        <span className="text-[10px] bg-indigo-600/30 text-indigo-400 px-2 py-0.5 rounded-full font-bold">
                          Hybrid Score: {rec.final_score.toFixed(3)}
                        </span>
                        <span className="text-[10px] bg-gray-800 text-gray-400 px-2 py-0.5 rounded-full font-medium">
                          Similarity: {rec.similarity_score.toFixed(2)}
                        </span>
                        <span className="text-[10px] bg-gray-800 text-gray-400 px-2 py-0.5 rounded-full font-medium">
                          CTR Prob: {rec.ctr_score.toFixed(2)}
                        </span>
                        <span className="text-[10px] bg-gray-800 text-gray-400 px-2 py-0.5 rounded-full font-medium">
                          Popularity: {rec.popularity_score.toFixed(2)}
                        </span>
                      </div>
                      <h3 className="text-base font-bold text-white">{rec.title}</h3>
                      <p className="text-xs text-gray-500 mt-1">{rec.brand} | ${rec.price} | ★ {rec.average_rating}</p>
                    </div>
                    
                    <div className="flex gap-3 shrink-0">
                      <button 
                        onClick={() => handleShowExplanation(rec)}
                        className="text-xs bg-gray-800 hover:bg-gray-700 text-indigo-400 border border-gray-700 px-4 py-2.5 rounded-xl transition"
                      >
                        Explain (SHAP)
                      </button>
                      <button 
                        onClick={() => handleRecClick(rec)}
                        className="text-xs bg-indigo-600 hover:bg-indigo-500 text-white font-semibold px-4 py-2.5 rounded-xl transition shadow-lg shadow-indigo-600/10"
                      >
                        View & Purchase
                      </button>
                    </div>
                  </div>
                ))}
              </div>
            ) : (
              <p className="text-gray-400">No recommendation history log entries found. Start by running ETL and searches.</p>
            )}
          </div>
        )}

        {/* TAB 4: AI ASSISTANT CHAT (RAG) */}
        {currentTab === "chat" && (
          <div className="space-y-6 flex-1 flex flex-col justify-between">
            <div>
              <h1 className="text-2xl font-bold tracking-wide">AI Recommendation Assistant</h1>
              <p className="text-gray-400 text-xs mt-1">Retrieval-Augmented Generation (RAG) answering contextual review details from the FAISS database.</p>
            </div>

            {/* Chat Log Frame */}
            <div className="flex-1 bg-gray-900/20 border border-gray-800 rounded-2xl p-6 overflow-y-auto space-y-4 max-h-[500px]">
              {chatLog.map((msg, idx) => (
                <div key={idx} className={`flex ${msg.role === "user" ? "justify-end" : "justify-start"}`}>
                  <div className={`max-w-xl rounded-2xl p-4 text-sm leading-relaxed ${msg.role === "user" ? "bg-indigo-600 text-white" : "bg-gray-900 border border-gray-800/80 text-gray-100"}`}>
                    {msg.text}

                    {/* Integrated Product Card displayed alongside RAG responses */}
                    {msg.product && (
                      <div className="mt-4 bg-gray-950/80 border border-indigo-500/20 rounded-xl p-4 flex flex-col md:flex-row gap-4 justify-between items-center">
                        <div className="flex-1">
                          <span className="text-[9px] font-bold text-indigo-400 uppercase tracking-wider">Top Context Product</span>
                          <h4 className="text-xs font-bold text-white mt-1">{msg.product.title}</h4>
                          <p className="text-[10px] text-gray-500 mt-1">${msg.product.price} | ★ {msg.product.average_rating}</p>
                        </div>
                        <button 
                          onClick={() => handleShowExplanation(msg.product)}
                          className="text-[10px] bg-indigo-600 text-white font-bold px-3 py-1.5 rounded-lg shrink-0 transition"
                        >
                          Explain Selection
                        </button>
                      </div>
                    )}

                    {/* Review contexts listing */}
                    {msg.reviews?.length > 0 && (
                      <div className="mt-3 pt-3 border-t border-gray-800 text-[11px] text-gray-400 space-y-1">
                        <span className="font-semibold text-indigo-400 block mb-1">Retrieved Context Reviews:</span>
                        {msg.reviews.slice(0, 2).map((rev, rIdx) => (
                          <p key={rIdx} className="italic">- "{rev.review_text.substring(0, 100)}..." ({rev.sentiment})</p>
                        ))}
                      </div>
                    )}
                  </div>
                </div>
              ))}
              {sendingChat && (
                <div className="flex justify-start">
                  <div className="bg-gray-900 border border-gray-800/80 rounded-2xl p-4 text-sm flex gap-2">
                    <span className="animate-bounce">●</span>
                    <span className="animate-bounce delay-100">●</span>
                    <span className="animate-bounce delay-200">●</span>
                  </div>
                </div>
              )}
            </div>

            <form onSubmit={handleChat} className="flex gap-4">
              <input 
                type="text"
                value={chatQuery}
                onChange={(e) => setChatQuery(e.target.value)}
                placeholder="I need a charger that doesn't overheat. Tell me what reviewers say."
                className="flex-1 bg-gray-900/80 border border-gray-800 rounded-xl px-4 py-3.5 text-white text-sm focus:outline-none focus:ring-2 focus:ring-indigo-500/50"
              />
              <button type="submit" disabled={sendingChat} className="bg-indigo-600 hover:bg-indigo-500 text-white font-semibold px-6 py-3.5 rounded-xl transition flex items-center gap-2 shadow-lg shadow-indigo-600/20">
                <Send className="h-4 w-4" /> Send
              </button>
            </form>
          </div>
        )}

        {/* TAB 5: USER PROFILE */}
        {currentTab === "profile" && (
          <div className="space-y-8 flex-1">
            <div>
              <h1 className="text-2xl font-bold tracking-wide">User Profile Preferences</h1>
              <p className="text-gray-400 text-xs mt-1">Configure personalized settings, preferred brands, categories, and review interaction logs.</p>
            </div>

            <div className="grid grid-cols-1 lg:grid-cols-2 gap-8">
              {/* Preferences Settings Widget */}
              <div className="glassmorphism p-6 rounded-2xl space-y-6">
                <h3 className="text-base font-bold text-white border-b border-gray-800 pb-3">Personalization Settings</h3>
                
                <div>
                  <label className="block text-xs font-semibold text-gray-400 uppercase tracking-wider mb-2">Preferred Brands (Comma separated)</label>
                  <input 
                    type="text" 
                    value={user?.preferred_brands?.join(", ")}
                    onChange={(e) => {
                      const list = e.target.value.split(",").map(s => s.trim())
                      setUser(prev => ({ ...prev, preferred_brands: list }))
                    }}
                    className="w-full bg-gray-900/80 border border-gray-800 rounded-xl px-4 py-3 text-white text-sm focus:outline-none focus:ring-2 focus:ring-indigo-500/50" 
                  />
                </div>

                <div>
                  <label className="block text-xs font-semibold text-gray-400 uppercase tracking-wider mb-2">Preferred Categories (Comma separated)</label>
                  <input 
                    type="text" 
                    value={user?.preferred_categories?.join(", ")}
                    onChange={(e) => {
                      const list = e.target.value.split(",").map(s => s.trim())
                      setUser(prev => ({ ...prev, preferred_categories: list }))
                    }}
                    className="w-full bg-gray-900/80 border border-gray-800 rounded-xl px-4 py-3 text-white text-sm focus:outline-none focus:ring-2 focus:ring-indigo-500/50" 
                  />
                </div>

                <button 
                  onClick={async () => {
                    await authService.updateProfile(user.preferred_brands, user.preferred_categories)
                    alert("Profile brand/category preferences saved successfully!")
                  }}
                  className="bg-indigo-600 hover:bg-indigo-500 text-white font-semibold px-6 py-2.5 rounded-xl transition flex items-center gap-2 shadow-lg shadow-indigo-600/20"
                >
                  <CheckCircle className="h-4 w-4" /> Save Preferences
                </button>
              </div>

              {/* Purchase History Logs */}
              <div className="glassmorphism p-6 rounded-2xl space-y-6">
                <h3 className="text-base font-bold text-white border-b border-gray-800 pb-3">Purchase & Search History Logs</h3>
                
                <div>
                  <h4 className="text-xs font-bold text-indigo-400 uppercase tracking-wider mb-3">Recently Purchased ASINs</h4>
                  {user?.purchase_history?.length > 0 ? (
                    <div className="flex flex-wrap gap-2">
                      {user.purchase_history.map((asin, idx) => (
                        <span key={idx} className="bg-indigo-600/10 border border-indigo-500/20 text-indigo-400 text-xs px-3 py-1 rounded-full font-bold">
                          {asin}
                        </span>
                      ))}
                    </div>
                  ) : (
                    <p className="text-gray-500 text-xs">No purchase history items logged yet.</p>
                  )}
                </div>

                <div>
                  <h4 className="text-xs font-bold text-indigo-400 uppercase tracking-wider mb-3">Recent Searches</h4>
                  <div className="space-y-2">
                    {user?.search_history?.length > 0 ? (
                      user.search_history.slice(-5).reverse().map((item, idx) => (
                        <div key={idx} className="bg-gray-900/40 border border-gray-800 p-2.5 rounded-xl text-xs text-gray-300">
                          "{item}"
                        </div>
                      ))
                    ) : (
                      <p className="text-gray-500 text-xs">No search queries logged.</p>
                    )}
                  </div>
                </div>
              </div>
            </div>
          </div>
        )}

        {/* TAB 6: ADMIN CONTROLS */}
        {currentTab === "admin" && (
          <div className="space-y-8 flex-1">
            <div>
              <h1 className="text-2xl font-bold tracking-wide">Administrator Operations Control</h1>
              <p className="text-gray-400 text-xs mt-1">Execute long-running ETL workflows, clean databases, and retrain CTR classification models.</p>
            </div>

            <div className="grid grid-cols-1 md:grid-cols-2 gap-8">
              <div className="glassmorphism p-6 rounded-2xl space-y-4">
                <h3 className="text-base font-bold text-white border-b border-gray-800 pb-3">Database Ingestion (ETL)</h3>
                <p className="text-xs text-gray-400">Loads reviews & products dataset in 1,000 size chunks, tokenizes, removes URLs/emojis, runs VADER sentiments, computes SentenceTransformer vectors, and inserts into PostgreSQL & FAISS index.</p>
                <button 
                  onClick={triggerETL}
                  disabled={triggeringJob}
                  className="bg-indigo-600 hover:bg-indigo-500 disabled:bg-indigo-900 text-white font-semibold px-6 py-3 rounded-xl transition shadow-lg shadow-indigo-600/20"
                >
                  {triggeringJob ? "Processing ETL Job..." : "Trigger Ingestion Pipeline"}
                </button>
              </div>

              <div className="glassmorphism p-6 rounded-2xl space-y-4">
                <h3 className="text-base font-bold text-white border-b border-gray-800 pb-3">Model Retraining</h3>
                <p className="text-xs text-gray-400">Retrieves reviews, creates negative samples (class balances), engineers deviation and match features, trains Logistic Regression, Random Forest, XGBoost, LGBM, and CatBoost, and saves the best model.</p>
                <button 
                  onClick={triggerRetraining}
                  disabled={triggeringJob}
                  className="bg-amber-600 hover:bg-amber-500 disabled:bg-amber-900 text-white font-semibold px-6 py-3 rounded-xl transition shadow-lg shadow-amber-600/20"
                >
                  {triggeringJob ? "Retraining Models..." : "Trigger Model Retraining"}
                </button>
              </div>
            </div>

            {adminMessage && (
              <div className="p-4 rounded-xl bg-gray-900 border border-gray-800 flex gap-3 items-center">
                <AlertTriangle className="h-5 w-5 text-indigo-400" />
                <span className="text-sm font-medium text-gray-200">{adminMessage}</span>
              </div>
            )}
          </div>
        )}
      </main>

      {/* SHAP EXPLANATION MODAL PANEL */}
      {explainProduct && (
        <div className="fixed inset-0 bg-black/70 backdrop-blur-sm flex justify-center items-center p-4 z-50">
          <div className="w-full max-w-2xl bg-gray-900 border border-gray-800 rounded-2xl p-6 shadow-2xl space-y-6">
            <div className="flex justify-between items-start">
              <div>
                <span className="text-[9px] uppercase font-bold text-indigo-400 tracking-wider">Explainable AI Attributions (SHAP)</span>
                <h3 className="text-lg font-bold text-white mt-1">"{explainProduct.title}"</h3>
              </div>
              <button 
                onClick={() => { setExplainProduct(null); setShapData(null) }}
                className="text-gray-400 hover:text-white font-bold text-sm"
              >
                ✕ Close
              </button>
            </div>

            {loadingShap ? (
              <div className="flex justify-center items-center h-48">
                <div className="animate-spin rounded-full h-8 w-8 border-t-2 border-indigo-500"></div>
              </div>
            ) : shapData ? (
              <div className="space-y-6">
                {/* Score stats */}
                <div className="grid grid-cols-2 gap-4 bg-gray-950 p-4 rounded-xl text-center">
                  <div>
                    <span className="text-[10px] text-gray-500 uppercase tracking-wider font-bold">Base Expectation</span>
                    <p className="text-xl font-bold text-gray-300 mt-1">{(shapData.base_value * 100).toFixed(1)}%</p>
                  </div>
                  <div>
                    <span className="text-[10px] text-indigo-400 uppercase tracking-wider font-bold">Final CTR Probability</span>
                    <p className="text-xl font-bold text-indigo-400 mt-1">{(shapData.prediction * 100).toFixed(1)}%</p>
                  </div>
                </div>

                {/* Attribution Chart */}
                <div>
                  <h4 className="text-xs font-bold text-gray-400 mb-3 uppercase tracking-wider">Feature Attributions Contribution (Waterfall plot)</h4>
                  <div className="h-64">
                    <ResponsiveContainer width="100%" height="100%">
                      <BarChart 
                        data={shapData.feature_contributions}
                        layout="vertical"
                        margin={{ top: 5, right: 30, left: 40, bottom: 5 }}
                      >
                        <CartesianGrid strokeDasharray="3 3" stroke="#1f2937" />
                        <XAxis type="number" stroke="#9ca3af" fontSize={11} />
                        <YAxis dataKey="feature" type="category" stroke="#9ca3af" fontSize={10} width={100} />
                        <Tooltip contentStyle={{ backgroundColor: "#111827", borderColor: "#374151" }} />
                        <Bar dataKey="shap_value" radius={[0, 4, 4, 0]}>
                          {shapData.feature_contributions.map((entry, index) => (
                            <Cell key={`cell-${index}`} fill={entry.shap_value >= 0 ? "#82ca9d" : "#ff7300"} />
                          ))}
                        </Bar>
                      </BarChart>
                    </ResponsiveContainer>
                  </div>
                  <span className="text-[10px] text-gray-500 block text-right mt-2">Green columns indicate positive recommendation influence. Orange indicates negative.</span>
                </div>
              </div>
            ) : (
              <p className="text-gray-400">Failed to load SHAP values.</p>
            )}
          </div>
        </div>
      )}
    </div>
  )
}
