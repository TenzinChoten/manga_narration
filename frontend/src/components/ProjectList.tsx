"use client";

import { useEffect, useState } from "react";
import { ApiError } from "@/lib/api/client";
import {
  createProject,
  deleteProject,
  listProjects,
  updateProject,
} from "@/lib/api/projects";
import type { Project } from "@/lib/types";
import { DeleteProjectConfirmDialog } from "./DeleteProjectConfirmDialog";
import { EditProjectDialog } from "./EditProjectDialog";
import { ProjectCard } from "./ProjectCard";

export function ProjectList() {
  const [projects, setProjects] = useState<Project[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [name, setName] = useState("");
  const [creating, setCreating] = useState(false);

  const [editingProject, setEditingProject] = useState<Project | null>(null);
  const [deletingProject, setDeletingProject] = useState<Project | null>(null);
  const [actionBusy, setActionBusy] = useState(false);

  useEffect(() => {
    let active = true;

    async function loadProjects() {
      try {
        const data = await listProjects();
        if (active) {
          setProjects(data);
          setError(null);
        }
      } catch (err) {
        if (active) {
          setError(
            err instanceof ApiError
              ? err.message
              : "Unable to load projects.",
          );
        }
      } finally {
        if (active) {
          setLoading(false);
        }
      }
    }

    void loadProjects();
    return () => {
      active = false;
    };
  }, []);

  async function handleCreate(event: React.FormEvent) {
    event.preventDefault();
    if (!name.trim()) {
      return;
    }

    setCreating(true);
    try {
      const project = await createProject(name.trim());
      setProjects((current) => [...current, project]);
      setName("");
      setError(null);
    } catch (err) {
      setError(
        err instanceof ApiError ? err.message : "Unable to create project.",
      );
    } finally {
      setCreating(false);
    }
  }

  async function handleSaveName(newName: string) {
    if (!editingProject) {
      return;
    }

    setActionBusy(true);
    try {
      const updated = await updateProject(editingProject.id, { name: newName });
      setProjects((current) =>
        current.map((p) => (p.id === updated.id ? { ...p, name: updated.name } : p)),
      );
      setEditingProject(null);
      setError(null);
    } catch (err) {
      setError(
        err instanceof ApiError ? err.message : "Unable to update project.",
      );
    } finally {
      setActionBusy(false);
    }
  }

  async function handleConfirmDelete() {
    if (!deletingProject) {
      return;
    }

    setActionBusy(true);
    try {
      await deleteProject(deletingProject.id);
      setProjects((current) =>
        current.filter((p) => p.id !== deletingProject.id),
      );
      setDeletingProject(null);
      setError(null);
    } catch (err) {
      setError(
        err instanceof ApiError ? err.message : "Unable to delete project.",
      );
    } finally {
      setActionBusy(false);
    }
  }

  return (
    <div className="space-y-8">
      <div>
        <h1 className="text-2xl font-medium tracking-tight">Projects</h1>
        <p className="mt-2 text-sm text-stone-500">
          Manage manga projects and upload chapters.
        </p>
      </div>

      {loading ? (
        <p className="text-sm text-stone-500">Loading projects...</p>
      ) : null}

      {error ? (
        <p className="rounded-lg border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-700">
          {error}
        </p>
      ) : null}

      {!loading && projects.length === 0 ? (
        <p className="text-sm text-stone-500">No projects yet. Create one below.</p>
      ) : null}

      <div className="grid gap-3">
        {projects.map((project) => (
          <ProjectCard
            key={project.id}
            project={project}
            onRename={(p) => setEditingProject(p)}
            onDelete={(p) => setDeletingProject(p)}
          />
        ))}
      </div>

      <form
        onSubmit={handleCreate}
        className="rounded-lg border border-stone-200 bg-white p-5"
      >
        <label htmlFor="project-name" className="block text-sm font-medium">
          New project
        </label>
        <div className="mt-3 flex flex-col gap-3 sm:flex-row">
          <input
            id="project-name"
            value={name}
            onChange={(event) => setName(event.target.value)}
            placeholder="Project name"
            className="flex-1 rounded-md border border-stone-300 px-3 py-2 text-sm"
          />
          <button
            type="submit"
            disabled={creating}
            className="rounded-md bg-stone-900 px-4 py-2 text-sm font-medium text-white disabled:opacity-60"
          >
            {creating ? "Creating..." : "Create project"}
          </button>
        </div>
      </form>

      <EditProjectDialog
        open={editingProject !== null}
        initialName={editingProject?.name ?? ""}
        busy={actionBusy}
        onSave={handleSaveName}
        onCancel={() => setEditingProject(null)}
      />

      <DeleteProjectConfirmDialog
        open={deletingProject !== null}
        projectName={deletingProject?.name ?? ""}
        chapterCount={deletingProject?.chapter_count}
        busy={actionBusy}
        onConfirm={handleConfirmDelete}
        onCancel={() => setDeletingProject(null)}
      />
    </div>
  );
}
