"use client";

import React, { useEffect, useState } from "react";

interface HistoricalPoint {
  date: string;
  avg_monthly_price: number;
}

interface ForecastPoint {
  date: string;
  predicted_price: number;
  lower_bound: number;
  upper_bound: number;
  mom_change_pct: number;
}

interface ForecastResponse {
  model_name: string;
  forecast_origin: string;
  last_actual_price: number;
  horizon_months: number;
  confidence_level: number;
  source?: string;
  forecasts: ForecastPoint[];
}

const API_BASE = process.env.NEXT_PUBLIC_API_BASE_URL || "http://127.0.0.1:8000/api";

export default function ForecastDashboardPage() {
  const [horizon, setHorizon] = useState<number>(12);
  const [confidence, setConfidence] = useState<number>(0.95);
  const [historical, setHistorical] = useState<HistoricalPoint[]>([]);
  const [forecast, setForecast] = useState<ForecastResponse | null>(null);
  const [loading, setLoading] = useState<boolean>(false);
  const [error, setError] = useState<string | null>(null);

  const loadData = async (h: number, c: number) => {
    setLoading(true);
    setError(null);
    try {
      const [histRes, predRes] = await Promise.all([
        fetch(`${API_BASE}/forecasts/historical-data/?limit=36`),
        fetch(`${API_BASE}/forecasts/predict/`, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ horizon_months: h, confidence_level: c }),
        }),
      ]);

      if (!histRes.ok) throw new Error(`Historical API error: ${histRes.status}`);
      if (!predRes.ok) throw new Error(`Forecast API error: ${predRes.status}`);

      const histJson = await histRes.json();
      const predJson: ForecastResponse = await predRes.json();
      setHistorical(histJson.data || []);
      setForecast(predJson);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to fetch forecast data.");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadData(horizon, confidence);
  }, []);

  // Build simple SVG line chart coordinates
  const renderChart = () => {
    if (!historical.length || !forecast?.forecasts.length) return null;

    const allPrices = [
      ...historical.map((d) => d.avg_monthly_price),
      ...forecast.forecasts.flatMap((f) => [f.lower_bound, f.upper_bound]),
    ];
    const minP = Math.min(...allPrices) * 0.95;
    const maxP = Math.max(...allPrices) * 1.05;
    const totalPoints = historical.length + forecast.forecasts.length;
    const W = 960;
    const H = 300;
    const padX = 50;
    const padY = 25;

    const xFor = (idx: number) => padX + (idx / Math.max(1, totalPoints - 1)) * (W - 2 * padX);
    const yFor = (val: number) => H - padY - ((val - minP) / Math.max(1, maxP - minP)) * (H - 2 * padY);

    const histPath = historical
      .map((d, i) => `${i === 0 ? "M" : "L"} ${xFor(i).toFixed(1)} ${yFor(d.avg_monthly_price).toFixed(1)}`)
      .join(" ");

    const startIdx = historical.length - 1;
    const predPath = [
      `M ${xFor(startIdx).toFixed(1)} ${yFor(historical[startIdx].avg_monthly_price).toFixed(1)}`,
      ...forecast.forecasts.map(
        (f, i) => `L ${xFor(historical.length + i).toFixed(1)} ${yFor(f.predicted_price).toFixed(1)}`
      ),
    ].join(" ");

    const upperPts = forecast.forecasts.map(
      (f, i) => `${xFor(historical.length + i).toFixed(1)},${yFor(f.upper_bound).toFixed(1)}`
    );
    const lowerPts = [...forecast.forecasts]
      .reverse()
      .map(
        (f, i) =>
          `${xFor(historical.length + forecast.forecasts.length - 1 - i).toFixed(1)},${yFor(f.lower_bound).toFixed(1)}`
      );
    const bandPolygon = [...upperPts, ...lowerPts].join(" ");

    return (
      <svg viewBox={`0 0 ${W} ${H}`} style={{ width: "100%", height: "auto" }}>
        <polygon points={bandPolygon} fill="rgba(217, 119, 6, 0.18)" />
        <path d={histPath} fill="none" stroke="#1b6b3a" strokeWidth={2.5} />
        <path d={predPath} fill="none" stroke="#d97706" strokeWidth={2.5} strokeDasharray="6 4" />
        <line
          x1={xFor(startIdx)}
          y1={padY}
          x2={xFor(startIdx)}
          y2={H - padY}
          stroke="#6b7280"
          strokeDasharray="3 3"
        />
        <text x={padX} y={18} fontSize="12" fill="#1b6b3a" fontWeight="600">
          Historical Actuals (Green) | {horizon}-Month Forecast &amp; {Math.round(confidence * 100)}% CI (Amber)
        </text>
      </svg>
    );
  };

  return (
    <main className="container">
      <div className="header">
        <div>
          <h1 style={{ margin: "0 0 4px", fontSize: 24 }}>
            Way2Agribusiness — Commodity Price Forecast
          </h1>
          <p style={{ margin: 0, color: "#6b7280", fontSize: 14 }}>
            Django + FastAPI + ETS Holt-Winters Local Prototype Integration
          </p>
        </div>
        {forecast && (
          <span className="badge">
            {forecast.model_name} ({forecast.source || "api"})
          </span>
        )}
      </div>

      <section className="card">
        <div className="controls">
          <div className="field">
            <label htmlFor="horizon">Forecast Horizon</label>
            <select
              id="horizon"
              value={horizon}
              onChange={(e) => setHorizon(Number(e.target.value))}
            >
              {[3, 6, 9, 12, 18, 24].map((m) => (
                <option key={m} value={m}>
                  {m} Months
                </option>
              ))}
            </select>
          </div>
          <div className="field">
            <label htmlFor="confidence">Confidence Level</label>
            <select
              id="confidence"
              value={confidence}
              onChange={(e) => setConfidence(Number(e.target.value))}
            >
              <option value={0.9}>90%</option>
              <option value={0.95}>95%</option>
              <option value={0.99}>99%</option>
            </select>
          </div>
          <button
            className="btn"
            disabled={loading}
            onClick={() => loadData(horizon, confidence)}
          >
            {loading ? "Generating..." : "Generate Forecast"}
          </button>
        </div>
        {error && (
          <p style={{ color: "#dc2626", marginTop: 12, fontSize: 14 }}>
            {error} — Ensure Django (port 8000) and FastAPI (port 8001) are running.
          </p>
        )}
      </section>

      <section className="card">
        <h2 style={{ marginTop: 0, fontSize: 18 }}>Historical vs. Predicted Price</h2>
        {renderChart()}
      </section>

      {forecast && (
        <section className="card">
          <h2 style={{ marginTop: 0, fontSize: 18 }}>
            Predicted Monthly Prices (Origin: {forecast.forecast_origin}, Last Actual:{" "}
            {forecast.last_actual_price.toLocaleString()})
          </h2>
          <table>
            <thead>
              <tr>
                <th>Month</th>
                <th>Predicted Price</th>
                <th>Lower {Math.round(forecast.confidence_level * 100)}% CI</th>
                <th>Upper {Math.round(forecast.confidence_level * 100)}% CI</th>
                <th>MoM Change (%)</th>
              </tr>
            </thead>
            <tbody>
              {forecast.forecasts.map((row) => (
                <tr key={row.date}>
                  <td>{row.date}</td>
                  <td>
                    <strong>{row.predicted_price.toLocaleString()}</strong>
                  </td>
                  <td>{row.lower_bound.toLocaleString()}</td>
                  <td>{row.upper_bound.toLocaleString()}</td>
                  <td style={{ color: row.mom_change_pct >= 0 ? "#1b6b3a" : "#dc2626" }}>
                    {row.mom_change_pct >= 0 ? `+${row.mom_change_pct}%` : `${row.mom_change_pct}%`}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </section>
      )}
    </main>
  );
}
