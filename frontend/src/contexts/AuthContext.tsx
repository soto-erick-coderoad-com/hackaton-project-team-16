"use client";

import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useState,
} from "react";
import { useRouter } from "next/navigation";
import {
  User,
  AuthState,
  getStoredToken,
  getStoredUser,
  setAuth,
  clearAuth,
  isTokenExpired,
} from "@/lib/auth";
import { api } from "@/lib/api";

interface AuthContextValue extends AuthState {
  login: (email: string, password: string) => Promise<void>;
  register: (
    email: string,
    name: string,
    password: string,
    role?: string
  ) => Promise<void>;
  logout: () => void;
  isLoading: boolean;
}

const AuthContext = createContext<AuthContextValue | null>(null);

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const router = useRouter();
  const [user, setUser] = useState<User | null>(null);
  const [token, setToken] = useState<string | null>(null);
  const [isLoading, setIsLoading] = useState(true);

  // Restore session from localStorage on mount
  useEffect(() => {
    const storedToken = getStoredToken();
    const storedUser = getStoredUser();

    if (storedToken && storedUser && !isTokenExpired(storedToken)) {
      setToken(storedToken);
      setUser(storedUser);
    } else if (storedToken) {
      // Token expired — clear
      clearAuth();
    }
    setIsLoading(false);
  }, []);

  const login = useCallback(
    async (email: string, password: string) => {
      const response = await api.login(email, password);
      const userData: User = {
        id: response.user.id,
        email: response.user.email,
        name: response.user.name,
        role: response.user.role as User["role"],
      };
      setAuth(response.access_token, userData);
      setToken(response.access_token);
      setUser(userData);

      // Redirect based on role
      switch (userData.role) {
        case "admin":
          router.push("/admin");
          break;
        case "recruiter":
          router.push("/interviews");
          break;
        case "interviewed":
          router.push("/candidate");
          break;
      }
    },
    [router]
  );

  const register = useCallback(
    async (
      email: string,
      name: string,
      password: string,
      role: string = "interviewed"
    ) => {
      const response = await api.register(email, name, password, role);
      const userData: User = {
        id: response.user.id,
        email: response.user.email,
        name: response.user.name,
        role: response.user.role as User["role"],
      };
      setAuth(response.access_token, userData);
      setToken(response.access_token);
      setUser(userData);

      switch (userData.role) {
        case "admin":
          router.push("/admin");
          break;
        case "recruiter":
          router.push("/interviews");
          break;
        case "interviewed":
          router.push("/candidate");
          break;
      }
    },
    [router]
  );

  const logout = useCallback(() => {
    clearAuth();
    setToken(null);
    setUser(null);
    router.push("/login");
  }, [router]);

  return (
    <AuthContext.Provider
      value={{
        user,
        token,
        isAuthenticated: !!token && !!user,
        login,
        register,
        logout,
        isLoading,
      }}
    >
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  const context = useContext(AuthContext);
  if (!context) {
    throw new Error("useAuth must be used within an AuthProvider");
  }
  return context;
}
