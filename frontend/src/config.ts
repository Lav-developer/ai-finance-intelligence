export const API_BASE: string =
  (import.meta.env.VITE_API_BASE as string | undefined) ?? "/api/v1";

export const DEFAULT_CURRENCY = "INR";
