import axios from 'axios'

const api = axios.create({
  baseURL: '/api',
  timeout: 10000,
  withCredentials: true
})

api.interceptors.response.use(
  (response) => response,
  (error) => {
    if (error.response?.status === 401) {
      localStorage.removeItem('user-store')
      window.location.href = '/login'
    }
    return Promise.reject(error)
  }
)

export const authApi = {
  login: (username, password) => 
    api.post('/auth/login', { username, password }),
  
  register: (username, password, email) => 
    api.post('/auth/register', { username, password, email }),
  
  logout: () => 
    api.post('/auth/logout'),
  
  getCurrentUser: () => 
    api.get('/auth/me'),
  
  updateUser: (data) => 
    api.put('/auth/update', data)
}

export const wordsApi = {
  getWords: (params) => 
    api.get('/words', { params }),
  
  getWord: (id) => 
    api.get(`/words/${id}`),
  
  createWord: (data) => 
    api.post('/words', data),
  
  updateWord: (id, data) => 
    api.put(`/words/${id}`, data),
  
  deleteWord: (id) => 
    api.delete(`/words/${id}`),
  
  importWords: (file) => {
    const formData = new FormData()
    formData.append('file', file)
    return api.post('/words/import', formData, {
      headers: { 'Content-Type': 'multipart/form-data' }
    })
  },
  
  exportWords: () => 
    api.get('/words/export', { responseType: 'blob' }),
  
  getCategories: () => 
    api.get('/words/categories')
}

export const studyApi = {
  getTodayWords: (mode, count) => 
    api.get('/study/today', { params: { mode, count } }),
  
  recordReview: (wordId, isCorrect, studyTime) => 
    api.post('/study/review', { word_id: wordId, is_correct: isCorrect, study_time: studyTime }),
  
  getDailyProgress: () => 
    api.get('/study/progress'),
  
  getWordCounts: () => 
    api.get('/study/counts')
}

export const statsApi = {
  getOverview: () => 
    api.get('/stats/overview'),
  
  getWordDistribution: () => 
    api.get('/stats/word-distribution'),
  
  getDailyActivity: (days) => 
    api.get(`/stats/daily-activity/${days}`),
  
  getStudyAccuracy: () => 
    api.get('/stats/study-accuracy'),
  
  getDifficultyStats: () => 
    api.get('/stats/difficulty-stats')
}

export default api
