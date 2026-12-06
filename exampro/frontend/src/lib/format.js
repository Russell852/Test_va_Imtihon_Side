// Dates come from the API in UTC; always show them in Tashkent time.
const TZ = "Asia/Tashkent";

const dateFormat = new Intl.DateTimeFormat("uz-UZ", {
  timeZone: TZ,
  day: "2-digit",
  month: "2-digit",
  year: "numeric",
});

const dateTimeFormat = new Intl.DateTimeFormat("uz-UZ", {
  timeZone: TZ,
  day: "2-digit",
  month: "2-digit",
  year: "numeric",
  hour: "2-digit",
  minute: "2-digit",
  hour12: false,
});

export function formatDate(iso) {
  return iso ? dateFormat.format(new Date(iso)) : "";
}

export function formatDateTime(iso) {
  return iso ? dateTimeFormat.format(new Date(iso)) : "";
}

// Tashkent is UTC+5 all year (no daylight saving time).
const TZ_OFFSET = "+05:00";
const TZ_OFFSET_MS = 5 * 60 * 60 * 1000;

// ISO (UTC) -> value for <input type="datetime-local">, in Tashkent time.
export function toTashkentInput(iso) {
  if (!iso) return "";
  return new Date(new Date(iso).getTime() + TZ_OFFSET_MS).toISOString().slice(0, 16);
}

// <input type="datetime-local"> value (Tashkent time) -> ISO string with offset.
export function fromTashkentInput(value) {
  return value ? `${value}:00${TZ_OFFSET}` : null;
}

// Seconds -> { d, h, m } for "2 kun 3 soat 5 daqiqa" style texts.
export function splitDuration(totalSeconds) {
  const minutes = Math.max(0, Math.ceil(totalSeconds / 60));
  return { d: Math.floor(minutes / 1440), h: Math.floor((minutes % 1440) / 60), m: minutes % 60 };
}
