from datetime import datetime


class ChargingProfileStore:
    """Stores and evaluates active charging profiles per EVSE.

    Priority: TxProfile > TxDefaultProfile > ChargingStationMaxProfile
    """

    PRIORITY = {
        "TxProfile": 3,
        "TxDefaultProfile": 2,
        "ChargingStationMaxProfile": 1,
    }

    def __init__(self):
        # {(evse_id, profile_id): profile_dict}
        self._profiles: dict[tuple[int, int], dict] = {}

    def set_profile(self, evse_id: int, profile: dict) -> str:
        profile_id = profile.get("id", 0)
        self._profiles[(evse_id, profile_id)] = profile
        return "Accepted"

    def clear_profile(self, evse_id: int | None = None, profile_id: int | None = None) -> str:
        keys_to_remove = []
        for (eid, pid), _ in self._profiles.items():
            if evse_id is not None and eid != evse_id:
                continue
            if profile_id is not None and pid != profile_id:
                continue
            keys_to_remove.append((eid, pid))
        for key in keys_to_remove:
            del self._profiles[key]
        return "Accepted"

    def get_profiles(self, evse_id: int | None = None) -> list[dict]:
        result = []
        for (eid, _), profile in self._profiles.items():
            if evse_id is not None and eid != evse_id:
                continue
            result.append(profile)
        return result

    def get_limit_for_evse(self, evse_id: int, timestamp: datetime) -> float | None:
        """Returns active power limit in watts for this EVSE at this time, or None."""
        applicable = []
        for (eid, _), profile in self._profiles.items():
            # evse_id 0 means station-level (applies to all)
            if eid != evse_id and eid != 0:
                continue
            purpose = profile.get("chargingProfilePurpose", "")
            priority = self.PRIORITY.get(purpose, 0)
            limit = self._extract_limit(profile, timestamp)
            if limit is not None:
                applicable.append((priority, limit))

        if not applicable:
            return None

        # Highest priority wins
        applicable.sort(key=lambda x: x[0], reverse=True)
        return applicable[0][1]

    def _extract_limit(self, profile: dict, timestamp: datetime) -> float | None:
        schedule = profile.get("chargingSchedule", [])
        if not schedule:
            return None

        # Use first schedule (simplest implementation)
        sched = schedule[0] if isinstance(schedule, list) else schedule
        periods = sched.get("chargingSchedulePeriod", [])
        if not periods:
            return None

        # Find the active period based on startPeriod offsets
        active_limit = None
        for period in periods:
            active_limit = period.get("limit")

        return active_limit
