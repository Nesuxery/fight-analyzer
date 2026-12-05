"""AI judging under the ABC 2025 criteria (v2 Bölüm 4): every round scored by three virtual
judges under the 10-Point Must System, its confidence (Monte Carlo) and the match outcome.

Always an AI estimate, never an official result. A finish the user entered or confirmed comes
before the cards; a finish found in the recording is only a suggestion until the user confirms
it. Momentum is not read anywhere.

    judge(case, weights, feature_settings) -> JudgingResult      the engine (engine.py)
    judge_analysis(job_id, inputs, rounds, bout, match, settings)  an analysis, cached (analysis.py)
    live_round(job_id, prepare, rounds, bout, match, settings, frame)  the live round card (live.py)
    python -m fight_analyzer.judging <job_id> [--json]           the result on the command line

Modules: weights/ (versioned weights file), round_input.py (a round's input), rules.py (one
judge, one round), montecarlo.py, levels.py, finish.py (finish suggestion), outcome.py (the
match), engine.py (all of it), analysis.py (the Case of an analysis and the result cache), live.py
(the round at the playback moment, from what is known by then).
"""

from __future__ import annotations

from .analysis import case_of, judge_analysis, track_by_round
from .engine import ENGINE_VERSION, Case, RoundSlot, judge
from .live import live_round

__all__ = ["ENGINE_VERSION", "Case", "RoundSlot", "case_of", "judge", "judge_analysis", "live_round",
           "track_by_round"]
