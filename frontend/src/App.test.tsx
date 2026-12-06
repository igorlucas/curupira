import { render, screen, waitFor } from "@testing-library/react";
import { vi } from "vitest";
import { App } from "./App";
import * as healthService from "./services/healthService";

describe("App", () => {
  it("exibe título e status operacional quando a API responde", async () => {
    vi.spyOn(healthService, "fetchApiHealth").mockResolvedValue({
      status: "ok",
      service: "curupira-api",
      environment: "test",
      database: { connected: true, postgis_enabled: true, detail: null },
      checked_at: "2026-12-06T00:00:00Z",
    });

    render(<App />);

    expect(screen.getByText("Projeto Curupira")).toBeInTheDocument();
    await waitFor(() => {
      expect(screen.getByText("OK")).toBeInTheDocument();
      expect(screen.getByText("Conectado (PostGIS ativo)")).toBeInTheDocument();
    });
  });
});
