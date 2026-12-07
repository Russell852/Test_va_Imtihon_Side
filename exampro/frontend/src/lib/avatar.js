// Turns a picked image file into a small square data URL for the profile picture.
// The browser crops the center and scales to 256px, so the server stores ~20-60 KB.

const SIZE = 256;
const MAX_FILE_BYTES = 5 * 1024 * 1024;
const MAX_CHARS = 190_000; // backend limit is 200 000
const TYPES = ["image/png", "image/jpeg", "image/webp"];

export class AvatarError extends Error {
  constructor(kind) {
    super(kind);
    this.kind = kind; // "invalid" | "unreadable"
  }
}

function loadImage(file) {
  return new Promise((resolve, reject) => {
    const url = URL.createObjectURL(file);
    const img = new Image();
    img.onload = () => {
      URL.revokeObjectURL(url);
      resolve(img);
    };
    img.onerror = () => {
      URL.revokeObjectURL(url);
      reject(new AvatarError("unreadable"));
    };
    img.src = url;
  });
}

export async function fileToAvatar(file) {
  if (!file || !TYPES.includes(file.type) || file.size > MAX_FILE_BYTES) throw new AvatarError("invalid");
  const img = await loadImage(file);
  const side = Math.min(img.naturalWidth, img.naturalHeight);
  if (!side) throw new AvatarError("unreadable");

  const canvas = document.createElement("canvas");
  canvas.width = SIZE;
  canvas.height = SIZE;
  const ctx = canvas.getContext("2d");
  ctx.imageSmoothingQuality = "high";
  ctx.drawImage(img, (img.naturalWidth - side) / 2, (img.naturalHeight - side) / 2, side, side, 0, 0, SIZE, SIZE);

  // WebP where the browser can encode it (falls back to PNG otherwise), then JPEG if still too big.
  let data = canvas.toDataURL("image/webp", 0.85);
  if (!data.startsWith("data:image/webp") || data.length > MAX_CHARS) data = canvas.toDataURL("image/jpeg", 0.82);
  if (data.length > MAX_CHARS) data = canvas.toDataURL("image/jpeg", 0.6);
  if (data.length > MAX_CHARS) throw new AvatarError("invalid");
  return data;
}
