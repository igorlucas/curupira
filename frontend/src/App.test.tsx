import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { vi } from "vitest";
import { App } from "./App";
import * as apiClient from "./services/apiClient";

vi.mock("leaflet", () => {
  const noop = () => ({
    addTo: noop,
    clearLayers: noop,
    bindPopup: noop,
    getBounds: () => ({ isValid: () => false }),
  });
  return {
    default: {
      map: () => ({ setView: () => ({}), on: noop, off: noop, remove: noop, fitBounds: noop }),
      tileLayer: noop,
      control: { layers: noop },
      layerGroup: noop,
      latLngBounds: () => ({ extend: noop, isValid: () => false }),
      geoJSON: noop,
      circleMarker: noop,
      polygon: noop,
      polyline: noop,
    },
  };
});

describe("App", () => {
  beforeEach(() => {
    localStorage.clear();
  });

  it("exibe tela de login quando usuário não está autenticado", async () => {
    vi.spyOn(apiClient, "fetchApiHealth").mockResolvedValue({
      status: "ok",
      service: "curupira-api",
      environment: "test",
      database: { connected: true, postgis_enabled: true, detail: null },
      checked_at: "2026-12-06T00:00:00Z",
    });

    render(<App />);

    expect(screen.getByText("Acessar Plataforma")).toBeInTheDocument();
    await waitFor(() => {
      expect(screen.getByText(/API OK/)).toBeInTheDocument();
    });
  });

  it("exibe workspace de propriedades quando autenticado", async () => {
    localStorage.setItem("curupira_access_token", "fake-jwt-token");
    vi.spyOn(apiClient, "fetchApiHealth").mockResolvedValue({
      status: "ok",
      service: "curupira-api",
      environment: "test",
      database: { connected: true, postgis_enabled: true, detail: null },
      checked_at: "2026-12-06T00:00:00Z",
    });
    vi.spyOn(apiClient, "listProperties").mockResolvedValue([]);

    render(<App />);

    await waitFor(() => {
      expect(screen.getByText(/Silvicultura Inteligente/i)).toBeInTheDocument();
      expect(screen.getByText("Propriedades")).toBeInTheDocument();
    });
  });

  it("permite alternar idioma e persiste a preferência", async () => {
    localStorage.setItem("curupira_language", "pt");
    vi.spyOn(apiClient, "fetchApiHealth").mockResolvedValue({
      status: "ok",
      service: "curupira-api",
      environment: "test",
      database: { connected: true, postgis_enabled: true, detail: null },
      checked_at: "2026-12-06T00:00:00Z",
    });

    render(<App />);

    const switcher = screen.getByRole("button", { name: "Change language" });
    fireEvent.click(switcher);

    await waitFor(() => {
      expect(localStorage.getItem("curupira_language")).toBe("en");
      expect(document.documentElement.lang).toBe("en");
    });
  });
});
