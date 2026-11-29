import type { NextAuthOptions } from "next-auth";
import Credentials from "next-auth/providers/credentials";

export const API = process.env.API_URL ?? "http://localhost:8000";

export const authOptions: NextAuthOptions = {
  session: { strategy: "jwt" },
  pages: { signIn: "/login" },
  providers: [
    Credentials({
      name: "Acceso",
      credentials: { email: { label: "Correo", type: "email" }, password: { label: "Contraseña", type: "password" } },
      async authorize(c) {
        const email = c?.email?.trim().toLowerCase() ?? "";
        const password = c?.password ?? "";
        const shared = process.env.API_SHARED_SECRET;
        if (!shared || !email || !password) return null;
        const res = await fetch(`${API}/api/v1/auth/pilot-login`, {
          method: "POST", headers: { "Content-Type": "application/json", "X-Internal-API-Key": shared },
          body: JSON.stringify({ email, password }), cache: "no-store",
        });
        if (!res.ok) return null;
        const { access_token, email: verifiedEmail } = await res.json();
        return { id: verifiedEmail, email: verifiedEmail, accessToken: access_token } as any;
      },
    }),
  ],
  callbacks: {
    jwt({ token, user }) { if (user) token.accessToken = (user as any).accessToken; return token; },
    session({ session, token }) { (session as any).accessToken = token.accessToken; return session; },
  },
};
