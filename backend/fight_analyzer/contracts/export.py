"""Write the combined JSON Schema of all top-level contracts.

    python -m fight_analyzer.contracts.export          # write
    python -m fight_analyzer.contracts.export --check  # exit 1 if out of date

It also writes calibration/schema.json: the calibration files and the evaluation report (v2
Bölüm 6), which are not part of the analysis schema (no TypeScript types, no schema version).

The file is named after the major version (fight-analyzer.v2.schema.json). The file of an
earlier major version stays in shared/schemas, marked as old and no longer generated, so files
exported before can still be checked against it (`schema_path` picks the file by a document's
`schema_version`).
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from pydantic.json_schema import models_json_schema

from . import (
    COCO17_KEYPOINT_NAMES,
    AutoExclusionEdits,
    BoutConfig,
    BroadcastTimeline,
    RoundEdits,
    ScorebugRegion,
    ErrorResponse,
    AnalysisExport,
    CorrectionList,
    CorrectionRequest,
    EventTimeline,
    FeatureReport,
    ExportRequest,
    MatchSetup,
    SegmentExclusions,
    MomentumTimeline,
    MotionTimeline,
    FighterNames,
    FighterSelection,
    SelectionCandidates,
    TrackingTimeline,
    TrackQualityReport,
    HealthResponse,
    Job,
    JudgingResult,
    JobList,
    JudgingOutcome,
    JudgingExport,
    LiveRound,
    OfficialResult,
    PoseCacheManifest,
    PoseChunk,
    PosePreview,
    PoseSequence,
    UploadLimits,
    UserScorecard,
)
from .calibration import CALIBRATION_FORMAT, CalibrationFight, CaseFixture, EvalReport, TuneReport
from .common import SCHEMA_VERSION

TOP_LEVEL_MODELS = (HealthResponse, Job, JobList, PoseSequence, PoseChunk, PosePreview,
                    PoseCacheManifest, UploadLimits, ErrorResponse, EventTimeline,
                    SelectionCandidates, FighterSelection, FighterNames, TrackingTimeline,
                    MotionTimeline, MomentumTimeline, ExportRequest, AnalysisExport,
                    SegmentExclusions, MatchSetup, BoutConfig, RoundEdits, ScorebugRegion,
                    BroadcastTimeline, AutoExclusionEdits, TrackQualityReport, CorrectionRequest,
                    CorrectionList, FeatureReport, JudgingResult, JudgingOutcome, LiveRound,
                    UserScorecard, OfficialResult, JudgingExport)

SCHEMA_DIR = Path(__file__).resolve().parents[3] / "shared" / "schemas"


def schema_path(version: str) -> Path:
    """The schema file a document of `version` (its `schema_version`) is checked against: one
    file per major version. Only the current one is generated (and checked by --check); an
    earlier one stays as it was last written, marked as old, for files exported before."""
    major = version.split(".")[0]
    if not major.isdigit():
        raise ValueError(f"not a schema version: {version!r}")
    path = SCHEMA_DIR / f"fight-analyzer.v{int(major)}.schema.json"
    if not path.is_file():
        raise FileNotFoundError(f"no schema for version {version}: {path.name}")
    return path


SCHEMA_PATH = SCHEMA_DIR / f"fight-analyzer.v{int(SCHEMA_VERSION.split('.')[0])}.schema.json"
CALIBRATION_SCHEMA_PATH = Path(__file__).resolve().parents[3] / "calibration" / "schema.json"


def build_schema() -> dict:
    _, defs = models_json_schema(
        [(model, "serialization") for model in TOP_LEVEL_MODELS],
        ref_template="#/$defs/{model}",
    )
    return {
        "$schema": "https://json-schema.org/draft/2020-12/schema",
        "title": "FightAnalyzerContracts",
        "description": f"MMA Fight Analyzer data contracts, schema version {SCHEMA_VERSION}.",
        "x-schema-version": SCHEMA_VERSION,
        "x-keypoint-order": list(COCO17_KEYPOINT_NAMES),
        "type": "object",
        "additionalProperties": False,
        "properties": {m.__name__: {"$ref": f"#/$defs/{m.__name__}"} for m in TOP_LEVEL_MODELS},
        "$defs": defs["$defs"],
    }


def render() -> str:
    return json.dumps(build_schema(), indent=2, ensure_ascii=False, sort_keys=True) + "\n"


def build_calibration_schema() -> dict:
    """A calibration file is the root (editors check calibration/fights/*.json against it through
    their "$schema" line); the evaluation report is in $defs."""
    _, defs = models_json_schema([(CalibrationFight, "validation"), (EvalReport, "serialization"),
                                  (CaseFixture, "serialization"), (TuneReport, "serialization")],
                                 ref_template="#/$defs/{model}")
    return {
        "$schema": "https://json-schema.org/draft/2020-12/schema",
        "title": "FightAnalyzerCalibration",
        "description": f"A calibration file of calibration/fights (format {CALIBRATION_FORMAT}); in $defs also the "
                       "evaluation report (EvalReport, calibration/reports/latest.json), the golden fixture "
                       "(CaseFixture) and the weight search (TuneReport, calibration/reports/tuning.json).",
        "x-format-version": CALIBRATION_FORMAT,
        "$ref": "#/$defs/CalibrationFight",
        "$defs": defs["$defs"],
    }


def render_calibration() -> str:
    return json.dumps(build_calibration_schema(), indent=2, ensure_ascii=False, sort_keys=True) + "\n"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="only verify the file is current")
    args = parser.parse_args()
    files = ((SCHEMA_PATH, render()), (CALIBRATION_SCHEMA_PATH, render_calibration()))
    if args.check:
        stale = [path for path, content in files
                 if (path.read_text(encoding="utf-8") if path.exists() else "") != content]
        for path in stale:
            print(f"{path} is out of date; run python -m fight_analyzer.contracts.export")
        if stale:
            return 1
        print(", ".join(path.name for path, _ in files) + " are up to date")
        return 0
    for path, content in files:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8", newline="\n")
        print(f"wrote {path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
