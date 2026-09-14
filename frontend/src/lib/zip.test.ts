import { describe, expect, it } from "vitest";
import JSZip from "jszip";
import { countZipImages, isZipFile } from "./zip";

describe("zip helpers", () => {
  it("detects zip files by extension", () => {
    expect(isZipFile(new File(["x"], "chapter.zip"))).toBe(true);
    expect(isZipFile(new File(["x"], "chapter.rar"))).toBe(false);
  });

  it("counts supported images inside a zip", async () => {
    const archive = new JSZip();
    archive.file("001.jpg", "fake");
    archive.file("002.png", "fake");
    archive.file("notes.txt", "ignore");
    const blob = await archive.generateAsync({ type: "blob" });
    const file = new File([blob], "chapter.zip", { type: "application/zip" });

    await expect(countZipImages(file)).resolves.toBe(2);
  });
});
