import axios from 'axios';

const API_BASE_URL = 'http://localhost:5002';

// Create axios instance
const api = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    'Content-Type': 'application/json',
  },
  timeout: 10000, // 10 second timeout
});

// Add JWT token to requests
api.interceptors.request.use((config) => {
  const token = localStorage.getItem('token');
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

// Response interceptor for error handling
api.interceptors.response.use(
  (response) => response,
  (error) => {
    if (error.response?.status === 401) {
      localStorage.removeItem('token');
      window.location.href = '/login';
    }
    return Promise.reject(error);
  }
);

// Authentication API
export const authAPI = {
  register: (userData) => api.post('/auth/register', userData),
  login: (credentials) => api.post('/auth/login', credentials),
  getRole: () => api.get('/auth/role'),
  getProfile: () => api.get('/user/profile'),
  updateProfile: (data) => api.put('/user/profile', data),
  uploadProfilePicture: (imageData) => {
    // imageData can be either FormData or {image_data: base64, extension: ext}
    if (imageData instanceof FormData) {
      // Handle FormData
      const uploadApi = axios.create({
        baseURL: API_BASE_URL,
        timeout: 10000,
      });
      
      const token = localStorage.getItem('token');
      if (token) {
        uploadApi.defaults.headers.common.Authorization = `Bearer ${token}`;
      }
      
      return uploadApi.post('/user/profile/picture', imageData, {
        headers: {
          'Content-Type': 'multipart/form-data'
        }
      });
    } else {
      // Handle JSON (base64)
      return api.post('/user/profile/picture', imageData);
    }
  },
};

// ISL Conversion API (CORE FEATURE)
export const convertAPI = {
  textToSign: (data) => api.post('/convert/text-to-sign', data),
  signToText: (data) => api.post('/convert/sign-to-text', data),
  speechToSign: (data) => api.post('/convert/speech-to-sign', data),
};

// Learning & Practice API
export const learningAPI = {
  // Alphabet & Numbers
  getAlphabetList: () => api.get('/alphabet/list'),
  getCharacterData: (character) => api.get(`/alphabet/${character}`),
  submitWritingPractice: (data) => api.post('/writing/practice', data),
  
  // Vocabulary & Sentences
  getVocabularyByLetter: (letter) => api.get(`/vocabulary/${letter}`),
  getSentencesByLevel: (level) => api.get(`/sentences/${level}`),
  submitSentencePractice: (data) => api.post('/practice/sentence', data),
  
  // STEM Learning
  getSTEMModules: () => api.get('/stem/modules'),
  getSTEMLesson: (lessonId) => api.get(`/stem/lesson/${lessonId}`),
  getSTEMQuestions: (lessonId) => api.get(`/stem/questions/${lessonId}`),
};

// Videos & Content API
export const contentAPI = {
  getVideos: (category = null) => api.get('/videos', { params: category ? { category } : {} }),
  getVideo: (videoId) => api.get(`/videos/${videoId}`),
  createVideo: (data) => api.post('/videos', data),
  
  // ISL Images & Signs
  getISLImage: (sign) => api.get(`/api/isl-images/${sign}`),
  getAvailableSigns: () => api.get('/api/isl-data/available-signs'),
};

// Practice & Progress API
export const practiceAPI = {
  submitPractice: (data) => api.post('/practice/submit', data),
  getPracticeScores: () => api.get('/practice/score'),
  
  // User Progress
  getUserProgress: () => api.get('/user/progress'),
  markChapterComplete: (data) => api.post('/user/progress/chapter', data),
  
  // Analytics & Reports
  getProgressOverview: () => api.get('/progress/overview'),
  getLessonProgress: (lessonId) => api.get(`/progress/lesson/${lessonId}`),
  getVisualReports: (type = 'all') => api.get('/reports/visual', { params: { type } }),
  
  // User Analytics (NEW)
  getUserAnalytics: () => api.get('/user/analytics'),
  getWeeklyChartData: () => api.get('/user/weekly-chart'),
};

// System & Utility API
export const systemAPI = {
  healthCheck: () => api.get('/health'),
  submitFeedback: (data) => api.post('/feedback', data),
  getAllUsers: () => api.get('/users/all'),
  testConnection: () => api.get('/test'),
};

// Helper functions for common operations
export const apiHelpers = {
  // Check if user is authenticated
  isAuthenticated: () => {
    return !!localStorage.getItem('token');
  },
  
  // Get user token
  getToken: () => {
    return localStorage.getItem('token');
  },
  
  // Set user token
  setToken: (token) => {
    localStorage.setItem('token', token);
  },
  
  // Remove user token
  removeToken: () => {
    localStorage.removeItem('token');
  },
  
  // Convert image to base64 for API
  imageToBase64: (file) => {
    return new Promise((resolve, reject) => {
      const reader = new FileReader();
      reader.readAsDataURL(file);
      reader.onload = () => resolve(reader.result);
      reader.onerror = error => reject(error);
    });
  },
  
  // Handle API errors
  handleError: (error) => {
    if (error.response) {
      return error.response.data.error || 'Server error occurred';
    } else if (error.request) {
      return 'Network error - please check your connection';
    } else {
      return 'An unexpected error occurred';
    }
  }
};

export default api;