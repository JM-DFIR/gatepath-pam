import axios from 'axios';

const API_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000';

const api = axios.create({
  baseURL: API_URL,
  headers: {
    'Content-Type': 'application/json',
  },
});

// Add token to requests
api.interceptors.request.use((config) => {
  const token = localStorage.getItem('auth_token');
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

export const authAPI = {
  login: async (email: string, password: string) => {
    const response = await api.post('/auth/login', { email, password });
    return response.data;
  },
  
  getCurrentUser: async () => {
    const response = await api.get('/auth/me');
    return response.data;
  },
};

export const requestsAPI = {
  getAll: async () => {
    const response = await api.get('/requests');
    return response.data;
  },
  
  create: async (data: any) => {
    const response = await api.post('/requests', data);
    return response.data;
  },
};

export const sessionsAPI = {
  getActive: async () => {
    const response = await api.get('/sessions/active');
    return response.data;
  },
};

export default api;