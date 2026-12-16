import { useCallback, useRef, useState } from "react";
import { api } from "../api/client";
import type { Job, UserScorecard } from "../contracts/generated";
import { withChoice } from "../model/userCard";
import type { UserChoice } from "../model/userCard";

/**
 * "Kendi kartın" of one analysis: every pick is shown at once and saved in order (PUT /user-card with
 * the whole card), so quick picks in several rounds never overwrite each other. Once the last save
 * is back, the stored card of the job is what is shown again; a failed save goes back to it too.
 */
export function useUserCard(job: Job, onJob: (job: Job) => void) {
  const [draft, setDraft] = useState<UserScorecard | null>(null);
  const [problem, setProblem] = useState<string | null>(null);
  const [pending, setPending] = useState(0);
  const latest = useRef<UserScorecard | null>(null);
  const chain = useRef<Promise<unknown>>(Promise.resolve());
  const count = useRef(0);
  const card = draft ?? job.user_card ?? null;
  latest.current = card;

  const change = useCallback((round: number, choice: UserChoice | null) => {
    const next = withChoice(latest.current, round, choice);
    latest.current = next;
    setDraft(next);
    setProblem(null);
    count.current += 1;
    setPending(count.current);
    chain.current = chain.current.then(() => api.setUserCard(job.job_id, next)).then((updated) => {
      // every save sends the whole card: one that arrives stores the earlier picks too
      setProblem(null);
      onJob(updated);
    }, (e: unknown) => {
      setProblem(e instanceof Error ? e.message : String(e));
    }).finally(() => {
      count.current -= 1;
      setPending(count.current);
      if (count.current === 0) setDraft(null);
    });
  }, [job.job_id, onJob]);

  return { card, busy: pending > 0, problem, change };
}
