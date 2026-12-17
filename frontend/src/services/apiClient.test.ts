import { afterEach, describe, expect, it, vi } from "vitest";
import { fetchApiHealth } from "./apiClient";

describe("API error localization", () => {
  afterEach(() => {
    vi.unstubAllGlobals();
    localStorage.clear();
  });

  it("translates known server errors when English is selected", async () => {
    localStorage.setItem("curupira_language", "en");
    vi.stubGlobal(
      "fetch",
      vi.fn().mockResolvedValue(
        new Response(JSON.stringify({ detail: "Propriedade não encontrada." }), {
          status: 404,
          headers: { "Content-Type": "application/json" },
        }),
      ),
    );

    await expect(fetchApiHealth()).rejects.toMatchObject({
      message: "Property not found.",
      status: 404,
    });
  });

  it("keeps server errors in Portuguese when Portuguese is selected", async () => {
    localStorage.setItem("curupira_language", "pt");
    vi.stubGlobal(
      "fetch",
      vi.fn().mockResolvedValue(
        new Response(JSON.stringify({ detail: "Propriedade não encontrada." }), {
          status: 404,
          headers: { "Content-Type": "application/json" },
        }),
      ),
    );

    await expect(fetchApiHealth()).rejects.toMatchObject({
      message: "Propriedade não encontrada.",
      status: 404,
    });
  });

  it("shows a localized fallback for unrecognized server errors", async () => {
    localStorage.setItem("curupira_language", "en");
    vi.stubGlobal(
      "fetch",
      vi.fn().mockResolvedValue(
        new Response(JSON.stringify({ detail: "Erro interno inesperado." }), {
          status: 500,
          headers: { "Content-Type": "application/json" },
        }),
      ),
    );

    await expect(fetchApiHealth()).rejects.toMatchObject({
      message: "The server could not complete the request. Please try again later.",
      status: 500,
    });
  });
});
