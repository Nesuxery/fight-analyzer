"""The evaluation of the judging engine against official results (v2 Bölüm 6).

    python -m fight_analyzer.eval              # every file of calibration/fights -> calibration/reports
    python -m fight_analyzer.eval new --job ID # a file's skeleton from an analysis

The calibration files (contracts/calibration.py) hold what the user entered from public
sources: the official result, the official judges' cards and the official round statistics. The
evaluation reads the analyses of the data dir (FA_DATA_DIR) without writing anything there (it
works on a copy of the job database), judges them as the application does (judging/analysis.py
case_of, the user's corrections applied) and compares. Every AI number is an estimate.
"""

EVAL_VERSION = 1
