import math
import config

class EntryExitTracker:
    """
    Robust Entry/Exit Tracker

    Features:
    - Adjustable line position
    - Line buffer / hysteresis
    - Bottom-center crossing point
    - Entry detection
    - Exit detection
    - Cooldown protection
    - Currently present count
    - Unique entry count
    - Removes stale IDs
    - Handles tracker ID changes using simple ID reassignment
    """

    def __init__(
        self,
        orientation="Horizontal",
        entry_direction="Bottom to Top"
    ):
        self.orientation = orientation
        self.entry_direction = entry_direction
        self.line_coord = None

        # Tracker ID -> zone
        self.person_zones = {}

        # Tracker ID -> list of crossing points
        self.track_history = {}

        # Tracker ID -> cooldown frames
        self.cooldowns = {}

        # Tracker ID -> missed frame count
        self.missed_frames = {}

        # Tracker ID -> canonical person ID
        # Canonical ID helps when ByteTrack changes ID
        self.canonical_ids = {}

        # Canonical IDs currently inside
        self.inside_ids = set()

        # Canonical person IDs which actually crossed
        # OUTSIDE -> INSIDE.
        # We use canonical IDs instead of raw ByteTrack IDs so
        # an ID switch does not falsely increase Unique Entries.
        self.unique_entries = set()

        self.recent_events = []

        # Internal unique person counter
        self.next_person_id = 1

        # Remove completely lost tracks after these many frames
        self.max_missed_frames = getattr(
            config,
            "MAX_MISSED_FRAMES",
            20
        )

        # If ByteTrack changes ID, try matching with
        # a recently missing track.
        self.reassign_max_missed = getattr(
            config,
            "ID_REASSIGN_MAX_MISSED",
            10
        )

        self.reassign_max_distance = getattr(
            config,
            "ID_REASSIGN_MAX_DISTANCE",
            80
        )

    # LINE POSITION

    def set_line_position(
        self,
        frame_shape,
        ratio=None,
        orientation=None,
        entry_direction=None
    ):

        if orientation:
            self.orientation = orientation

        if entry_direction:
            self.entry_direction = entry_direction

        h, w = frame_shape[:2]

        r = (
            ratio
            if ratio is not None
            else config.LINE_POSITION
        )

        r = max(0.05, min(0.95, r))

        if self.orientation == "Horizontal":
            self.line_coord = int(h * r)

        else:
            self.line_coord = int(w * r)

    # GET COORDINATE

    def get_coord(self, point):

        if self.orientation == "Horizontal":
            return point[1]

        return point[0]

    # GET ZONE

    def get_zone(self, point):

        if self.line_coord is None:
            return "UNKNOWN"

        coord = self.get_coord(point)

        buffer = getattr(
            config,
            "LINE_BUFFER",
            5
        )

        # HORIZONTAL LINE

        if self.orientation == "Horizontal":

            # TOP -> BOTTOM = ENTRY
            if "Top to Bottom" in self.entry_direction:

                if coord < self.line_coord - buffer:
                    return "OUTSIDE"

                if coord > self.line_coord + buffer:
                    return "INSIDE"

                return "BOUNDARY"

            # BOTTOM -> TOP = ENTRY
            else:

                if coord > self.line_coord + buffer:
                    return "OUTSIDE"

                if coord < self.line_coord - buffer:
                    return "INSIDE"

                return "BOUNDARY"

        # VERTICAL LINE

        else:

            # LEFT -> RIGHT = ENTRY
            if "Left to Right" in self.entry_direction:

                if coord < self.line_coord - buffer:
                    return "OUTSIDE"

                if coord > self.line_coord + buffer:
                    return "INSIDE"

                return "BOUNDARY"

            # RIGHT -> LEFT = ENTRY
            else:

                if coord > self.line_coord + buffer:
                    return "OUTSIDE"

                if coord < self.line_coord - buffer:
                    return "INSIDE"

                return "BOUNDARY"

    # BOTTOM CENTER POINT

    def get_crossing_point(self, person):

        bbox = person.get("bbox")

        if bbox is not None:

            try:

                x1, y1, x2, y2 = bbox

                return (
                    int((x1 + x2) / 2),
                    int(y2)
                )

            except Exception:
                pass

        return person["centroid"]

    # CREATE NEW CANONICAL PERSON ID

    def _create_person_id(self):

        person_id = self.next_person_id

        self.next_person_id += 1

        return person_id

    # DISTANCE

    def _distance(self, point1, point2):

        return math.hypot(
            point1[0] - point2[0],
            point1[1] - point2[1]
        )

    # FIND RECENT LOST TRACK
    #
    # ByteTrack can change:
    #
    # ID 5 -> disappears
    # same person -> ID 42
    #
    # This function tries to reconnect ID 42 with ID 5.

    def _find_replacement_track(
        self,
        new_tid,
        point,
        current_zone,
        active_ids
    ):

        best_tid = None
        best_distance = float("inf")

        for old_tid in list(self.person_zones.keys()):

            if old_tid == new_tid:
                continue

            # Old tracker ID is still visible,
            # so don't merge with it.
            if old_tid in active_ids:
                continue

            missed = self.missed_frames.get(
                old_tid,
                0
            )

            if missed > self.reassign_max_missed:
                continue

            old_zone = self.person_zones.get(
                old_tid
            )

            # Don't merge clearly opposite zones
            if (
                old_zone != current_zone
                and old_zone != "BOUNDARY"
                and current_zone != "BOUNDARY"
            ):
                continue

            history = self.track_history.get(
                old_tid,
                []
            )

            if not history:
                continue

            old_point = history[-1]

            distance = self._distance(
                point,
                old_point
            )

            if (
                distance < self.reassign_max_distance
                and distance < best_distance
            ):

                best_distance = distance
                best_tid = old_tid

        return best_tid

    # TRANSFER OLD TRACKER ID -> NEW TRACKER ID

    def _transfer_track(
        self,
        old_tid,
        new_tid
    ):

        # Preserve canonical person identity
        canonical_id = self.canonical_ids.get(
            old_tid
        )

        if canonical_id is None:
            canonical_id = self._create_person_id()

        self.canonical_ids[new_tid] = canonical_id

        # Transfer zone
        if old_tid in self.person_zones:
            self.person_zones[new_tid] = (
                self.person_zones[old_tid]
            )

        # Transfer history
        if old_tid in self.track_history:
            self.track_history[new_tid] = (
                self.track_history[old_tid]
            )

        # Transfer cooldown
        if old_tid in self.cooldowns:
            self.cooldowns[new_tid] = (
                self.cooldowns[old_tid]
            )

        self.missed_frames[new_tid] = 0

        # Remove old tracker ID data
        self.person_zones.pop(
            old_tid,
            None
        )

        self.track_history.pop(
            old_tid,
            None
        )

        self.cooldowns.pop(
            old_tid,
            None
        )

        self.missed_frames.pop(
            old_tid,
            None
        )

        self.canonical_ids.pop(
            old_tid,
            None
        )

    # UPDATE

    def update(self, persons):

        events = []

        active_ids = set()

        # COOLDOWNS

        for tid in list(self.cooldowns.keys()):

            self.cooldowns[tid] -= 1

            if self.cooldowns[tid] <= 0:

                del self.cooldowns[tid]

        if self.line_coord is None:
            return events

        # FIRST GET ALL CURRENT ACTIVE IDS

        for person in persons:

            active_ids.add(
                person["id"]
            )

        # PROCESS DETECTED PEOPLE

        for person in persons:

            tid = person["id"]

            crossing_point = self.get_crossing_point(
                person
            )

            current_zone = self.get_zone(
                crossing_point
            )

            if current_zone == "UNKNOWN":
                continue

            # NEW TRACKER ID

            if tid not in self.person_zones:

                # Try to determine whether this is actually
                # an old person whose ByteTrack ID changed.
                old_tid = self._find_replacement_track(
                    tid,
                    crossing_point,
                    current_zone,
                    active_ids
                )

                if old_tid is not None:

                    # SAME PERSON - NEW TRACKER ID
                    self._transfer_track(
                        old_tid,
                        tid
                    )

                else:

                    # Completely new track
                    canonical_id = (
                        self._create_person_id()
                    )

                    self.canonical_ids[tid] = (
                        canonical_id
                    )

                    # IMPORTANT:
                    # First appearance is NOT counted
                    # as a unique ENTRY.
                    #
                    # Unique entry only happens after
                    # OUTSIDE -> INSIDE crossing.

                    if current_zone != "BOUNDARY":

                        self.person_zones[tid] = (
                            current_zone
                        )

                    # A person first detected on the INSIDE side
                    # is currently present, but is not a unique entry
                    # until an OUTSIDE -> INSIDE crossing is observed.
                    if current_zone == "INSIDE":
                        self.inside_ids.add(canonical_id)

                    self.track_history[tid] = [
                        crossing_point
                    ]

                    self.missed_frames[tid] = 0

                    continue

            # Person visible again
            self.missed_frames[tid] = 0

            # HISTORY

            if tid not in self.track_history:
                self.track_history[tid] = []

            self.track_history[tid].append(
                crossing_point
            )

            if len(self.track_history[tid]) > 25:

                self.track_history[tid].pop(0)

            # IGNORE BOUNDARY

            if current_zone == "BOUNDARY":
                continue

            # If transferred/new ID somehow doesn't have zone
            if tid not in self.person_zones:

                self.person_zones[tid] = (
                    current_zone
                )

                continue

            last_zone = self.person_zones[tid]

            canonical_id = self.canonical_ids.get(
                tid
            )

            if canonical_id is None:

                canonical_id = (
                    self._create_person_id()
                )

                self.canonical_ids[tid] = (
                    canonical_id
                )

            # ENTRY
            # OUTSIDE -> INSIDE

            if (
                last_zone == "OUTSIDE"
                and current_zone == "INSIDE"
            ):

                if tid not in self.cooldowns:

                    # Real OUTSIDE -> INSIDE crossing:
                    # 1) increase Currently Present
                    self.inside_ids.add(
                        canonical_id
                    )

                    # 2) add this person once to Unique Entries
                    self.unique_entries.add(
                        canonical_id
                    )

                    self.cooldowns[tid] = getattr(
                        config,
                        "CROSSING_COOLDOWN",
                        3
                    )

                    events.append(
                        f"Entry detected: Person ID {tid}"
                    )

            # EXIT
            # INSIDE -> OUTSIDE

            elif (
                last_zone == "INSIDE"
                and current_zone == "OUTSIDE"
            ):

                if tid not in self.cooldowns:

                    self.inside_ids.discard(
                        canonical_id
                    )

                    self.cooldowns[tid] = getattr(
                        config,
                        "CROSSING_COOLDOWN",
                        3
                    )

                    events.append(
                        f"Exit detected: Person ID {tid}"
                    )

            # Update current stable zone
            self.person_zones[tid] = (
                current_zone
            )

        # HANDLE MISSING IDS

        known_ids = list(
            self.person_zones.keys()
        )

        for tid in known_ids:

            if tid in active_ids:
                continue

            self.missed_frames[tid] = (
                self.missed_frames.get(
                    tid,
                    0
                ) + 1
            )

            # Give ByteTrack some time because
            # detector may miss a person temporarily.
            if (
                self.missed_frames[tid]
                >= self.max_missed_frames
            ):

                canonical_id = (
                    self.canonical_ids.get(tid)
                )

                # No longer currently visible/present
                if canonical_id is not None:

                    self.inside_ids.discard(
                        canonical_id
                    )

                # Remove stale tracking information
                self.person_zones.pop(
                    tid,
                    None
                )

                self.track_history.pop(
                    tid,
                    None
                )

                self.cooldowns.pop(
                    tid,
                    None
                )

                self.missed_frames.pop(
                    tid,
                    None
                )

                self.canonical_ids.pop(
                    tid,
                    None
                )

        # RECENT EVENTS

        if events:

            self.recent_events.extend(
                events
            )

            max_events = getattr(
                config,
                "MAX_RECENT_EVENTS",
                100
            )

            self.recent_events = (
                self.recent_events[-max_events:]
            )

        return events

    # CURRENTLY PRESENT

    @property
    def present_count(self):

        return len(
            self.inside_ids
        )

    # UNIQUE ENTRIES

    @property
    def unique_count(self):

        return len(
            self.unique_entries
        )

    # RESET

    def reset(self):

        self.person_zones.clear()

        self.track_history.clear()

        self.cooldowns.clear()

        self.missed_frames.clear()

        self.canonical_ids.clear()

        self.inside_ids.clear()

        self.unique_entries.clear()

        self.recent_events.clear()

        self.next_person_id = 1