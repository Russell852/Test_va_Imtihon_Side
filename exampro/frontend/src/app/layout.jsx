import strings from "@/lib/strings.uz";
import { themeInitScript } from "@/lib/theme";
import "./globals.css";

export const metadata = {
  title: strings.app.name,
  description: strings.app.description,
};

export default function RootLayout({ children }) {
  return (
    // data-theme is set by the inline script before React hydrates.
    <html lang="uz" suppressHydrationWarning>
      <head>
        <script dangerouslySetInnerHTML={{ __html: themeInitScript }} />
      </head>
      <body>{children}</body>
    </html>
  );
}
