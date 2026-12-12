import { describe, expect, it, vi, beforeEach } from "vitest";
import { fireEvent, render, screen } from "@testing-library/react";
import { Onboarding } from "./Onboarding";

beforeEach(() => {
  // Hardware probe: answer with a minimal payload; other calls are not reached in this test.
  globalThis.fetch = vi.fn(async () =>
    new Response(
      JSON.stringify({
        hardware: { cpu: "Test CPU", ram_gb: 16, gpus: [], disk_free_gb: 50 },
        recommended_model: "qwen3:4b-instruct",
        reason: "",
      }),
      { status: 200, headers: { "Content-Type": "application/json" } },
    ),
  ) as unknown as typeof fetch;
  // jsdom has no animation frames for the avatar
  globalThis.requestAnimationFrame = ((cb: FrameRequestCallback) => setTimeout(() => cb(0), 16)) as typeof requestAnimationFrame;
  globalThis.cancelAnimationFrame = ((id: number) => clearTimeout(id)) as typeof cancelAnimationFrame;
});

describe("Onboarding", () => {
  it("greets, then requires a name before continuing", async () => {
    render(<Onboarding onDone={() => {}} />);
    expect(screen.getByText(/Hello!/)).toBeInTheDocument();
    expect(await screen.findByText(/Test CPU/)).toBeInTheDocument();

    fireEvent.click(screen.getByRole("button", { name: /Let's begin/ }));
    const next = screen.getByRole("button", { name: /Next/ });
    expect(next).toBeDisabled();

    fireEvent.change(screen.getByLabelText(/Your name/), { target: { value: "Mitu" } });
    expect(next).toBeEnabled();
    fireEvent.click(next);
    expect(screen.getByText(/How should Progga be with you/)).toBeInTheDocument();
  });
});
