import { createContext, useContext } from "react";
import type { ConfigOut, UserOut } from "../api/types";

export interface AuthContextValue {
  config: ConfigOut;
  user: UserOut;
  /** Demo personas (empty in Entra mode). */
  demoUsers: UserOut[];
  switchUser(email: string): void;
  signOut(): void;
}

export const AuthContext = createContext<AuthContextValue | null>(null);

export function useAuth(): AuthContextValue {
  const value = useContext(AuthContext);
  if (!value) throw new Error("useAuth must be used inside <AuthProvider>");
  return value;
}
