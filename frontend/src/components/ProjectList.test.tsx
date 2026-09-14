import { render, screen, waitFor } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import { ProjectList } from "./ProjectList";

describe("ProjectList", () => {
  it("renders projects after loading", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn().mockResolvedValue({
        ok: true,
        json: async () => [
          {
            id: 1,
            name: "My Manga",
            description: null,
            chapter_count: 3,
            created_at: "2026-01-01T00:00:00Z",
            updated_at: "2026-01-01T00:00:00Z",
          },
        ],
      }),
    );

    render(<ProjectList />);

    expect(screen.getByText("Loading projects...")).toBeInTheDocument();
    await waitFor(() => {
      expect(screen.getByText("My Manga")).toBeInTheDocument();
    });
    expect(screen.getByText("3 chapters")).toBeInTheDocument();
  });
});
