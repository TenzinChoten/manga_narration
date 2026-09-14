import Link from "next/link";
import type { ChapterSummary } from "@/lib/types";

interface ChapterCardProps {
  projectId: number;
  chapter: ChapterSummary;
}

export function ChapterCard({ projectId, chapter }: ChapterCardProps) {
  return (
    <Link
      href={`/projects/${projectId}/chapters/${chapter.id}`}
      className="block rounded-lg border border-stone-200 bg-white px-5 py-4 transition-colors hover:border-stone-300"
    >
      <div className="flex items-baseline justify-between gap-4">
        <div>
          <p className="text-sm text-stone-500">Chapter {chapter.chapter_number}</p>
          <h3 className="mt-1 text-base font-medium text-stone-900">
            {chapter.title || "Untitled chapter"}
          </h3>
        </div>
        <span className="text-sm text-stone-500">{chapter.page_count} pages</span>
      </div>
    </Link>
  );
}
