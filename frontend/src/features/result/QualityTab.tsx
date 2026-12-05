import type { ReactNode } from "react";
import { QUALITY_TAB_LABELS as L } from "../../labels";
import type { CornerNames } from "../../labels";
import type { Side } from "../../model/analysis";
import { SectionHeading } from "../../ui";

/**
 * "Veri kalitesi" (formerly "Kimlik takibi", v2 Bölüm 5.7): how well both identities were followed
 * over the chosen stretch, side by side, then the identity lanes and log. The parts come from the
 * result screen (scope control, the two summaries, lanes, log).
 */
export function QualityTab({ names, scope, red, blue, children }: {
  names: CornerNames;
  /** The scope control. */
  scope: ReactNode;
  /** The two summaries (TrackQuality); null without tracking data. */
  red: ReactNode;
  blue: ReactNode;
  /** Identity lanes and log. */
  children?: ReactNode;
}) {
  const side = (s: Side, body: ReactNode) => (
    <div className={`qtab__side qtab__side--${s}`}>
      <h3 className="qtab__name"><span className={`qtab__corner qtab__corner--${s}`} aria-hidden="true" />{names[s]}</h3>
      {body ?? <p className="tq__scope">{L.noTracking}</p>}
    </div>
  );
  return (
    <section className="qtab" aria-label={L.region}>
      <SectionHeading level={2} title={L.title} description={L.lead} />
      {scope}
      <div className="qtab__sides">
        {side("red", red)}
        {side("blue", blue)}
      </div>
      {children}
    </section>
  );
}
