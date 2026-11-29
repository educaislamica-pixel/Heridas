"use client";
import { signOut } from "next-auth/react";
export default function SignOut() {
  return <button className="text-sm text-brand-dark underline" onClick={() => signOut({ callbackUrl: "/login" })}>Cerrar sesión</button>;
}
