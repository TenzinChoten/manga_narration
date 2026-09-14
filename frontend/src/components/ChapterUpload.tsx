"use client";

import Link from "next/link";
import { useState } from "react";
import { ApiError } from "@/lib/api/client";
import { uploadChapterZip } from "@/lib/api/chapters";
import { countZipImages, isZipFile } from "@/lib/zip";
import type { ChapterIngestionResult } from "@/lib/types";
import { FileDropzone } from "./FileDropzone";
import { UploadProgress } from "./UploadProgress";

interface ChapterUploadProps {
  projectId: number;
  projectName: string;
}

type UploadState = "idle" | "selected" | "uploading" | "success" | "error";

function humanizeError(error: unknown): string {
  if (error instanceof ApiError) {
    if (error.status === 409) {
      return "This chapter already exists.";
    }
    return error.message;
  }
  return "The chapter could not be uploaded. Please try again.";
}

export function ChapterUpload({ projectId, projectName }: ChapterUploadProps) {
  const [chapterNumber, setChapterNumber] = useState("");
  const [title, setTitle] = useState("");
  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [detectedPages, setDetectedPages] = useState<number | null>(null);
  const [uploadState, setUploadState] = useState<UploadState>("idle");
  const [progress, setProgress] = useState(0);
  const [error, setError] = useState<string | null>(null);
  const [result, setResult] = useState<ChapterIngestionResult | null>(null);

  async function handleFileSelected(file: File) {
    setError(null);
    setResult(null);

    if (!isZipFile(file)) {
      setSelectedFile(null);
      setDetectedPages(null);
      setUploadState("error");
      setError("Please select a .zip file.");
      return;
    }

    setSelectedFile(file);
    setUploadState("selected");

    try {
      const count = await countZipImages(file);
      setDetectedPages(count);
      if (count === 0) {
        setUploadState("error");
        setError("The ZIP does not contain any supported image files.");
      }
    } catch {
      setDetectedPages(null);
    }
  }

  async function handleUpload(event: React.FormEvent) {
    event.preventDefault();
    setError(null);

    const parsedChapterNumber = Number(chapterNumber);
    if (!Number.isInteger(parsedChapterNumber) || parsedChapterNumber < 1) {
      setUploadState("error");
      setError("Enter a valid chapter number.");
      return;
    }

    if (!selectedFile) {
      setUploadState("error");
      setError("Select a ZIP file to upload.");
      return;
    }

    setUploadState("uploading");
    setProgress(0);

    try {
      const response = await uploadChapterZip(projectId, {
        chapterNumber: parsedChapterNumber,
        title: title.trim() || undefined,
        file: selectedFile,
        onProgress: setProgress,
      });
      setResult(response);
      setUploadState("success");
    } catch (err) {
      setUploadState("error");
      setError(humanizeError(err));
    }
  }

  return (
    <div className="space-y-8">
      <div>
        <Link
          href={`/projects/${projectId}`}
          className="text-sm text-stone-500 hover:text-stone-700"
        >
          ← {projectName}
        </Link>
        <h1 className="mt-4 text-2xl font-medium tracking-tight">Upload Chapter</h1>
      </div>

      <form onSubmit={handleUpload} className="space-y-6">
        <div className="grid gap-4 sm:grid-cols-2">
          <div>
            <label htmlFor="chapter-number" className="block text-sm font-medium">
              Chapter number
            </label>
            <input
              id="chapter-number"
              type="number"
              min={1}
              required
              value={chapterNumber}
              onChange={(event) => setChapterNumber(event.target.value)}
              className="mt-2 w-full rounded-md border border-stone-300 px-3 py-2 text-sm"
              disabled={uploadState === "uploading"}
            />
          </div>
          <div>
            <label htmlFor="chapter-title" className="block text-sm font-medium">
              Title (optional)
            </label>
            <input
              id="chapter-title"
              type="text"
              value={title}
              onChange={(event) => setTitle(event.target.value)}
              className="mt-2 w-full rounded-md border border-stone-300 px-3 py-2 text-sm"
              disabled={uploadState === "uploading"}
            />
          </div>
        </div>

        {uploadState === "success" && result ? (
          <div className="rounded-lg border border-green-200 bg-green-50 px-5 py-4">
            <p className="text-sm font-medium text-green-800">Chapter uploaded</p>
            <p className="mt-2 text-sm text-green-700">
              Chapter {result.chapter_number}
              {result.title ? ` · ${result.title}` : ""}
            </p>
            <p className="mt-1 text-sm text-green-700">{result.pages.length} pages</p>
            <div className="mt-4 flex flex-wrap gap-3">
              <Link
                href={`/projects/${projectId}/chapters/${result.id}/view`}
                className="inline-flex rounded-md bg-green-900 px-4 py-2 text-sm font-medium text-white"
              >
                View
              </Link>
              <Link
                href={`/projects/${projectId}/chapters/${result.id}`}
                className="inline-flex text-sm font-medium text-green-900 underline"
              >
                All pages
              </Link>
            </div>
          </div>
        ) : (
          <>
            {selectedFile && uploadState !== "idle" ? (
              <div className="rounded-lg border border-stone-200 bg-white px-5 py-4">
                <p className="text-sm font-medium text-stone-900">
                  ✓ {selectedFile.name}
                </p>
                {detectedPages !== null ? (
                  <p className="mt-1 text-sm text-stone-500">
                    {detectedPages} page{detectedPages === 1 ? "" : "s"} detected
                  </p>
                ) : null}
                <button
                  type="button"
                  className="mt-3 text-sm text-stone-600 underline"
                  onClick={() => {
                    setSelectedFile(null);
                    setDetectedPages(null);
                    setUploadState("idle");
                    setError(null);
                  }}
                  disabled={uploadState === "uploading"}
                >
                  Change file
                </button>
              </div>
            ) : (
              <FileDropzone
                onFileSelected={handleFileSelected}
                disabled={uploadState === "uploading"}
              />
            )}

            {uploadState === "uploading" ? <UploadProgress percent={progress} /> : null}

            {error ? (
              <p className="rounded-lg border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-700">
                {error}
              </p>
            ) : null}

            <div className="flex justify-end">
              <button
                type="submit"
                disabled={uploadState === "uploading" || detectedPages === 0}
                className="rounded-md bg-stone-900 px-5 py-2.5 text-sm font-medium text-white disabled:opacity-60"
              >
                {uploadState === "uploading" ? "Uploading..." : "Upload Chapter"}
              </button>
            </div>
          </>
        )}
      </form>
    </div>
  );
}
