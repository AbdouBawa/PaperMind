import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { fireEvent, render, screen } from "@testing-library/react";
import { expect, it, vi } from "vitest";
import { ApiError } from "@/lib/apiClient";
import { getModels, startModels } from "./api";
import { ModelPicker } from "./components/ModelPicker";

vi.mock("./api");

it("startet LM Studio und zeigt danach die Modellwahl", async () => {
  vi.mocked(getModels).mockRejectedValue(new ApiError("aus", 503, "model_list_unavailable"));
  vi.mocked(startModels).mockResolvedValue({ current: "gemma", available: [{ name: "gemma", loaded: true }] });
  render(
    <QueryClientProvider client={new QueryClient()}>
      <ModelPicker />
    </QueryClientProvider>,
  );
  fireEvent.click(await screen.findByRole("button", { name: "LM Studio starten" }));
  expect(await screen.findByRole("combobox")).toHaveTextContent("gemma");
});
