"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { ApiError } from "@/lib/api/client";
import { listChapters } from "@/lib/api/chapters";
import { getProject } from "@/lib/api/projects";
import type { ChapterSummary } from "@/lib/types";
import { ChapterCard } from "./ChapterCard";

interface ChapterListProps {
  projectId: number;
}

export function ChapterList({ projectId }: ChapterListProps) {
  const [projectName, setProjectName] = useState("Project");
  const [chapters, setChapters] = useState<ChapterSummary[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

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

  return (
    <div className="space-y-8">
      <div>
        <Link href="/" className="text-sm text-stone-500 hover:text-stone-700">
          ← Projects
        </Link>
        <div className="mt-4 flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
          <h1 className="text-2xl font-medium tracking-tight">{projectName}</h1>
          <Link
            href={`/projects/${projectId}/upload`}
            className="inline-flex items-center justify-center rounded-md bg-stone-900 px-4 py-2 text-sm font-medium text-white"
          >
            Upload Chapter
          </Link>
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
    </div>
  );
}
