import { GeistSans } from "geist/font/sans";
import "./globals.css";
export const metadata = {
  title: "RetailVision · Commerce intelligence",
  icons: { icon: "/logo.svg" },
};
export default function Layout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en" className={GeistSans.className}>
      <body>{children}</body>
    </html>
  );
}
