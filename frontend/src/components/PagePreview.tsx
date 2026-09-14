"use client";

import { getMediaUrl } from "@/lib/api/client";
import type { Page } from "@/lib/types";

interface PagePreviewProps {
  page: Page;
  onClose: () => void;
}

export function PagePreview({ page, onClose }: PagePreviewProps) {
  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center bg-stone-950/70 p-4"
      role="dialog"
      aria-modal="true"
      aria-label={`Page ${page.page_number} preview`}
      onClick={onClose}
    >
      <div
        className="max-h-[90vh] max-w-5xl overflow-auto rounded-lg bg-white p-3"
        onClick={(event) => event.stopPropagation()}
      >
        <img
          src={getMediaUrl(page.image_path)}
          alt={`Page ${page.page_number}`}
          className="mx-auto max-h-[80vh] w-auto"
        />
      </div>
    </div>
  );
}
