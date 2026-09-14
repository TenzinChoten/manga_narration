import JSZip from "jszip";

const IMAGE_EXTENSIONS = new Set([".jpg", ".jpeg", ".png", ".webp"]);

/** Count supported image files inside a ZIP for pre-upload UX hints. */
export async function countZipImages(file: File): Promise<number> {
  const archive = await JSZip.loadAsync(file);
  let count = 0;

  for (const [path, entry] of Object.entries(archive.files)) {
    if (entry.dir || path.includes("..") || path.startsWith("__MACOSX")) {
      continue;
    }

    const filename = path.split("/").pop()?.toLowerCase() ?? "";
    const extension = filename.includes(".")
      ? `.${filename.split(".").pop()}`
      : "";

    if (IMAGE_EXTENSIONS.has(extension)) {
      count += 1;
    }
  }

  return count;
}

/** Validate that a selected file is a ZIP archive. */
export function isZipFile(file: File): boolean {
  return file.name.toLowerCase().endsWith(".zip");
}
