import { MOMENTUM_NOTE, RESULT_LABELS, UI_LABELS } from "../../labels";
import { DemoTag, HelpTip } from "../../ui";

const M = RESULT_LABELS.momentum;

/**
 * The experimental momentum at the playback moment, in the "Olaylar ve momentum" tab (v2 Bölüm
 * 5.7; it used to sit between the fighters' names on top, where it read like a win probability).
 * A dark box with small white numbers; the shares are the text, the red and blue fills only
 * picture them. The formula is unchanged and scores nothing.
 */
export function MomentumBar({ red, demo, insufficient = false, excluded = false }: {
  /** Red corner's share in whole percent (blue = 100 - red); null without data. */
  red: number | null;
  demo: boolean;
  insufficient?: boolean;
  /** The presented frame is in an excluded part. */
  excluded?: boolean;
}) {
  return (
    <div className="momentum">
      <div className="momentum__label">
        <span className="display">{M.title}</span>
        <HelpTip label={UI_LABELS.help(M.title)} side="bottom">{M.help}</HelpTip>
        <span className="tag tag--muted">{M.experimental}</span>
        {demo && <DemoTag small />}
        {excluded && <span className="tag tag--muted" title={M.excludedHelp}>{M.excluded}</span>}
        {insufficient && !excluded && <span className="tag tag--amber" title={M.insufficientHelp}>{M.insufficient}</span>}
      </div>
      <div className="momentum__bar" role="meter" aria-label={M.meter}
           aria-valuemin={0} aria-valuemax={100} aria-valuenow={red ?? undefined}
           aria-valuetext={red === null ? M.noData : M.shares(red, 100 - red)}>
        <span className="momentum__num momentum__num--red num">{red === null ? UI_LABELS.noValue : `${red}%`}</span>
        <div className="momentum__track">
          {red === null ? <span className="momentum__none" /> : (
            <>
              <span className="momentum__fill momentum__fill--red" style={{ width: `${red}%` }} />
              <span className="momentum__fill momentum__fill--blue" style={{ width: `${100 - red}%` }} />
            </>
          )}
          <span className="momentum__mid" aria-hidden="true" />
        </div>
        <span className="momentum__num momentum__num--blue num">{red === null ? UI_LABELS.noValue : `${100 - red}%`}</span>
      </div>
      <p className="momentum__caption">{MOMENTUM_NOTE}</p>
    </div>
  );
}
