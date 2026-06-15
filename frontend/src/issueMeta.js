export const issueMeta = {
  TITLE_MISSING: { label: "Missing title", severity: "high" },
  TITLE_TOO_SHORT: { label: "Title too short", severity: "medium" },
  TITLE_TOO_LONG: { label: "Title too long", severity: "medium" },
  META_DESCRIPTION_MISSING: { label: "Missing meta description", severity: "high" },
  META_DESCRIPTION_TOO_SHORT: { label: "Meta description too short", severity: "medium" },
  META_DESCRIPTION_TOO_LONG: { label: "Meta description too long", severity: "medium" },
  H1_MISSING: { label: "Missing H1", severity: "high" },
  MULTIPLE_H1: { label: "Multiple H1 tags", severity: "medium" },
  CANONICAL_MISSING: { label: "Missing canonical", severity: "medium" },
  NOINDEX: { label: "Noindex detected", severity: "high" },
  NON_200: { label: "Non-200 status", severity: "high" },
  PAGE_TOO_LARGE: { label: "Page larger than 2MB", severity: "medium" },
  FETCH_FAILED: { label: "Fetch failed", severity: "high" },
};

export function getIssueMeta(issue) {
  return issueMeta[issue] || { label: issue.replaceAll("_", " ").toLowerCase(), severity: "low" };
}
