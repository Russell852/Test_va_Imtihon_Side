import { useSyncExternalStore } from "react";

const subscribe = () => () => {};

// false on the server and during hydration, true once React runs in the browser.
// Forms keep their submit button disabled until then: a native submit before
// hydration would send the fields (passwords too) in the URL.
export function useHydrated() {
  return useSyncExternalStore(
    subscribe,
    () => true,
    () => false,
  );
}
