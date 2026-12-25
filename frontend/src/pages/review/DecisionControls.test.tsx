import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it, vi } from "vitest";
import { DecisionControls } from "./DecisionControls";

describe("DecisionControls", () => {
  it("won't save an override without a reason", async () => {
    const user = userEvent.setup();
    const onDecide = vi.fn().mockResolvedValue(undefined);
    render(<DecisionControls canEscalate onDecide={onDecide} />);

    await user.click(screen.getByRole("button", { name: "Override…" }));
    await user.selectOptions(screen.getByLabelText("Corrected level"), "D1");
    await user.click(screen.getByRole("button", { name: "Save override" }));

    expect(screen.getByText("Enter a reason to override")).toBeInTheDocument();
    expect(onDecide).not.toHaveBeenCalled();
  });

  it("saves an override with a level and a trimmed reason", async () => {
    const user = userEvent.setup();
    const onDecide = vi.fn().mockResolvedValue(undefined);
    render(<DecisionControls canEscalate onDecide={onDecide} />);

    await user.click(screen.getByRole("button", { name: "Override…" }));
    await user.selectOptions(screen.getByLabelText("Corrected level"), "D1");
    await user.type(screen.getByLabelText(/Reason/), "  Sole-source supplier; counsel approved.  ");
    await user.click(screen.getByRole("button", { name: "Save override" }));

    expect(onDecide).toHaveBeenCalledWith({
      action: "override",
      override_level: "D1",
      reason: "Sole-source supplier; counsel approved.",
    });
    // The form closes after a successful save.
    expect(await screen.findByRole("button", { name: "Accept" })).toBeInTheDocument();
  });

  it("accepts in one click", async () => {
    const user = userEvent.setup();
    const onDecide = vi.fn().mockResolvedValue(undefined);
    render(<DecisionControls canEscalate onDecide={onDecide} />);
    await user.click(screen.getByRole("button", { name: "Accept" }));
    expect(onDecide).toHaveBeenCalledWith({ action: "accept" });
  });

  it("hides Escalate for counsel", () => {
    render(<DecisionControls canEscalate={false} onDecide={vi.fn()} />);
    expect(screen.queryByRole("button", { name: "Escalate…" })).not.toBeInTheDocument();
  });

  it("shows the API error and keeps the form open", async () => {
    const user = userEvent.setup();
    const onDecide = vi.fn().mockRejectedValue(new Error("High-risk contracts are decided by Senior Counsel"));
    render(<DecisionControls canEscalate onDecide={onDecide} />);
    await user.click(screen.getByRole("button", { name: "Escalate…" }));
    await user.click(screen.getByRole("button", { name: "Escalate to senior counsel" }));
    expect(await screen.findByText("High-risk contracts are decided by Senior Counsel")).toBeInTheDocument();
    expect(onDecide).toHaveBeenCalledWith({ action: "escalate", reason: null });
  });
});
