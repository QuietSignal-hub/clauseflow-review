// Microsoft Entra ID sign-in (AUTH_MODE=entra). Loaded with a dynamic import, so demo mode
// never downloads MSAL.

import { InteractionRequiredAuthError, PublicClientApplication, type AccountInfo } from "@azure/msal-browser";
import type { EntraConfig } from "../api/types";

export interface EntraAuth {
  account: AccountInfo | null;
  login(): Promise<void>;
  getToken(): Promise<string>;
  logout(): Promise<void>;
}

// One instance per page: React Strict Mode runs effects twice in development, and MSAL must
// only process the redirect response once.
let pending: Promise<EntraAuth> | null = null;

export function getEntraAuth(config: EntraConfig): Promise<EntraAuth> {
  pending ??= createEntraAuth(config);
  return pending;
}

async function createEntraAuth(config: EntraConfig): Promise<EntraAuth> {
  const scopes = [config.api_scope];
  const pca = new PublicClientApplication({
    auth: {
      clientId: config.client_id,
      authority: `https://login.microsoftonline.com/${config.tenant_id}`,
      redirectUri: window.location.origin,
    },
  });
  await pca.initialize();

  const result = await pca.handleRedirectPromise();
  const account = result?.account ?? pca.getActiveAccount() ?? pca.getAllAccounts()[0] ?? null;
  if (account) pca.setActiveAccount(account);

  return {
    account,
    login: () => pca.loginRedirect({ scopes }),
    async getToken() {
      const active = pca.getActiveAccount();
      if (!active) {
        await pca.loginRedirect({ scopes });
        throw new Error("Redirecting to sign in…");
      }
      try {
        const token = await pca.acquireTokenSilent({ scopes, account: active });
        return token.accessToken;
      } catch (error) {
        if (error instanceof InteractionRequiredAuthError) {
          await pca.acquireTokenRedirect({ scopes, account: active });
        }
        throw error;
      }
    },
    logout: () => pca.logoutRedirect({ account: pca.getActiveAccount() ?? undefined }),
  };
}
