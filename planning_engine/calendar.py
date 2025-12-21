# planning_engine/calendar.py

from typing import List, Dict, Optional
import logging
from datetime import timedelta
import pandas as pd

logger = logging.getLogger(__name__)


class AdvancedCalendar:
    """
    Enhanced calendar system for construction scheduling.

    Responsibilities:
    - Define working vs non-working days (workweek + holidays + holiday periods).
    - Provide workday-based date arithmetic (add_workdays, add_calendar_days).
    - Expose hours_per_day and shifts_per_day for duration / productivity logic.
    """

    def __init__(
        self,
        start_date: pd.Timestamp,
        holidays: Optional[List] = None,
        workweek: Optional[List[int]] = None,
        holiday_periods: Optional[List[Dict[str, str]]] = None,
        hours_per_day: float = 8.0,
        shifts_per_day: float = 1.0,
    ):
        """
        Args:
            start_date: Project start date (baseline for CPM and schedule).
            holidays: List of single-day holidays (any pandas-parsable date).
            workweek: List of weekday indices considered as workdays (0=Mon..6=Sun).
            holiday_periods: List of dicts {"start": "YYYY-MM-DD", "end": "YYYY-MM-DD"}.
            hours_per_day: Nominal productive hours per workday.
            shifts_per_day: Number of shifts per workday (1=day only, 2=day+night, etc.).
        """
        self.current_date = pd.to_datetime(start_date)
        self.workweek = workweek or [0, 1, 2, 3, 4, 5]  # default Mon–Sat

        # Normalize single-day holidays
        single_days = set(pd.to_datetime(h).normalize() for h in (holidays or []))

        # Normalize interval holidays
        interval_days = set()
        for p in (holiday_periods or []):
            try:
                start = pd.to_datetime(p["start"]).normalize()
                end = pd.to_datetime(p["end"]).normalize()
                if end < start:
                    logger.warning(f"Ignoring invalid holiday period {p}")
                    continue
                current = start
                while current <= end:
                    interval_days.add(current)
                    current += pd.Timedelta(days=1)
            except Exception as e:
                logger.warning(f"Error parsing holiday period {p}: {e}")

        self.holidays = single_days.union(interval_days)

        # Store working time parameters
        self.hours_per_day = float(hours_per_day)
        self.shifts_per_day = float(shifts_per_day)

        logger.info(
            "AdvancedCalendar initialized: start=%s, workweek=%s, holidays=%d, "
            "hours_per_day=%.2f, shifts_per_day=%.2f",
            self.current_date.date(),
            self.workweek,
            len(self.holidays),
            self.hours_per_day,
            self.shifts_per_day,
        )

    def is_workday(self, date: pd.Timestamp) -> bool:
        """
        Check if a date is a workday (in workweek and not a holiday).

        Args:
            date: Date to check.

        Returns:
            True if workday, False otherwise.
        """
        date_normalized = pd.to_datetime(date).normalize()
        return (
            date_normalized.weekday() in self.workweek
            and date_normalized not in self.holidays
        )

    def add_workdays(self, start_date: pd.Timestamp, duration: int) -> pd.Timestamp:
        """
        Add a number of workdays to a start date and return the exclusive end date.

        Semantics:
        - If duration <= 0: returns start_date unchanged.
        - Otherwise: walks forward day by day, counting only workdays.
          Returns the day AFTER the last counted workday (exclusive end),
          which is consistent with how the scheduler stores (start, end).

        Args:
            start_date: Starting date.
            duration: Number of workdays to add (>= 0).

        Returns:
            Exclusive end date as pandas.Timestamp.
        """
        if duration <= 0:
            return pd.to_datetime(start_date)

        days_counted = 0
        current_date = pd.to_datetime(start_date)
        last_workday = None

        while days_counted < duration:
            if self.is_workday(current_date):
                days_counted += 1
                last_workday = current_date
            current_date += timedelta(days=1)

        # Exclusive end date = day after last workday
        return pd.to_datetime(last_workday) + pd.Timedelta(days=1)

    def add_calendar_days(self, start_date: pd.Timestamp, days: int) -> pd.Timestamp:
        """
        Add calendar days (including weekends/holidays).

        Used for delays that are not constrained by workdays (e.g. curing, inspections).

        Args:
            start_date: Starting date.
            days: Number of calendar days to add (>= 0).

        Returns:
            Exclusive end date as pandas.Timestamp.
        """
        if days <= 0:
            return pd.to_datetime(start_date)
        return pd.to_datetime(start_date) + pd.Timedelta(days=days)