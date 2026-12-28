import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "Way2Agribusiness | Commodity Price Forecast Dashboard",
  description: "12-Month Agricultural Commodity Price Forecasting Dashboard powered by Django, FastAPI, and ETS Holt-Winters.",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}
