import LoginForm from "@/components/LoginForm";
export default function Login() {
  return (
    <main className="grid min-h-screen place-items-center p-4">
      <div className="w-full max-w-sm rounded-lg border border-line bg-white p-8">
        <h1 className="text-xl font-bold text-brand-dark">Asistente de heridas</h1>
        <p className="mt-1 text-sm text-gray-600">Registro y seguimiento de heridas complejas.</p>
        <LoginForm />
      </div>
    </main>
  );
}
