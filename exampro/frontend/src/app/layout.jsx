import { JetBrains_Mono, Outfit } from "next/font/google";
import strings from "@/lib/strings.uz";
import { themeInitScript } from "@/lib/theme";
import "./globals.css";

// Self-hosted at build time by next/font (no request to Google from the browser).
// Exposed as CSS variables; tokens.css builds --font-display / --font-mono from them.
const outfit = Outfit({ subsets: ["latin"], display: "swap", variable: "--font-outfit" });
const jetbrainsMono = JetBrains_Mono({ subsets: ["latin"], display: "swap", variable: "--font-jetbrains" });

export const metadata = {
  title: strings.app.name,
  description: strings.app.description,
};

export default function RootLayout({ children }) {
  return (
    // data-theme is set by the inline script before React hydrates.
    <html lang="uz" className={`${outfit.variable} ${jetbrainsMono.variable}`} suppressHydrationWarning>
      <head>
        <script dangerouslySetInnerHTML={{ __html: themeInitScript }} />
      </head>
      <body>{children}</body>
    </html>
  );
}
