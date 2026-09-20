import { fireEvent, render, screen, waitFor } from "@testing-library/react";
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

  it("renames a project through the edit dialog", async () => {
    const fetchMock = vi.fn().mockImplementation(async (url: string, options?: RequestInit) => {
      if (options?.method === "PATCH") {
        return {
          ok: true,
          json: async () => ({
            id: 1,
            name: "Updated Manga Name",
            description: null,
            chapter_count: 3,
            created_at: "2026-01-01T00:00:00Z",
            updated_at: "2026-01-02T00:00:00Z",
          }),
        };
      }
      return {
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
      };
    });
    vi.stubGlobal("fetch", fetchMock);

    render(<ProjectList />);

    await waitFor(() => {
      expect(screen.getByText("My Manga")).toBeInTheDocument();
    });

    // Click rename button on project card
    const renameButton = screen.getByRole("button", { name: "Rename My Manga" });
    fireEvent.click(renameButton);

    // Edit dialog appears
    expect(screen.getByText("Edit project name")).toBeInTheDocument();
    const input = screen.getByRole("textbox", { name: "Name" });
    fireEvent.change(input, { target: { value: "Updated Manga Name" } });

    // Submit dialog
    const saveButton = screen.getByRole("button", { name: "Save changes" });
    fireEvent.click(saveButton);

    // Dialog closes and updated name is visible
    await waitFor(() => {
      expect(screen.queryByText("Edit project name")).not.toBeInTheDocument();
      expect(screen.getByText("Updated Manga Name")).toBeInTheDocument();
    });

    expect(fetchMock).toHaveBeenCalledWith(
      expect.stringContaining("/api/projects/1"),
      expect.objectContaining({
        method: "PATCH",
        body: JSON.stringify({ name: "Updated Manga Name" }),
      }),
    );
  });

  it("deletes a project through the confirm dialog", async () => {
    const fetchMock = vi.fn().mockImplementation(async (url: string, options?: RequestInit) => {
      if (options?.method === "DELETE") {
        return {
          ok: true,
          status: 204,
        };
      }
      return {
        ok: true,
        json: async () => [
          {
            id: 1,
            name: "Manga To Delete",
            description: null,
            chapter_count: 2,
            created_at: "2026-01-01T00:00:00Z",
            updated_at: "2026-01-01T00:00:00Z",
          },
        ],
      };
    });
    vi.stubGlobal("fetch", fetchMock);

    render(<ProjectList />);

    await waitFor(() => {
      expect(screen.getByText("Manga To Delete")).toBeInTheDocument();
    });

    // Click delete button on project card
    const deleteButton = screen.getByRole("button", { name: "Delete Manga To Delete" });
    fireEvent.click(deleteButton);

    // Confirm dialog appears
    expect(screen.getByText(/Delete “Manga To Delete”?/)).toBeInTheDocument();

    // Confirm deletion
    const confirmButton = screen.getByRole("button", { name: "Delete project" });
    fireEvent.click(confirmButton);

    // Project should be removed and empty state shown
    await waitFor(() => {
      expect(screen.queryByText("Manga To Delete")).not.toBeInTheDocument();
      expect(screen.getByText("No projects yet. Create one below.")).toBeInTheDocument();
    });

    expect(fetchMock).toHaveBeenCalledWith(
      expect.stringContaining("/api/projects/1"),
      expect.objectContaining({
        method: "DELETE",
      }),
    );
  });
});
