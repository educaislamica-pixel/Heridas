import type { Config } from "tailwindcss";
export default {
  content: ["./app/**/*.{ts,tsx}", "./components/**/*.{ts,tsx}"],
  theme: { extend: {
    colors: { brand: { DEFAULT: "#0B5FA5", dark: "#084677", soft: "#E6F0F8" }, mist: "#F3F5F7", line: "#D9DEE3", ink: "#1F2A37", alert: "#B42318", ok: "#1B7F4B" },
    fontFamily: { sans: ["var(--font-sans)", "system-ui", "sans-serif"] },
  } },
} satisfies Config;
