// The match outcome as one line of text: the "Özet" title, the decision card's neutral title and the
// history list (kept apart from the components so the upload screen does not load them).
import type { Corner, FinishSuggestion, MatchOutcome } from "../../contracts/generated";
import { DECISION_LABELS as D, JUDGING_LABELS as J } from "../../labels";
import type { CornerNames } from "../../labels";
import { outcomeKind, roundClock } from "../../model/judging";

export function outcomeTitle(o: MatchOutcome, s: FinishSuggestion | null, names: CornerNames): string {
  const who = (c: Corner | null) => (c ? names[c] : null);
  const type = o.decision_type ? J.decisionTypes[o.decision_type] : "";
  switch (outcomeKind(o)) {
    case "finish":
      return J.outcome.finish(who(o.winner) ?? "—", o.method ? J.method[o.method] : "", o.round, roundClock(o.time_s));
    case "finish_suggested":
      return J.outcome.suggested(o.round ?? s?.round ?? 0, roundClock(o.time_s),
                                 s ? J.suggestedMethod[s.method] : J.suggestedMethod.unknown);
    case "decision":
      return J.outcome.decision(who(o.winner), type);
    case "technical_decision":
      return J.outcome.technical(who(o.winner), type);
    case "no_contest":
      return J.outcome.noContest;
    case "dq":
      return J.outcome.dq(who(o.winner) ?? "—");
    case "incomplete":
      return J.outcome.incomplete(o.through_round, who(o.leader));
    case "withheld": {
      const r = o.summary_reasons.find((x) => x.code === "unmeasured_pivotal");
      return J.outcome.withheld(String(r?.params.rounds ?? ""));
    }
  }
}

/** The outcome in one line, without the cards (the history list): "X kazandı · KO/TKO · R2 3:32". */
export function outcomeLine(o: MatchOutcome, names: CornerNames): string {
  const who = (c: Corner | null) => (c ? names[c] : null);
  const type = o.decision_type ? J.decisionTypes[o.decision_type] : null;
  const at = o.round ? `R${o.round}${o.time_s === null ? "" : ` ${roundClock(o.time_s)}`}` : null;
  const join = (xs: (string | null | false | undefined)[]) => xs.filter((x): x is string => !!x).join(" · ");
  switch (outcomeKind(o)) {
    case "finish":
      return join([who(o.winner) && D.won(who(o.winner)!), o.method && J.stopMethod[o.method], at]);
    case "decision":
      return join([who(o.winner) ? D.won(who(o.winner)!) : null, type]);
    case "technical_decision":
      return join([who(o.winner) && D.won(who(o.winner)!), D.technical, type]);
    case "dq":
      return join([who(o.winner) && D.won(who(o.winner)!), D.dq]);
    case "finish_suggested":
      return `${D.suggestedShort(o.round ?? 0, roundClock(o.time_s))} — ${D.awaiting}`;
    default:
      return outcomeTitle(o, null, names);
  }
}

