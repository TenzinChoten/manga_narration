import Link from "next/link";
import type { Project } from "@/lib/types";

interface ProjectCardProps {
  project: Project;
  onRename?: (project: Project) => void;
  onDelete?: (project: Project) => void;
}

export function ProjectCard({ project, onRename, onDelete }: ProjectCardProps) {
  const chapterLabel =
    project.chapter_count === 1 ? "1 chapter" : `${project.chapter_count} chapters`;

  return (
    <div className="group flex items-center justify-between gap-4 rounded-lg border border-stone-200 bg-white p-5 transition-colors hover:border-stone-300">
      <Link
        href={`/projects/${project.id}`}
        className="flex-1 focus:outline-none focus-visible:underline"
      >
        <h2 className="text-base font-medium text-stone-900 group-hover:text-stone-700">
          {project.name}
        </h2>
        <p className="mt-1 text-sm text-stone-500">{chapterLabel}</p>
      </Link>

      <div className="flex items-center gap-2">
        {onRename ? (
          <button
            type="button"
            onClick={(e) => {
              e.preventDefault();
              e.stopPropagation();
              onRename(project);
            }}
            aria-label={`Rename ${project.name}`}
            title="Rename project"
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

        {onDelete ? (
          <button
            type="button"
            onClick={(e) => {
              e.preventDefault();
              e.stopPropagation();
              onDelete(project);
            }}
            aria-label={`Delete ${project.name}`}
            title="Delete project"
            className="rounded p-1.5 text-stone-400 hover:bg-red-50 hover:text-red-600 focus:outline-none focus:ring-1 focus:ring-red-400"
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
              <path d="M3 6h18" />
              <path d="M8 6V4a1 1 0 0 1 1-1h6a1 1 0 0 1 1 1v2" />
              <path d="M19 6v14a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2V6" />
              <path d="M10 11v6" />
              <path d="M14 11v6" />
            </svg>
          </button>
        ) : null}

        <Link
          href={`/projects/${project.id}`}
          tabIndex={-1}
          aria-hidden
          className="text-stone-400 transition-transform group-hover:translate-x-0.5"
        >
          →
        </Link>
      </div>
    </div>
  );
}
