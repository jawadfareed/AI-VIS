import axios from "axios";
import { useAuthStore } from "../store/authStore";
import { jwtDecode } from "jwt-decode";

// Use environment variable for API URL, fallback to localhost for development
const API_BASE_URL = import.meta.env.VITE_API_URL || "http://127.0.0.1:8000/";

const api = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    "Content-Type": "application/json",
  },
  withCredentials: true,
});

api.interceptors.request.use(
  async (config) => {
    const { accessToken, isTokenExpired, refreshAuth } =
      useAuthStore.getState();

    if (accessToken && isTokenExpired()) {
      try {
        await refreshAuth();
      } catch (error) {
        useAuthStore.getState().autoLogout();
        return Promise.reject(error);
      }
    }

    const currentToken = useAuthStore.getState().accessToken;
    if (currentToken) {
      config.headers.Authorization = `Bearer ${currentToken}`;
    }

    return config;
  },
  (error) => Promise.reject(error)
);

api.interceptors.response.use(
  (response) => response,
  (error) => {
    const { logout } = useAuthStore.getState();

    if (!error.response) {
      console.error("Network Error:", error.message);
      return Promise.reject({
        message: "Network Error - Please check your internet connection",
      });
    }

    if (error.response.status === 401) {
      // Check if this is a login request - don't redirect if user is already on login page
      const isLoginRequest = error.config?.url?.includes("/auth/login/");
      const isOnLoginPage = window.location.pathname === "/login";

      // Only auto-logout and redirect if it's not a login attempt
      if (!isLoginRequest && !isOnLoginPage) {
        logout();
        window.location.href = "/login";
        return Promise.reject({
          message: "Session expired - Please login again",
        });
      }
    }

    const errorMessage =
      error.response.data?.detail ||
      error.response.data?.message ||
      "An unexpected error occurred";
    return Promise.reject({
      message: errorMessage,
      status: error.response.status,
      data: error.response.data,
    });
  }
);

api.interceptors.request.use(async (config) => {
  const token = localStorage.getItem("accessToken");

  if (token) {
    const decoded: { exp: number } = jwtDecode(token);
    if (Date.now() >= decoded.exp * 1000) {
      try {
        const { data } = await axios.post(
          "/auth/refresh/",
          {},
          {
            withCredentials: true,
          }
        );
        localStorage.setItem("accessToken", data.access);
      } catch (error) {
        localStorage.removeItem("accessToken");
        throw error;
      }
    }
    config.headers.Authorization = `Bearer ${token}`;
  }

  return config;
});

export default api;
