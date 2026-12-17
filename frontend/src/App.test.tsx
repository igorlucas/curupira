import { act, fireEvent, render, screen, waitFor } from "@testing-library/react";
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
    localStorage.setItem("curupira_language", "pt");
    vi.spyOn(apiClient, "fetchApiHealth").mockResolvedValue({
      status: "ok",
      service: "curupira-api",
      environment: "test",
      database: { connected: true, postgis_enabled: true, detail: null },
      checked_at: "2026-12-06T00:00:00Z",
    });

    await act(async () => {
      render(<App />);
    });

    expect(screen.getByText("Acessar Plataforma")).toBeInTheDocument();
    expect(screen.getAllByText("Plataforma de Monitoramento Florestal")).toHaveLength(2);
    expect(screen.getByText("Silvicultura Inteligente")).toBeInTheDocument();
    expect(
      screen.getByRole("heading", {
        name: /qual talhão inspecionar primeiro/i,
      }),
    ).toBeInTheDocument();
    expect(screen.getAllByText(/Sentinel-2/).length).toBeGreaterThan(0);
    expect(screen.queryByText(/Curupira/i)).not.toBeInTheDocument();
    expect(screen.getByRole("contentinfo")).toHaveTextContent(
      "Plataforma de Monitoramento Florestal",
    );
  });

  it("exibe workspace de propriedades quando autenticado", async () => {
    localStorage.setItem("curupira_access_token", "fake-jwt-token");
    localStorage.setItem("curupira_language", "pt");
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
      expect(screen.getByText("Plataforma de Monitoramento Florestal")).toBeInTheDocument();
      expect(screen.getByText("Propriedades")).toBeInTheDocument();
    });
  });

  it("abre a solicitação de acesso e mantém o login em Entrar", async () => {
    localStorage.setItem("curupira_language", "pt");
    vi.spyOn(apiClient, "fetchApiHealth").mockResolvedValue({
      status: "ok",
      service: "curupira-api",
      environment: "test",
      database: { connected: true, postgis_enabled: true, detail: null },
      checked_at: "2026-12-06T00:00:00Z",
    });

    await act(async () => {
      render(<App />);
    });

    fireEvent.click(screen.getByRole("button", { name: "Solicitar acesso" }));
    expect(screen.getByRole("heading", { name: "Solicitar Acesso" })).toBeInTheDocument();
    expect(screen.getByText("Interesse de uso")).toBeInTheDocument();

    fireEvent.click(screen.getByRole("button", { name: "Voltar para início" }));
    fireEvent.click(screen.getByRole("button", { name: "Entrar" }));
    expect(screen.getByRole("heading", { name: "Acessar Plataforma" })).toBeInTheDocument();
    expect(screen.getByText("Senha")).toBeInTheDocument();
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

    const switcher = screen.getByRole("button", { name: "Alterar idioma" });
    fireEvent.click(switcher);

    await waitFor(() => {
      expect(localStorage.getItem("curupira_language")).toBe("en");
      expect(document.documentElement.lang).toBe("en");
      expect(document.title).toBe("Forest Monitoring Platform");
      expect(screen.getByText("Access the Platform")).toBeInTheDocument();
      expect(screen.getByText("Help")).toBeInTheDocument();
      expect(screen.getAllByText("Forest Monitoring Platform")).toHaveLength(2);
      expect(
        screen.getByRole("heading", { name: /which plot to inspect first/i }),
      ).toBeInTheDocument();
      expect(screen.getAllByText(/Sentinel-2/).length).toBeGreaterThan(0);
    });

    fireEvent.click(screen.getByRole("button", { name: "Help" }));
    expect(screen.getByRole("heading", { name: "User Manual" })).toBeInTheDocument();
    expect(screen.getByText("1. What it is for")).toBeInTheDocument();
    expect(screen.getByText("2. How to get access")).toBeInTheDocument();
    fireEvent.click(screen.getByRole("button", { name: "Close manual" }));

    fireEvent.click(screen.getByRole("button", { name: "Access the Platform" }));
    expect(screen.getByRole("heading", { name: "Sign in" })).toBeInTheDocument();
    expect(screen.getByText("Sign in to manage your properties and plots.")).toBeInTheDocument();
    expect(screen.getByText("Password")).toBeInTheDocument();

    fireEvent.click(screen.getByRole("button", { name: "Change language" }));
    await waitFor(() => {
      expect(localStorage.getItem("curupira_language")).toBe("pt");
      expect(document.title).toBe("Plataforma de Monitoramento Florestal");
      expect(screen.getByRole("heading", { name: "Acessar Plataforma" })).toBeInTheDocument();
      expect(screen.getByText("Entre com suas credenciais para gerenciar propriedades e talhões.")).toBeInTheDocument();
    });
  });
});
