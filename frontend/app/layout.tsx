import type { Metadata, Viewport } from "next";
import { IBM_Plex_Mono, IBM_Plex_Sans, Noto_Serif } from "next/font/google";
import { Providers } from "./providers";
import { ServiceWorkerRegistration } from "./sw-register";
import "./globals.css";

const interfaceFont = IBM_Plex_Sans({ subsets: ["latin"], variable: "--font-interface", display: "swap" });
const narrativeFont = Noto_Serif({ subsets: ["latin"], variable: "--font-narrative", display: "swap" });
const monoFont = IBM_Plex_Mono({
  subsets: ["latin"],
  weight: ["400", "500", "600"],
  variable: "--font-mono",
  display: "swap",
});

export const metadata: Metadata = {
  title: "Chronicles of the Unknown | Living Sect",
  description: "A living chronicle of your cultivation sect.",
  manifest: "/manifest.webmanifest",
};
export const viewport: Viewport = {
  themeColor: "#f2ead7",
  colorScheme: "light",
};

export default function RootLayout({ children }: Readonly<{ children: React.ReactNode }>) {
  return (
    <html
      lang="en"
      className={`${interfaceFont.variable} ${narrativeFont.variable} ${monoFont.variable}`}
      data-theme="light"
    >
      <body>
        <Providers>{children}</Providers>
        <ServiceWorkerRegistration />
      </body>
    </html>
  );
}
