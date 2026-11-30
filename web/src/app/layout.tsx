import "@fontsource-variable/archivo/index.css";
import "./globals.css";

import type { Metadata, Viewport } from "next";

import { Shell } from "@/components/Shell";
import { SessionProvider } from "@/lib/session";

export const metadata: Metadata = {
  title: { default: "PassItOn: one child's finished books are another child's first day", template: "%s · PassItOn" },
  description:
    "Families at the same school pass last year's books and uniforms to the class below at half the price. What's left goes to public schools.",
  applicationName: "PassItOn",
  appleWebApp: { capable: true, title: "PassItOn", statusBarStyle: "default" },
  icons: { icon: [{ url: "/icons/favicon-64.png", type: "image/png" }], apple: [{ url: "/icons/apple-touch-icon.png", sizes: "180x180" }] },
  formatDetection: { telephone: false },
};

export const viewport: Viewport = { themeColor: "#1e4d3a", width: "device-width", initialScale: 1, viewportFit: "cover" };

export default function RootLayout({ children }: Readonly<{ children: React.ReactNode }>) {
  return (
    <html lang="en-NG">
      <body className="antialiased">
        <SessionProvider>
          <Shell>{children}</Shell>
        </SessionProvider>
      </body>
    </html>
  );
}
