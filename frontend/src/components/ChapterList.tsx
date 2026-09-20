"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { ApiError } from "@/lib/api/client";
import { listChapters } from "@/lib/api/chapters";
import { deleteProject, getProject, updateProject } from "@/lib/api/projects";
import type { ChapterSummary } from "@/lib/types";
import { ChapterCard } from "./ChapterCard";
import { DeleteProjectConfirmDialog } from "./DeleteProjectConfirmDialog";
import { EditProjectDialog } from "./EditProjectDialog";

interface ChapterListProps {
  projectId: number;
}

export function ChapterList({ projectId }: ChapterListProps) {
  const router = useRouter();
  const [projectName, setProjectName] = useState("Project");
  const [chapters, setChapters] = useState<ChapterSummary[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const [editingName, setEditingName] = useState(false);
  const [confirmDelete, setConfirmDelete] = useState(false);
  const [actionBusy, setActionBusy] = useState(false);

  useEffect(() => {
    let active = true;

    async function loadData() {
      try {
        const [project, data] = await Promise.all([
          getProject(projectId),
          listChapters(projectId),
        ]);
        if (active) {
          setProjectName(project.name);
          setChapters(data);
          setError(null);
        }
      } catch (err) {
        if (active) {
          setError(
            err instanceof ApiError
              ? err.message
              : "Unable to load chapters.",
          );
        }
      } finally {
        if (active) {
          setLoading(false);
        }
      }
    }

    void loadData();
    return () => {
      active = false;
    };
  }, [projectId]);

  async function handleSaveName(newName: string) {
    setActionBusy(true);
    try {
      const updated = await updateProject(projectId, { name: newName });
      setProjectName(updated.name);
      setEditingName(false);
      setError(null);
    } catch (err) {
      setError(
        err instanceof ApiError ? err.message : "Unable to rename project.",
      );
    } finally {
      setActionBusy(false);
    }
  }

  async function handleConfirmDelete() {
    setActionBusy(true);
    try {
      await deleteProject(projectId);
      setConfirmDelete(false);
      router.push("/");
    } catch (err) {
      setError(
        err instanceof ApiError ? err.message : "Unable to delete project.",
      );
      setActionBusy(false);
    }
  }

  return (
    <div className="space-y-8">
      <div>
        <Link href="/" className="text-sm text-stone-500 hover:text-stone-700">
          ← Projects
        </Link>
        <div className="mt-4 flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
          <div className="flex items-center gap-3">
            <h1 className="text-2xl font-medium tracking-tight">{projectName}</h1>
            {!loading ? (
              <button
                type="button"
                onClick={() => setEditingName(true)}
                title="Rename project"
                aria-label="Rename project"
                className="rounded p-1.5 text-stone-400 hover:bg-stone-100 hover:text-stone-700 focus:outline-none focus:ring-1 focus:ring-stone-400"
              >
                <svg
                  xmlns="http://www.w3.org/2000/svg"
                  viewBox="0 0 24 24"
                  fill="none"
                  stroke="currentColor"
                  strokeWidth="2"
                  strokeLinecap="round"
                  strokeLinejoin="round"
                  className="h-4 w-4"
                  aria-hidden="true"
                >
                  <path d="M17 3a2.85 2.83 0 1 1 4 4L7.5 20.5 2 22l1.5-5.5Z" />
                  <path d="m15 5 4 4" />
                </svg>
              </button>
            ) : null}
          </div>

          <div className="flex items-center gap-3">
            {!loading ? (
              <button
                type="button"
                onClick={() => setConfirmDelete(true)}
                className="inline-flex items-center justify-center rounded-md border border-stone-300 bg-white px-3 py-2 text-sm font-medium text-red-600 hover:bg-red-50 hover:border-red-200"
              >
                Delete Project
              </button>
            ) : null}
            <Link
              href={`/projects/${projectId}/upload`}
              className="inline-flex items-center justify-center rounded-md bg-stone-900 px-4 py-2 text-sm font-medium text-white"
            >
              Upload Chapter
            </Link>
          </div>
        </div>
      </div>

      <div className="border-t border-stone-200 pt-8">
        <h2 className="text-sm font-medium uppercase tracking-wide text-stone-500">
          Chapters
        </h2>

        {loading ? (
          <p className="mt-4 text-sm text-stone-500">Loading chapters...</p>
        ) : null}

        {error ? (
          <p className="mt-4 rounded-lg border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-700">
            {error}
          </p>
        ) : null}

        {!loading && chapters.length === 0 ? (
          <p className="mt-4 text-sm text-stone-500">
            No chapters uploaded yet.
          </p>
        ) : null}

        <div className="mt-4 grid gap-3">
          {chapters.map((chapter) => (
            <ChapterCard key={chapter.id} projectId={projectId} chapter={chapter} />
          ))}
        </div>
      </div>

      <EditProjectDialog
        open={editingName}
        initialName={projectName}
        busy={actionBusy}
        onSave={handleSaveName}
        onCancel={() => setEditingName(false)}
      />

      <DeleteProjectConfirmDialog
        open={confirmDelete}
        projectName={projectName}
        chapterCount={chapters.length}
        busy={actionBusy}
        onConfirm={handleConfirmDelete}
        onCancel={() => setConfirmDelete(false)}
      />
    </div>
  );
}
