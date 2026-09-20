"use client";

interface DeleteProjectConfirmDialogProps {
  projectName: string;
  chapterCount?: number;
  open: boolean;
  busy?: boolean;
  onConfirm: () => void;
  onCancel: () => void;
}

export function DeleteProjectConfirmDialog({
  projectName,
  chapterCount,
  open,
  busy = false,
  onConfirm,
  onCancel,
}: DeleteProjectConfirmDialogProps) {
  if (!open) {
    return null;
  }

  const chaptersText =
    chapterCount !== undefined
      ? chapterCount === 1
        ? "1 chapter"
        : `${chapterCount} chapters`
      : "all chapters";

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center bg-stone-950/70 p-4"
      role="dialog"
      aria-modal="true"
      aria-labelledby="delete-project-title"
      onClick={busy ? undefined : onCancel}
    >
      <div
        className="w-full max-w-md rounded-lg border border-stone-200 bg-white p-6 shadow-lg"
        onClick={(event) => event.stopPropagation()}
      >
        <h2
          id="delete-project-title"
          className="text-lg font-medium text-stone-900"
        >
          Delete &ldquo;{projectName}&rdquo;?
        </h2>
        <p className="mt-2 text-sm text-stone-600">
          This will permanently delete this project, including {chaptersText},
          all pages, and associated data from storage and the database. This
          action cannot be undone.
        </p>
        <div className="mt-6 flex justify-end gap-3">
          <button
            type="button"
            onClick={onCancel}
            disabled={busy}
            className="rounded-md border border-stone-300 bg-white px-4 py-2 text-sm font-medium text-stone-700 hover:bg-stone-50 disabled:opacity-50"
          >
            Cancel
          </button>
          <button
            type="button"
            onClick={onConfirm}
            disabled={busy}
            className="rounded-md border border-red-200 bg-red-600 px-4 py-2 text-sm font-medium text-white hover:bg-red-700 disabled:opacity-50"
          >
            {busy ? "Deleting..." : "Delete project"}
          </button>
        </div>
      </div>
    </div>
  );
}
