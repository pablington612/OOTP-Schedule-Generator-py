import os

UCL = "UCL Style League Phase"
PROJECT_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
PAD = 8

DAYS = ["Sunday", "Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday"]

TABS = {
    "general": "General",
    "schedule": "Schedule",
    "divisional-series": "Divisional Series",
    "subleague-series": "Subleague Series",
    "interleague-series": "Interleague Series",
    "break": "Breaks",
    "time": "Game Times",
}

SERIES_LENGTH_TIP = "Preferred number of games per series."
POOL_COUNT_TIP = "Teams in each division (or subleague, or the whole league) are split into this many pools."

# (section, key, label, kind, default, tooltip); section/key are the setting names Scheduler reads,
# label is the text shown; kind is "bool", "int", "day", or "days".
FIELDS = [
    ("general", "interleague", "Interleague play", "bool", False,
     "Only affects the schedule file's name and header. To actually schedule interleague games, "
     "use Interleague games on the Schedule tab."),
    ("general", "balanced", "Balanced schedule", "bool", True,
     "Only affects the schedule file's name and header, claiming the schedule is balanced."),
    ("schedule", "divisional_games", "Divisional games", "int", 60,
     "Games each team plays against its own division."),
    ("schedule", "subleague_games", "Subleague games", "int", 0,
     "Games each team plays against the rest of its subleague."),
    ("schedule", "interleague_games", "Interleague games", "int", 0,
     "Games each team plays against the other subleague (interleague/interdivisional)."),
    ("schedule", "match_divisions", "Match divisions", "bool", False,
     "Try to set up interdivisional pools between divisions of the same size."),
    ("schedule", "match_subleagues", "Match subleagues", "bool", False,
     "Try to set up interleague pools between subleagues of the same size."),
    ("schedule", "match_subleagues_by_division", "Match subleagues by division", "bool", False,
     "Try to set up interleague pools between divisions of the same size. "
     "If Match subleagues is also on, it takes priority."),
    ("divisional-series", "preferred_length", "Preferred series length", "int", 2, SERIES_LENGTH_TIP),
    ("divisional-series", "pool_count", "Pool count", "int", 1, POOL_COUNT_TIP),
    ("subleague-series", "preferred_length", "Preferred series length", "int", 2, SERIES_LENGTH_TIP),
    ("subleague-series", "pool_count", "Pool count", "int", 1, POOL_COUNT_TIP),
    ("interleague-series", "preferred_length", "Preferred series length", "int", 1, SERIES_LENGTH_TIP),
    ("interleague-series", "pool_count", "Pool count", "int", 1, POOL_COUNT_TIP),
    ("break", "break_days", "Break days", "int", 0,
     "This many days of break/padding are added over the course of the season."),
    ("break", "all_star_percentage", "All-Star break at % of season", "int", -1,
     "The All-Star game is scheduled this far into the season. -1 disables All-Star scheduling."),
    ("break", "all_star_length", "All-Star break length (days)", "int", 6,
     "The All-Star game occurs in a break of this length."),
    ("break", "all_star_day_of_week", "All-Star break day", "day", "none",
     "Day of the week the All-Star game occurs on."),
    ("break", "start_day_of_week", "Season start day", "day", "Saturday",
     "First day of the week in the schedule (enables week-aware scheduling)."),
    ("break", "off_days_of_week", "Off days", "days", ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday"],
     "No games will be scheduled on these days."),
    ("break", "non_off_days_of_week", "Never-off days", "days", ["Saturday", "Sunday"],
     "No random break days will be placed on these days."),
    ("break", "mid_series_breaks", "Allow mid-series breaks", "bool", False,
     "If off, break days are moved to the end of series, unless that would put a game on a never-off day."),
    ("time", "first_start", "Earliest start time", "int", 1800,
     "Schedule the first game of a day no earlier than this (24h, e.g. 1800)."),
    ("time", "last_start", "Latest start time", "int", 2000,
     "Schedule the last game of a day no later than this (24h, e.g. 2000)."),
    ("time", "start_offset", "Start time offset", "int", 5,
     "Offset start times from the hour and half-hour by this many minutes."),
    ("time", "simultaneous_games", "Simultaneous games", "int", 2,
     "Start this many games at the same time."),
]

# key -> (lo, hi, step) for "int" fields.
BOUNDS = {
    "divisional_games": (0, 999, 1),
    "subleague_games": (0, 999, 1),
    "interleague_games": (0, 999, 1),
    "preferred_length": (1, 10, 1),
    "pool_count": (1, 50, 1),
    "break_days": (0, 365, 1),
    "all_star_percentage": (-1, 100, 1),
    "all_star_length": (1, 30, 1),
    "first_start": (0, 2359, 100),
    "last_start": (0, 2359, 100),
    "start_offset": (0, 59, 1),
    "simultaneous_games": (1, 50, 1),
}
