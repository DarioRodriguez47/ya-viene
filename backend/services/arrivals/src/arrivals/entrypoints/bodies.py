"""Response bodies of contracts/openapi/arrivals.yaml."""

from pydantic import BaseModel, ConfigDict
from pydantic.alias_generators import to_camel

from arrivals.application.get_accuracy import AccuracyReport
from arrivals.domain.measurement import HorizonAccuracy


class _Body(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, validate_by_name=True)


class BucketBody(_Body):
    horizon_minutes: str
    samples: int
    mean_absolute_error_seconds: float
    baseline_error_seconds: float
    interval_coverage: float

    @classmethod
    def of(cls, accuracy: HorizonAccuracy) -> "BucketBody":
        return cls(
            horizon_minutes=accuracy.horizon.label,
            samples=accuracy.samples,
            mean_absolute_error_seconds=accuracy.mean_absolute_error_seconds,
            baseline_error_seconds=accuracy.baseline_error_seconds,
            interval_coverage=accuracy.interval_coverage,
        )


class AccuracyBody(_Body):
    window_minutes: int
    observed_arrivals: int
    buckets: list[BucketBody]

    @classmethod
    def of(cls, report: AccuracyReport) -> "AccuracyBody":
        return cls(
            window_minutes=report.window_minutes,
            observed_arrivals=report.observed_arrivals,
            buckets=[BucketBody.of(bucket) for bucket in report.buckets],
        )
