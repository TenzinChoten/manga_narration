"use client";

import { useRef, useState } from "react";

interface FileDropzoneProps {
  onFileSelected: (file: File) => void;
  disabled?: boolean;
}

export function FileDropzone({ onFileSelected, disabled = false }: FileDropzoneProps) {
  const inputRef = useRef<HTMLInputElement>(null);
  const [dragging, setDragging] = useState(false);

  function handleFiles(fileList: FileList | null) {
    const file = fileList?.[0];
    if (file) {
      onFileSelected(file);
    }
  }

  return (
    <div
      className={`rounded-lg border border-dashed px-6 py-10 text-center transition-colors ${
        dragging
          ? "border-stone-400 bg-stone-100"
          : "border-stone-300 bg-stone-50"
      } ${disabled ? "opacity-60" : ""}`}
      onDragOver={(event) => {
        event.preventDefault();
        if (!disabled) {
          setDragging(true);
        }
      }}
      onDragLeave={() => setDragging(false)}
      onDrop={(event) => {
        event.preventDefault();
        setDragging(false);
        if (!disabled) {
          handleFiles(event.dataTransfer.files);
        }
      }}
    >
      <input
        ref={inputRef}
        type="file"
        accept=".zip,application/zip"
        aria-label="Choose ZIP file"
        className="sr-only"
        disabled={disabled}
        onChange={(event) => handleFiles(event.target.files)}
      />
      <p className="text-base font-medium text-stone-900">Upload chapter</p>
      <p className="mt-2 text-sm text-stone-500">Drop a ZIP file here or click to browse</p>
      <p className="mt-4 text-xs text-stone-400">ZIP containing manga page images</p>
      <button
        type="button"
        disabled={disabled}
        onClick={() => inputRef.current?.click()}
        className="mt-6 rounded-md border border-stone-300 bg-white px-4 py-2 text-sm font-medium text-stone-900"
      >
        Choose ZIP file
      </button>
    </div>
  );
}
