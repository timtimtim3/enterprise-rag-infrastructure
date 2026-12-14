import {
  createContext,
  useState,
  useEffect,
  useCallback,
  type ReactNode,
} from "react";
import { authApi } from "../api/auth";
import type { components } from "../api/generated/schema";
import { useQueryClient } from "@tanstack/react-query";

type AuthUser = components["schemas"]["UserInfo"];
type LoginResponse = components["schemas"]["LoginResponse"];

interface AuthContextValue {
  user: AuthUser | null;
  login: (response: LoginResponse) => void;
  logout: () => Promise<void>;
  isAuthenticated: boolean;
  isLoading: boolean;
}

export const AuthContext = createContext<AuthContextValue | null>(null);

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<AuthUser | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const queryClient = useQueryClient();

  // Restore session on application startup
  useEffect(() => {
    let cancelled = false;

    async function bootstrapAuth() {
      try {
        const info = await authApi.me();

        if (!cancelled) {
          setUser({
            user_id: info.user_id,
            username: info.username,
          });
        }
      } catch {
        if (!cancelled) {
          setUser(null);
        }
      } finally {
        if (!cancelled) {
          setIsLoading(false);
        }
      }
    }

    bootstrapAuth();

    return () => {
      cancelled = true;
    };
  }, []);

  // Login: backend already sets the HttpOnly cookie
  const login = useCallback(
    (response: LoginResponse) => {
      queryClient.clear();

      setUser({
        user_id: response.user_id,
        username: response.username,
      });
    },
    [queryClient]
  );

  // Logout: revoke session and clear frontend state
  const logout = useCallback(async () => {
    await authApi.signOut();

    queryClient.clear();
    setUser(null);
  }, [queryClient]);

  return (
    <AuthContext.Provider
      value={{
        user,
        login,
        logout,
        isAuthenticated: user !== null,
        isLoading,
      }}
    >
      {children}
    </AuthContext.Provider>
  );
}
