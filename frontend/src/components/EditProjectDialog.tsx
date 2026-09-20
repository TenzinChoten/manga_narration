"use client";

import { useState } from "react";

interface EditProjectDialogProps {
  open: boolean;
  initialName: string;
  busy?: boolean;
  onSave: (newName: string) => Promise<void> | void;
  onCancel: () => void;
}

interface EditProjectModalContentProps {
  initialName: string;
  busy?: boolean;
  onSave: (newName: string) => Promise<void> | void;
  onCancel: () => void;
}

function EditProjectModalContent({
  initialName,
  busy = false,
  onSave,
  onCancel,
}: EditProjectModalContentProps) {
  const [name, setName] = useState(initialName);
  const [validationError, setValidationError] = useState<string | null>(null);

  async function handleSubmit(event: React.FormEvent) {
    event.preventDefault();
    const trimmed = name.trim();
    if (!trimmed) {
      setValidationError("Project name cannot be empty.");
      return;
    }
    setValidationError(null);
    await onSave(trimmed);
  }

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center bg-stone-950/70 p-4"
      role="dialog"
      aria-modal="true"
      aria-labelledby="edit-project-title"
      onClick={busy ? undefined : onCancel}
    >
      <div
        className="w-full max-w-md rounded-lg border border-stone-200 bg-white p-6 shadow-lg"
        onClick={(event) => event.stopPropagation()}
      >
        <h2
          id="edit-project-title"
          className="text-lg font-medium text-stone-900"
        >
          Edit project name
        </h2>

        <form onSubmit={handleSubmit} className="mt-4 space-y-4">
          <div>
            <label
              htmlFor="edit-project-name"
              className="block text-sm font-medium text-stone-700"
            >
              Name
            </label>
            <input
              id="edit-project-name"
              type="text"
              value={name}
              onChange={(e) => {
                setName(e.target.value);
                if (validationError) {
                  setValidationError(null);
                }
              }}
              disabled={busy}
              autoFocus
              className="mt-1.5 w-full rounded-md border border-stone-300 px-3 py-2 text-sm text-stone-900 focus:border-stone-500 focus:outline-none focus:ring-1 focus:ring-stone-500 disabled:opacity-50"
            />
            {validationError ? (
              <p className="mt-1 text-xs text-red-600">{validationError}</p>
            ) : null}
          </div>

          <div className="flex justify-end gap-3 pt-2">
            <button
              type="button"
              onClick={onCancel}
              disabled={busy}
              className="rounded-md border border-stone-300 bg-white px-4 py-2 text-sm font-medium text-stone-700 hover:bg-stone-50 disabled:opacity-50"
            >
              Cancel
            </button>
            <button
              type="submit"
              disabled={busy || !name.trim()}
              className="rounded-md bg-stone-900 px-4 py-2 text-sm font-medium text-white hover:bg-stone-800 disabled:opacity-50"
            >
              {busy ? "Saving..." : "Save changes"}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}

export function EditProjectDialog({
  open,
  initialName,
  busy = false,
  onSave,
  onCancel,
}: EditProjectDialogProps) {
  if (!open) {
    return null;
  }

  return (
    <EditProjectModalContent
      key={initialName}
      initialName={initialName}
      busy={busy}
      onSave={onSave}
      onCancel={onCancel}
    />
  );
}
