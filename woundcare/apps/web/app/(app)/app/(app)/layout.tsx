import "./globals.css";
import { Source_Sans_3 } from "next/font/google";
const sans = Source_Sans_3({ subsets: ["latin"], variable: "--font-sans" });
export const metadata = { title: "Asistente de heridas" };
export default function Root({ children }: { children: React.ReactNode }) {
  return <html lang="es" className={sans.variable}><body className="font-sans">{children}</body></html>;
}
