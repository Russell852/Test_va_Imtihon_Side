import strings from "@/lib/strings.uz";

const VERDICT_TONE = {
  accepted: "success",
  cancelled: "neutral",
  compile_error: "warning",
  internal_error: "warning",
};

// Badge tone for a submission verdict (anything else is a failure: red).
export function verdictTone(verdict) {
  return VERDICT_TONE[verdict] || "danger";
}

// Text for the submission state: "Navbatda..." / "Tekshirilmoqda..." / the verdict.
export function stateText(sub) {
  if (sub.status !== "done") return strings.submission.status[sub.status];
  return strings.submission.verdict[sub.verdict] || sub.verdict;
}

export const DEFAULT_CODE = `#include <bits/stdc++.h>
using namespace std;

int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);

    return 0;
}
`;
