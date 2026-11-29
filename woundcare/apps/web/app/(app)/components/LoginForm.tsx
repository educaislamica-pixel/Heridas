"use client";
import { signIn } from "next-auth/react";
import { useState } from "react";
export default function LoginForm() {
  const [err, setErr] = useState("");
  return (
    <form className="mt-6 space-y-4" onSubmit={async (e) => {
      e.preventDefault();
      const data = new FormData(e.currentTarget);
      const email = data.get("email") as string;
      const password = data.get("password") as string;
      const r = await signIn("credentials", { email, password, redirect: false });
      if (r?.ok) window.location.href = "/"; else setErr("Correo o contraseña incorrectos, o servicio temporalmente no disponible.");
    }}>
      <label className="block text-sm font-semibold">Correo electrónico
        <input name="email" type="email" required autoComplete="username" className="field mt-1" />
      </label>
      <label className="block text-sm font-semibold">Contraseña
        <input name="password" type="password" required autoComplete="current-password" className="field mt-1" />
      </label>
      {err && <p role="alert" className="text-sm text-alert">{err}</p>}
      <button className="btn w-full">Entrar</button>
      <p className="text-xs text-gray-500">Acceso privado de la prueba piloto.</p>
    </form>
  );
}
