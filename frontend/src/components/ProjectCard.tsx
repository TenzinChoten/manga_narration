import Link from "next/link";
import type { Project } from "@/lib/types";

interface ProjectCardProps {
  project: Project;
}

export function ProjectCard({ project }: ProjectCardProps) {
  const chapterLabel =
    project.chapter_count === 1 ? "1 chapter" : `${project.chapter_count} chapters`;

  return (
    <Link
      href={`/projects/${project.id}`}
      className="group block rounded-lg border border-stone-200 bg-white p-5 transition-colors hover:border-stone-300"
    >
      <div className="flex items-start justify-between gap-4">
        <div>
          <h2 className="text-base font-medium text-stone-900">{project.name}</h2>
          <p className="mt-1 text-sm text-stone-500">{chapterLabel}</p>
        </div>
        <span
          aria-hidden
          className="text-stone-400 transition-transform group-hover:translate-x-0.5"
        >
          →
        </span>
      </div>
    </Link>
  );
}
