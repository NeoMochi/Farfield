// The career (company, fleet, jobs) shared by every screen.
import { createContext, useCallback, useContext, useMemo, type ReactNode } from "react";
import { careerApi, useCareer, type ActiveJob, type Aircraft, type CareerState, type Company, type Job, type LiveState } from "./api";
import { useToast } from "./format";

interface CareerCtx {
  career: CareerState | null;
  company: Company | null;
  aircraft: Aircraft | null;
  /** The active job, with live progress from the WebSocket. */
  active: ActiveJob | null;
  accept: (job: Job) => Promise<boolean>;
  cancel: () => Promise<void>;
  refresh: () => Promise<void>;
  dismiss: () => Promise<void>;
  setAircraft: (typeId: string) => Promise<void>;
  reset: () => Promise<void>;
}

const Ctx = createContext<CareerCtx | null>(null);

export function CareerProvider({ live, children }: { live: LiveState; children: ReactNode }) {
  const toast = useToast();
  const { career, setCareer, reload } = useCareer(live.career_rev);

  const run = useCallback(
    async <T,>(fn: () => Promise<T>): Promise<T | undefined> => {
      try {
        return await fn();
      } catch (e) {
        toast(e instanceof Error ? e.message : String(e));
        return undefined;
      } finally {
        reload();
      }
    },
    [toast, reload],
  );

  const value = useMemo<CareerCtx>(
    () => ({
      career,
      company: career?.company ?? null,
      aircraft: career?.fleet[0] ?? null,
      // Live progress while connected; otherwise the last fetched state.
      active: live.career_rev ? live.job : (career?.active ?? null),
      accept: async (job) => (await run(() => careerApi.accept(job.id))) !== undefined,
      cancel: async () => {
        await run(() => careerApi.cancel());
      },
      refresh: async () => {
        const c = await run(() => careerApi.refresh());
        if (c) setCareer(c);
      },
      dismiss: async () => {
        const c = await run(() => careerApi.dismiss());
        if (c) setCareer(c);
      },
      setAircraft: async (typeId) => {
        const c = await run(() => careerApi.setAircraft(typeId));
        if (c) setCareer(c);
      },
      reset: async () => {
        const c = await run(() => careerApi.reset());
        if (c) setCareer(c);
      },
    }),
    [career, live.job, live.career_rev, run, setCareer],
  );

  return <Ctx.Provider value={value}>{children}</Ctx.Provider>;
}

export function useCareerCtx(): CareerCtx {
  const c = useContext(Ctx);
  if (!c) throw new Error("useCareerCtx outside CareerProvider");
  return c;
}

/** Money you keep from a job: pay minus estimated costs. */
export const earn = (j: Job) => j.pay_gbp - j.estimated_costs_gbp;

export const legsLeft = (a: ActiveJob) => a.job.legs.length - a.next_leg;

/** "12 min" / "1 h 05 min" */
export function minutes(m: number): string {
  const r = Math.round(m);
  if (r < 60) return `${r} min`;
  return `${Math.floor(r / 60)} h ${String(r % 60).padStart(2, "0")} min`;
}
