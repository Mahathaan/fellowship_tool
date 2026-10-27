import { create } from "zustand";
import { get, ApiError } from "./api";
import type { Bootstrap } from "./types";

interface SessionState {
  session: Bootstrap | null;
  status: "loading" | "guest" | "ready";
  load: () => Promise<void>;
}

export const useSession = create<SessionState>((set) => ({
  session: null,
  status: "loading",
  load: async () => {
    try {
      const session = await get<Bootstrap>(
        "fellowship_tool.nyaaya_fellowship.pwa.bootstrap"
      );
      set({ session, status: "ready" });
    } catch (e) {
      if (e instanceof ApiError && (e.status === 403 || e.status === 401)) {
        set({ session: null, status: "guest" });
      } else {
        throw e;
      }
    }
  },
}));
