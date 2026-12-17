"""Validation and lookup for the Austin synthetic dataset."""

import math
import re
from dataclasses import dataclass
from datetime import datetime

from shapely.geometry import Point, shape
from shapely.geometry.base import BaseGeometry


UTC_TIMESTAMP = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}(?:\.[0-9]{1,6})?Z")


class InvalidRequest(ValueError):
    def __init__(self, message, fields=None):
        super().__init__(message)
        self.fields = {} if fields is None else fields

    def response(self):
        return {"error": {"code": "invalid_request", "message": str(self), "fields": self.fields}}


def parse_timestamp(value):
    if not isinstance(value, str) or UTC_TIMESTAMP.fullmatch(value) is None:
        raise ValueError("Expected a UTC timestamp with seconds and a trailing Z.")
    return datetime.fromisoformat(value)


def is_finite_number(value):
    return type(value) is int or (type(value) is float and math.isfinite(value))


@dataclass(frozen=True)
class Flight:
    latitude: float
    longitude: float
    planned_at: datetime
    altitude: int | float


def validate_request(body):
    if not isinstance(body, dict):
        raise InvalidRequest("Send a JSON object.")

    latitude = body.get("latitude")
    longitude = body.get("longitude")
    altitude = body.get("altitudeFtAgl")
    fields = {}
    if not is_finite_number(latitude) or not -90 <= latitude <= 90:
        fields["latitude"] = "Enter a latitude between −90 and 90 degrees."
    if not is_finite_number(longitude) or not -180 <= longitude <= 180:
        fields["longitude"] = "Enter a longitude between −180 and 180 degrees."
    try:
        planned_at = parse_timestamp(body.get("plannedAt"))
    except ValueError:
        fields["plannedAt"] = "Enter a valid UTC flight time with seconds and a trailing Z."
    if not is_finite_number(altitude) or altitude < 0:
        fields["altitudeFtAgl"] = "Enter an altitude of zero or more feet AGL."
    if fields:
        raise InvalidRequest("Check the highlighted fields.", fields)
    return Flight(latitude, longitude, planned_at, altitude)


@dataclass(frozen=True)
class Restriction:
    id: str
    geometry: BaseGeometry
    max_altitude: int | float
    starts_at: datetime | None
    ends_at: datetime | None
    sources: list[dict]

    @classmethod
    def from_record(cls, record):
        if record["ruleType"] != "altitude_limit":
            raise ValueError(f"Unsupported synthetic rule type for {record['id']}")
        starts_at = record["startsAt"]
        ends_at = record["endsAt"]
        return cls(
            record["id"],
            shape(record["geometry"]),
            record["maxAltitudeFtAgl"],
            parse_timestamp(starts_at) if starts_at is not None else None,
            parse_timestamp(ends_at) if ends_at is not None else None,
            record["sources"],
        )

    def applies(self, flight, point):
        return (
            flight.altitude > self.max_altitude
            and (self.starts_at is None or flight.planned_at >= self.starts_at)
            and (self.ends_at is None or flight.planned_at < self.ends_at)
            and self.geometry.covers(point)
        )

    def explanation(self):
        timed = "timed " if self.starts_at is not None or self.ends_at is not None else ""
        return f"The planned altitude exceeds the {self.max_altitude} ft AGL {timed}sample limit."


def response(status, reason, restriction_ids, sources):
    unique_sources = {source["id"]: source for source in sources}
    return {
        "status": status,
        "reason": reason,
        "matchedRestrictionIds": restriction_ids,
        "sources": [unique_sources[source_id] for source_id in sorted(unique_sources)],
    }


class FlightLookup:
    def __init__(self, dataset):
        self.coverage = shape(dataset["coverage"]["geometry"])
        self.coverage_sources = dataset["coverage"]["sources"]
        self.restrictions = sorted(
            (Restriction.from_record(record) for record in dataset["restrictions"]),
            key=lambda restriction: restriction.id,
        )

    def check(self, body):
        flight = validate_request(body)
        point = Point(flight.longitude, flight.latitude)
        if not self.coverage.covers(point):
            return response("unknown", "The pin is outside the demo coverage area.", [], [])

        matches = [rule for rule in self.restrictions if rule.applies(flight, point)]
        if not matches:
            return response(
                "no_restriction_found",
                "No sample rule applies at the selected location, time, and altitude.",
                [],
                self.coverage_sources,
            )
        return response(
            "restriction_applies",
            " ".join(rule.explanation() for rule in matches),
            [rule.id for rule in matches],
            (source for rule in matches for source in rule.sources),
        )
